"""The type and the symmetry of a custom section, read from its nodes and links.

These are geometry, not a rule of EN 1993-1-4. Annex B depends on the section type: the α of
Table B.2 (and h/b for a channel about its minor axis or a T-section about its major axis, equal or
unequal legs for an angle), whether bending is about an axis of symmetry (B.6.3.2) or not (B.6.3.3),
the combined-loading formulas of B.6.4 and the scope of B.1 and B.2 (I-section, channel, T-section,
angle, rectangular and circular hollow section). Detection is automatic; a typed override always
wins and the caller says where it differs from the drawing.

Method (the thin-walled line model, as in sections/properties.py):

1. Nodes at the same point are one node. A chain of links through a node that has only those two
   links, runs straight on and has the same thickness is one plate (a web drawn as two links).
2. The plates and the degree of each node (how many plates meet there) give the shape: a closed
   cycle of four plates at right angles is a rectangular hollow section; a web whose two ends are
   degree-3 nodes, each carrying two collinear plates, is an I-section; one degree-3 node with two
   collinear plates and a stem is a T-section; a web with a flange at each end on the same side is a
   channel; two plates at a right-angled corner are an angle. All plates must be parallel to the y
   or z axis. Anything else is not one of the Annex B shapes (B.2) and the reason is given.
   Unequal flanges, widths or thicknesses keep the shape and change the symmetry.
3. Symmetry: every plate is mirrored in the centroidal axis y-y (z to −z) and z-z (y to −y); the
   section is symmetric about the axis when the mirrored plates match the drawn plates.

Axes are those of sections/properties.py: y horizontal (to the right), z vertical (up), x and y of
the node table being the y and z of the section. "Symmetric about y-y" means the section is its own
mirror image in the horizontal centroidal axis. An I-section, channel or T-section drawn with its
web vertical has its major axis y-y; drawn with the web horizontal, z-z (`major_axis`).

Tolerance: positions agree when they are within REL_TOL of the larger side of the bounding box
(1/1000, 0.28 mm on a 280 mm section); thicknesses agree within the same fraction of the larger one.
"""

import math
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, field

from stainless_csm.core.enums import SectionType
from stainless_csm.sections.properties import (
    CustomLink,
    CustomNode,
    _moments,
    custom_loops,
)

LABEL = "detected from your nodes and links: geometry, not a rule of EN 1993-1-4"
REL_TOL = 1e-3

Point = tuple[float, float]

INTERNAL = "internal"  # both ends joined to other links (a web)
OUTSTAND = "outstand"  # one free end (a flange tip, a leg)
FREE = "free"  # both ends free (a single loose plate)


@dataclass(frozen=True, slots=True)
class DetectedPlate:
    """A plate of the line model: one link, or a straight chain of links of one thickness."""

    links: tuple[int, ...]  # indices into the links given, in the order given
    start: Point
    end: Point
    thickness: float
    length: float
    role: str  # INTERNAL, OUTSTAND or FREE


@dataclass(frozen=True, slots=True)
class DetectedSection:
    """What the nodes and links draw. `shape` is None when it is not one of the Annex B shapes."""

    shape: SectionType | None
    description: str  # plain English, e.g. "I-section with unequal flanges"
    reason: str | None  # why `shape` is None (and None otherwise)
    symmetric_about_y: bool  # mirror image in the horizontal centroidal axis y-y
    symmetric_about_z: bool  # mirror image in the vertical centroidal axis z-z
    symmetric_about_diagonal: bool  # equal-leg angle: symmetric about its 45° axis only
    legs_equal: bool | None  # angles only
    major_axis: str | None  # "y" or "z" for I-section, channel, T-section, RHS; else None
    web_horizontal: bool  # I-section, channel, T-section drawn with the web along y
    dimensions: Mapping[str, float]  # overall h, b and thicknesses, where unambiguous [mm]
    height: float  # bounding box along z [mm]
    width: float  # bounding box along y [mm]
    plates: tuple[DetectedPlate, ...]
    plate_roles: tuple[str, ...]  # one per link, in the order given
    notes: tuple[str, ...]
    tolerance: float  # position tolerance used [mm]
    label: str = LABEL

    def symmetric_about(self, axis: str) -> bool:
        """Symmetry about the centroidal axis "y" (y-y) or "z" (z-z)."""
        return self.symmetric_about_y if axis == "y" else self.symmetric_about_z

    @property
    def h_over_b(self) -> float | None:
        """h/b of Table B.2 where the shape has an h and a b."""
        h, b = self.dimensions.get("h"), self.dimensions.get("b")
        return None if h is None or b is None or b <= 0 else h / b


# --- the line model ---------------------------------------------------------------------------


@dataclass(slots=True)
class _Seg:
    a: int  # node keys (after nodes at one point are joined)
    b: int
    thickness: float
    links: list[int] = field(default_factory=list)


def _same_thickness(t1: float, t2: float) -> bool:
    return abs(t1 - t2) <= REL_TOL * max(t1, t2) + 1e-12


def _distance_to_line(p: Point, a: Point, b: Point) -> float:
    length = math.hypot(b[0] - a[0], b[1] - a[1])
    return abs((b[0] - a[0]) * (a[1] - p[1]) - (a[0] - p[0]) * (b[1] - a[1])) / length


class _Model:
    """Joined nodes, merged plates and the degree of every node."""

    def __init__(self, nodes: list[CustomNode], links: list[CustomLink], tol: float) -> None:
        self.tol = tol
        self.pos: list[Point] = []
        key_of: dict[int, int] = {}
        for node in nodes:
            point = (node.x, node.y)
            for key, existing in enumerate(self.pos):
                if math.hypot(point[0] - existing[0], point[1] - existing[1]) <= tol:
                    key_of[node.id] = key
                    break
            else:
                key_of[node.id] = len(self.pos)
                self.pos.append(point)
        self.segs = [
            _Seg(key_of[link.from_node], key_of[link.to_node], link.thickness, [i])
            for i, link in enumerate(links)
        ]
        self._merge_chains()

    def at(self, key: int) -> list[_Seg]:
        return [s for s in self.segs if key in (s.a, s.b)]

    def other(self, seg: _Seg, key: int) -> int:
        return seg.b if seg.a == key else seg.a

    def vector(self, seg: _Seg, key: int) -> Point:
        """From `key` along the plate to its other end."""
        end = self.pos[self.other(seg, key)]
        start = self.pos[key]
        return (end[0] - start[0], end[1] - start[1])

    def length(self, seg: _Seg) -> float:
        a, b = self.pos[seg.a], self.pos[seg.b]
        return math.hypot(b[0] - a[0], b[1] - a[1])

    def _merge_chains(self) -> None:
        """A node with two plates that run straight on, of one thickness, is not a node."""
        changed = True
        while changed:
            changed = False
            for key in range(len(self.pos)):
                here = self.at(key)
                if len(here) != 2 or here[0] is here[1]:
                    continue
                s1, s2 = here
                if not _same_thickness(s1.thickness, s2.thickness):
                    continue
                far1, far2 = self.other(s1, key), self.other(s2, key)
                if far1 == far2:
                    continue
                v1, v2 = self.vector(s1, key), self.vector(s2, key)
                if v1[0] * v2[0] + v1[1] * v2[1] >= 0:
                    continue  # they fold back instead of running straight on
                if _distance_to_line(self.pos[key], self.pos[far1], self.pos[far2]) > self.tol:
                    continue
                self.segs.remove(s1)
                self.segs.remove(s2)
                self.segs.append(_Seg(far1, far2, s1.thickness, sorted(s1.links + s2.links)))
                changed = True
                break

    def degrees(self) -> Counter[int]:
        count: Counter[int] = Counter()
        for seg in self.segs:
            count[seg.a] += 1
            count[seg.b] += 1
        return count

    def pieces(self) -> int:
        """The number of separate connected pieces."""
        parent = list(range(len(self.pos)))

        def find(k: int) -> int:
            while parent[k] != k:
                parent[k] = parent[parent[k]]
                k = parent[k]
            return k

        used = {k for seg in self.segs for k in (seg.a, seg.b)}
        for seg in self.segs:
            parent[find(seg.a)] = find(seg.b)
        return len({find(k) for k in used})

    def horizontal(self, seg: _Seg) -> bool:
        return abs(self.pos[seg.a][1] - self.pos[seg.b][1]) <= self.tol

    def vertical(self, seg: _Seg) -> bool:
        return abs(self.pos[seg.a][0] - self.pos[seg.b][0]) <= self.tol

    def key_direction(self, seg: _Seg, key: int) -> Point:
        """Unit direction from `key` along an axis-parallel plate."""
        vx, vy = self.vector(seg, key)
        if self.horizontal(seg):
            return (math.copysign(1.0, vx), 0.0)
        return (0.0, math.copysign(1.0, vy))


# --- symmetry ---------------------------------------------------------------------------------


def _mirrored_matches(model: _Model, axis: str, centre: float) -> bool:
    """True when mirroring every plate in the centroidal axis gives the plates that are drawn."""

    def mirror(p: Point) -> Point:
        return (p[0], 2 * centre - p[1]) if axis == "y" else (2 * centre - p[0], p[1])

    drawn = [(model.pos[s.a], model.pos[s.b], s.thickness) for s in model.segs]
    unused = list(range(len(drawn)))
    tol = model.tol
    for a, b, t in drawn:
        ma, mb = mirror(a), mirror(b)
        for i in unused:
            pa, pb, pt = drawn[i]
            near = (
                math.hypot(ma[0] - pa[0], ma[1] - pa[1]) <= tol
                and math.hypot(mb[0] - pb[0], mb[1] - pb[1]) <= tol
            ) or (
                math.hypot(ma[0] - pb[0], ma[1] - pb[1]) <= tol
                and math.hypot(mb[0] - pa[0], mb[1] - pa[1]) <= tol
            )
            if near and _same_thickness(t, pt):
                unused.remove(i)
                break
        else:
            return False
    return True


# --- classification ---------------------------------------------------------------------------


@dataclass(slots=True)
class _Found:
    shape: SectionType | None
    reason: str | None = None
    description: str = ""
    dimensions: dict[str, float] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)
    legs_equal: bool | None = None
    web_horizontal: bool = False
    major_axis: str | None = None


def _t_text(values: list[float]) -> str:
    return " and ".join(f"{v:g}" for v in sorted(set(values)))


def _common(values: list[float]) -> float | None:
    """The one value of a list where all agree within the tolerance, else None."""
    return values[0] if all(_same_thickness(values[0], v) for v in values) else None


def _classify(model: _Model, width: float, height: float) -> _Found:
    segs = model.segs
    n = len(segs)
    degree = model.degrees()
    histogram = Counter(degree.values())
    if n == 1:
        return _Found(
            None, "The section is a single flat plate; it is not one of the Annex B shapes."
        )
    if model.pieces() > 1:
        return _Found(
            None,
            f"The links form {model.pieces()} separate pieces; a section is one connected "
            "piece, so it is not one of the Annex B shapes.",
        )
    for seg in segs:
        if not (model.horizontal(seg) or model.vertical(seg)):
            links = ", ".join(str(i + 1) for i in seg.links)
            return _Found(
                None,
                f"The plate of link {links} is neither horizontal nor vertical, so the section "
                "is rotated or inclined; the Annex B shapes are recognised with their plates "
                "parallel to the y or z axis.",
            )
    if n == 4 and set(histogram) == {2}:
        return _rhs(model, width, height)
    if n == 5 and histogram == Counter({3: 2, 1: 4}):
        return _i_section(model, degree, width, height)
    if n == 3 and histogram == Counter({3: 1, 1: 3}):
        return _t_section(model, degree, width, height)
    if n == 3 and histogram == Counter({2: 2, 1: 2}):
        return _channel(model, degree, width, height)
    if n == 2 and histogram == Counter({2: 1, 1: 2}):
        return _angle(model, degree, width, height)
    pattern = ", ".join(
        f"{count} node{'s' if count > 1 else ''} with {d} plate{'s' if d > 1 else ''}"
        for d, count in sorted(histogram.items())
    )
    return _Found(
        None,
        f"The {n} plates meet in a pattern ({pattern}) that is not an I-section, channel, "
        "T-section, angle or rectangular hollow section, so it is not one of the Annex B shapes.",
    )


def _rhs(model: _Model, width: float, height: float) -> _Found:
    segs = model.segs
    for key in model.degrees():
        here = model.at(key)
        if model.horizontal(here[0]) == model.horizontal(here[1]):
            return _Found(
                None,
                "Four plates in a closed loop, but not at right angles (a plate runs on past a "
                "corner without turning): not a rectangular hollow section.",
            )
    thicknesses = [s.thickness for s in segs]
    found = _Found(SectionType.RHS, description="rectangular hollow section")
    found.dimensions.update(h=height, b=width)
    t = _common(thicknesses)
    if t is not None:
        found.dimensions["t"] = t
    else:
        found.notes.append(
            f"The four walls have different thicknesses ({_t_text(thicknesses)} mm), so no single "
            "t is reported."
        )
        found.description = "rectangular hollow section with walls of different thickness"
    found.major_axis = "y" if height >= width else "z"
    return found


def _side(model: _Model, seg: _Seg, key: int, direction: Point) -> float:
    """The signed offset, along `direction`, of the far end of `seg` from its node `key`."""
    end = model.pos[model.other(seg, key)]
    start = model.pos[key]
    return (end[0] - start[0]) * direction[0] + (end[1] - start[1]) * direction[1]


def _i_section(model: _Model, degree: Counter[int], width: float, height: float) -> _Found:
    junctions = [k for k, d in degree.items() if d == 3]
    webs = [s for s in model.segs if s.a in junctions and s.b in junctions]
    if len(webs) != 1:
        return _Found(None, "Five plates, but no single web joins the two flange junctions.")
    web = webs[0]
    flanges: list[list[_Seg]] = []
    for key in junctions:
        pair = [s for s in model.at(key) if s is not web]
        d1, d2 = model.key_direction(pair[0], key), model.key_direction(pair[1], key)
        if model.horizontal(pair[0]) == model.horizontal(web) or d1[0] + d2[0] or d1[1] + d2[1]:
            return _Found(
                None,
                "Five plates joined like an I, but the flange plates at a web end are not "
                "collinear and at right angles to the web: not an I-section.",
            )
        flanges.append(pair)
    horizontal_web = model.horizontal(web)
    found = _Found(SectionType.I_SECTION, web_horizontal=horizontal_web)
    axis_index = 0 if horizontal_web else 1  # position along the web: x if it runs along y
    ordered = sorted(
        zip(junctions, flanges, strict=True), key=lambda kf: model.pos[kf[0]][axis_index]
    )
    widths = [sum(model.length(s) for s in pair) for _, pair in ordered]
    # overall flange widths include the web thickness only through the plate rectangles
    h = height if not horizontal_web else width
    b = width if not horizontal_web else height
    found.dimensions.update(h=h, b=b, t_w=web.thickness)
    all_flanges = [s for _, pair in ordered for s in pair]
    _flange_dimensions(found, ordered, all_flanges, widths)
    found.major_axis = "z" if horizontal_web else "y"
    unequal = []
    if not _same_thickness(widths[0], widths[1]):
        unequal.append("unequal flanges")
    elif _common([s.thickness for s in all_flanges]) is None:
        unequal.append("flanges of different thickness")
    found.description = "I-section" + (f" with {unequal[0]}" if unequal else "")
    return found


def _flange_dimensions(
    found: _Found,
    ordered: list[tuple[int, list[_Seg]]],
    all_flanges: list[_Seg],
    widths: list[float],
) -> None:
    thicknesses = [s.thickness for s in all_flanges]
    t = _common(thicknesses)
    if t is not None:
        found.dimensions["t_f"] = t
    else:
        for i, (_, pair) in enumerate(ordered, start=1):
            found.dimensions[f"t_f{i}"] = max(s.thickness for s in pair)
        found.notes.append(
            f"The flanges have different thicknesses ({_t_text(thicknesses)} mm), so no single "
            "t_f is reported; t_f1 and t_f2 are the flanges at the lower and the higher end of "
            "the web."
        )
    if len(widths) == 2 and not _same_thickness(widths[0], widths[1]):
        found.dimensions["b1"], found.dimensions["b2"] = widths
        found.notes.append(
            f"The flanges are {widths[0]:g} mm and {widths[1]:g} mm wide (centreline lengths); b "
            "is the larger overall width, b1 and b2 are the flanges at the lower and the higher "
            "end of the web."
        )


def _t_section(model: _Model, degree: Counter[int], width: float, height: float) -> _Found:
    junction = next(k for k, d in degree.items() if d == 3)
    here = model.at(junction)
    for stem in here:
        pair = [s for s in here if s is not stem]
        d1, d2 = model.key_direction(pair[0], junction), model.key_direction(pair[1], junction)
        if (
            model.horizontal(pair[0]) != model.horizontal(stem)
            and d1[0] + d2[0] == 0
            and d1[1] + d2[1] == 0
        ):
            horizontal_web = model.horizontal(stem)
            found = _Found(SectionType.T_SECTION, web_horizontal=horizontal_web)
            found.dimensions.update(
                h=width if horizontal_web else height,
                b=height if horizontal_web else width,
                t_w=stem.thickness,
            )
            t = _common([s.thickness for s in pair])
            if t is not None:
                found.dimensions["t_f"] = t
            else:
                found.notes.append(
                    "The two halves of the flange have different thicknesses "
                    f"({_t_text([s.thickness for s in pair])} mm), so no single t_f is reported."
                )
            found.major_axis = "z" if horizontal_web else "y"
            found.description = "T-section"
            return found
    return _Found(
        None,
        "Three plates meet at one node, but two of them are not collinear with the third at "
        "right angles: not a T-section.",
    )


def _channel(model: _Model, degree: Counter[int], width: float, height: float) -> _Found:
    corners = [k for k, d in degree.items() if d == 2]
    webs = [s for s in model.segs if s.a in corners and s.b in corners]
    if len(webs) != 1:
        return _Found(None, "Three plates in a chain, but no web joins the two corners.")
    web = webs[0]
    flanges = [s for s in model.segs if s is not web]
    ends = [next(x for x in model.at(k) if x is not web) for k in (web.a, web.b)]
    if any(model.horizontal(f) == model.horizontal(web) for f in ends):
        return _Found(
            None,
            "Three plates in a chain, but a flange does not stand at right angles to the "
            "web: not a channel.",
        )
    if model.key_direction(ends[0], web.a) != model.key_direction(ends[1], web.b):
        return _Found(
            None,
            "Three plates in a chain with the flanges on opposite sides of the web is a "
            "Z-section; it is not one of the Annex B shapes.",
        )
    horizontal_web = model.horizontal(web)
    found = _Found(SectionType.CHANNEL, web_horizontal=horizontal_web)
    found.dimensions.update(
        h=width if horizontal_web else height,
        b=height if horizontal_web else width,
        t_w=web.thickness,
    )
    thicknesses = [s.thickness for s in flanges]
    t = _common(thicknesses)
    if t is not None:
        found.dimensions["t_f"] = t
    else:
        found.notes.append(
            f"The flanges have different thicknesses ({_t_text(thicknesses)} mm), so no single "
            "t_f is reported."
        )
    lengths = [model.length(s) for s in flanges]
    description = "channel"
    if not _same_thickness(lengths[0], lengths[1]):
        description += " with unequal flanges"
        found.notes.append(
            f"The flanges are {min(lengths):g} mm and {max(lengths):g} mm long (centreline)."
        )
    found.major_axis = "z" if horizontal_web else "y"
    found.description = description
    return found


def _angle(model: _Model, degree: Counter[int], width: float, height: float) -> _Found:
    s1, s2 = model.segs
    if model.horizontal(s1) == model.horizontal(s2):
        return _Found(
            None,
            "Two plates that do not meet at a right angle (they run along one line or are "
            "parallel): not an angle.",
        )
    l1, l2 = model.length(s1), model.length(s2)
    equal = _same_thickness(l1, l2) and _same_thickness(s1.thickness, s2.thickness)
    found = _Found(SectionType.ANGLE, legs_equal=equal)
    h, b = max(width, height), min(width, height)
    found.dimensions.update(h=h, b=b)
    t = _common([s1.thickness, s2.thickness])
    if t is not None:
        found.dimensions["t"] = t
    else:
        found.notes.append(
            f"The two legs have different thicknesses ({_t_text([s1.thickness, s2.thickness])} "
            "mm), so no single t is reported."
        )
    found.description = "equal-leg angle" if equal else "unequal-leg angle"
    if equal:
        found.notes.append(
            "An equal-leg angle is symmetric about its 45° axis through the corner only; it is "
            "not symmetric about y-y or z-z (its principal axes u-v are tilted by 45°). B.6.3.3 "
            "treats every angle as bending about an axis that is not one of symmetry."
        )
    return found


# --- the public function ----------------------------------------------------------------------


def detect_custom_section(nodes: list[CustomNode], links: list[CustomLink]) -> DetectedSection:
    """The shape, symmetry, dimensions and plate roles of a section drawn as nodes and links.

    Raises InvalidSectionError for a table that cannot be drawn (an unknown node, a zero-length
    link, a thickness of zero or less), as `custom_loops` does.
    """
    loops = custom_loops(nodes, links)
    ys = [y for loop in loops for y, _ in loop]
    zs = [z for loop in loops for _, z in loop]
    width, height = max(ys) - min(ys), max(zs) - min(zs)
    tol = REL_TOL * max(width, height)
    model = _Model(nodes, links, tol)
    found = _classify(model, width, height)

    whole = _moments(loops)
    y_c, z_c = whole.sy / whole.area, whole.sz / whole.area
    sym_y = _mirrored_matches(model, "y", z_c)  # mirror in the horizontal axis y-y: z -> -z
    sym_z = _mirrored_matches(model, "z", y_c)
    diagonal = found.shape is SectionType.ANGLE and bool(found.legs_equal)

    degree = model.degrees()
    plates: list[DetectedPlate] = []
    roles = [FREE] * len(links)
    for seg in model.segs:
        free = sum(1 for k in (seg.a, seg.b) if degree[k] == 1)
        role = INTERNAL if free == 0 else OUTSTAND if free == 1 else FREE
        plates.append(
            DetectedPlate(
                links=tuple(seg.links),
                start=model.pos[seg.a],
                end=model.pos[seg.b],
                thickness=seg.thickness,
                length=model.length(seg),
                role=role,
            )
        )
        for i in seg.links:
            roles[i] = role

    notes = list(found.notes)
    if found.shape is None:
        notes.insert(0, found.reason or "Not one of the Annex B shapes (B.2).")
    elif found.web_horizontal and found.major_axis == "z":
        notes.append(
            "The web runs along y, so the section is drawn turned a quarter: its major axis is "
            "z-z and its minor axis y-y."
        )
    if found.shape in (SectionType.I_SECTION, SectionType.CHANNEL, SectionType.T_SECTION):
        major = found.major_axis or "y"
        if not (sym_y if major == "y" else sym_z) and found.shape is SectionType.I_SECTION:
            notes.append(
                "The I-section is not symmetric about its major axis (the flanges differ): "
                "B.6.3.3 applies there, not B.6.3.2."
            )
        if found.shape is SectionType.I_SECTION and not (sym_z if major == "y" else sym_y):
            notes.append(
                "The web is not centred on the flanges: not symmetric about its minor axis."
            )
    notes.append(
        f"Line model: positions within {tol:.3g} mm ({REL_TOL:g} of the larger side) and "
        "thicknesses within the same fraction are taken as equal."
    )
    return DetectedSection(
        shape=found.shape,
        description=found.description or "not one of the Annex B shapes",
        reason=found.reason,
        symmetric_about_y=sym_y,
        symmetric_about_z=sym_z,
        symmetric_about_diagonal=diagonal,
        legs_equal=found.legs_equal,
        major_axis=found.major_axis,
        web_horizontal=found.web_horizontal,
        dimensions=dict(found.dimensions),
        height=height,
        width=width,
        plates=tuple(plates),
        plate_roles=tuple(roles),
        notes=tuple(notes),
        tolerance=tol,
    )
