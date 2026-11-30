"""Catalogue sections for the comparison study: SP 6(1) rolled shapes and IS 4923 hollow shapes.

Source of the dimensions and printed properties: SP 6(1):1964, Section A, Table I
(rolled beams), Table II (rolled channels) and Table III (rolled equal angles), read
from ``stainless_csm/data/sp6_1_sections.json``. Bulb angles, tee bars and unequal
angles are not loaded.

Printed values (``mass_per_m``, ``area_mm2``, ``w_el_*``, ``second_moment_*``) are the
handbook values converted to mm, mm2, mm3 and mm4 (cm -> x10, cm2 -> x100, cm3 -> x1000,
cm4 -> x10000).

Idealisation used for the computed values (geometry only, not from any standard):

* I-section: two rectangular flanges b x tf (tf is the printed mean thickness of the
  sloping flange) and a web of depth h - 2 tf and thickness tw. Root radii and the
  flange taper are ignored.
* Channel: the same, with the web at the back of the flange width (flanges b wide from
  the back of the web).
* Equal angle: two legs, one A x t and one (A - t) x t, so the corner is counted once;
  root and toe radii are ignored.

The idealised area is NOT scaled to the printed area. ``ideal_area_ratio`` (idealised /
printed) is reported so that the study can show the error of the idealisation.
``w_pl_*`` is the plastic modulus of the idealised section (equal-area axis),
``surface_area_per_m`` the perimeter of the idealised outline (both faces of every
plate, per metre of length, in m2/m).

Axes for angles: ``w_el_major`` and ``w_el_minor`` are both the printed Zxx, the modulus
about the axis parallel to a leg (Zxx = Zyy for an equal angle) and ``w_pl_*`` is the
plastic modulus about that same axis. ``second_moment_*`` are Ixx = Iyy. The principal-
axis values are in ``i_uu`` and ``i_vv``.

Plate-element widths (flat widths for classification) are NOT decided here, since IS 800
and EN 1993-1-4 define them differently. ``flange_outstand_raw``,
``web_clear_depth_raw`` and the root radius ``r1`` are exposed for each standard to
decide.

Hollow sections ("SHS", Table 1, and "RHS", Table 2 of IS 4923:1997, from
``stainless_csm/data/is4923_sections.json``) are loaded only on request:
``load_catalogue(HOLLOW_SHAPES)`` or ``load_hollow_catalogue()``; the default of
``load_catalogue`` stays the three rolled shapes. For them:

* ``h`` = D (depth, outside), ``b`` = B (width, outside; B = D for SHS), ``t`` = ``tf`` =
  ``tw`` = wall thickness. "Major" is the x-x axis (the depth D), "minor" the y-y axis.
* ``second_moment_*``, ``w_el_*`` and ``w_pl_*`` are the printed I, Z and S of IS 4923
  (cm4, cm3 -> mm4, mm3). The printed plastic modulus is used directly; it is not
  recomputed. Printed values include the corner radii.
* Corner radii: IS 4923 Annex A (clause 7.1) takes the outside radius as 2t and the inside
  radius as t for the tabulated properties (see the header of the data file, and the area
  formula 2t[(B - 4t) + (D - 4t) + 1.5 pi t]). ``outer_corner_radius`` = 2t (``r1``) and
  ``r2`` = t. Clauses 13.1 d) 2) and 17.1 give the manufacturing limit "3 t, max" for the
  outside radius; the tabulated 2t is used since the properties are built on it
  (``HOLLOW_OUTER_RADIUS_FACTOR``).
* ``idealised_area_mm2`` is the sharp-cornered box 2t (D + B - 2t) (no radii); the ratio
  ``ideal_area_ratio`` is therefore above 1, by the corner material (1 % to 11 %).
* ``surface_area_per_m`` is the EXTERNAL perimeter only (outside faces, with the 2t outer
  radius: 2 (D + B) - (8 - 2 pi) 2t), in m2/m. That is the figure for painting or coating a
  closed, sealed hollow section. The inside face (``internal_surface_area_per_m``, inner
  radius t) is reported separately and is NOT included.
"""

import itertools
import json
import math
from dataclasses import dataclass
from functools import cache
from importlib.resources import files
from typing import Any, Literal

Shape = Literal["I", "channel", "equal_angle", "SHS", "RHS"]

ROLLED_SHAPES: tuple[Shape, ...] = ("I", "channel", "equal_angle")
HOLLOW_SHAPES: tuple[Shape, ...] = ("SHS", "RHS")

# IS 4923:1997 Annex A: outside corner radius 2t, inside corner radius t.
HOLLOW_OUTER_RADIUS_FACTOR = 2.0
HOLLOW_INNER_RADIUS_FACTOR = 1.0

_TABLE_KEY: dict[str, str] = {
    "I": "table_I_beams",
    "channel": "table_II_channels",
    "equal_angle": "table_III_equal_angles",
    "SHS": "table_1_square",
    "RHS": "table_2_rectangular",
}

_IDEALISATION_NOTES: dict[str, str] = {
    "I": (
        "Idealised as two flanges b x tf and a web (h - 2 tf) x tw; root radii and flange "
        "taper ignored; idealised area not scaled to the printed area."
    ),
    "channel": (
        "Idealised as two flanges b x tf (from the back of the web) and a web (h - 2 tf) x tw; "
        "root radii and flange taper ignored; idealised area not scaled to the printed area."
    ),
    "equal_angle": (
        "Idealised as two legs, A x t and (A - t) x t; radii ignored; idealised area not "
        "scaled to the printed area; moduli about the axis parallel to a leg."
    ),
    "SHS": (
        "IS 4923 Table 1 printed I, Z, S (corner radii 2t outside, t inside, Annex A); idealised "
        "area is the sharp-cornered box; surface area is the external face only."
    ),
    "RHS": (
        "IS 4923 Table 2 printed I, Z, S (corner radii 2t outside, t inside, Annex A); idealised "
        "area is the sharp-cornered box; surface area is the external face only."
    ),
}

_Rect = tuple[float, float, float, float]  # x0, x1, y0, y1


@dataclass(frozen=True)
class CatalogueSection:
    """One row of SP 6(1) Table I to III or IS 4923 Table 1 or 2, with printed and computed values.

    ``surface_area_per_m`` is the outline of both faces of every plate for rolled shapes and the
    EXTERNAL face only for hollow sections (the figure for painting a closed section).
    """

    designation: str
    shape: Shape
    table: str
    series: str | None
    # Raw printed dimensions (mm).
    h: float | None
    b: float | None
    tf: float | None
    tw: float | None
    r1: float
    r2: float
    t: float | None
    leg: float | None
    flange_slope_deg: float | None
    # Printed properties, converted.
    mass_per_m: float
    area_mm2: float
    printed_zxx_mm3: float
    printed_zyy_mm3: float | None
    # Elastic properties (printed Z, I).
    w_el_major: float
    w_el_minor: float
    second_moment_major: float
    second_moment_minor: float
    i_uu: float | None
    i_vv: float | None
    # Computed from the idealised geometry.
    w_pl_major: float
    w_pl_minor: float
    idealised_area_mm2: float
    surface_area_per_m: float
    notes: tuple[str, ...]
    # Hollow sections only (None for rolled shapes).
    outer_corner_radius: float | None = None
    internal_surface_area_per_m: float | None = None

    @property
    def ideal_area_ratio(self) -> float:
        """Idealised area divided by printed area."""
        return self.idealised_area_mm2 / self.area_mm2

    @property
    def is_hollow(self) -> bool:
        """True for the IS 4923 square and rectangular hollow shapes."""
        return self.shape in HOLLOW_SHAPES

    @property
    def flange_outstand_raw(self) -> float:
        """Raw outstand, no radius deducted.

        (b - tw)/2 for an I-section, b - tw for a channel, A - t for an angle. A hollow
        section has no outstand: ValueError (use ``flat_width_inner_raw``).
        """
        if self.is_hollow:
            raise ValueError("a hollow section has no outstand; see flat_width_inner_raw")
        if self.shape == "I":
            assert self.b is not None and self.tw is not None
            return (self.b - self.tw) / 2
        if self.shape == "channel":
            assert self.b is not None and self.tw is not None
            return self.b - self.tw
        assert self.leg is not None and self.t is not None
        return self.leg - self.t

    @property
    def flat_width_inner_raw(self) -> float | None:
        """Hollow only: clear inside width B - 2t between the inner faces, no radius deducted."""
        if not self.is_hollow:
            return None
        assert self.b is not None and self.t is not None
        return self.b - 2 * self.t

    @property
    def web_clear_depth_raw(self) -> float | None:
        """Raw clear web depth h - 2 tf, no radius deducted (None for an angle).

        For a hollow section this is the clear inside depth D - 2t.
        """
        if self.shape == "equal_angle":
            return None
        assert self.h is not None and self.tf is not None
        return self.h - 2 * self.tf


def _plastic_modulus(rects: list[_Rect], axis: Literal["x", "y"]) -> float:
    """Plastic modulus about the equal-area axis parallel to ``axis`` (x: horizontal axis)."""
    if axis == "x":
        spans = [(y0, y1, x1 - x0) for x0, x1, y0, y1 in rects]
    else:
        spans = [(x0, x1, y1 - y0) for x0, x1, y0, y1 in rects]
    total = sum((hi - lo) * w for lo, hi, w in spans)
    cuts = sorted({c for lo, hi, _ in spans for c in (lo, hi)})
    # Walk up the cut levels to find the level with half the area below.
    below = 0.0
    pna = cuts[0]
    for lower, upper in itertools.pairwise(cuts):
        width = sum(w for lo, hi, w in spans if lo <= lower and hi >= upper)
        piece = width * (upper - lower)
        if below + piece >= total / 2 - 1e-9:
            pna = lower + (total / 2 - below) / width
            break
        below += piece
    modulus = 0.0
    for lo, hi, w in spans:
        for a, c in ((lo, min(hi, pna)), (max(lo, pna), hi)):
            if c > a:
                modulus += w * (c - a) * abs((a + c) / 2 - pna)
    return modulus


def _geometry(shape: Shape, row: dict[str, Any]) -> tuple[list[_Rect], float]:
    """Idealised rectangles (x0, x1, y0, y1) in mm and the outline perimeter in mm."""
    if shape == "equal_angle":
        a, t = float(row["A"]), float(row["t"])
        rects = [(0.0, a, 0.0, t), (0.0, t, t, a)]
        return rects, 4 * a
    h, b, tf, tw = (float(row[k]) for k in ("h", "b", "tf", "tw"))
    web_depth = h - 2 * tf
    x_web = (b - tw) / 2 if shape == "I" else 0.0
    rects = [
        (0.0, b, 0.0, tf),
        (0.0, b, h - tf, h),
        (x_web, x_web + tw, tf, tf + web_depth),
    ]
    return rects, 2 * h + 4 * b - 2 * tw


def _build(shape: Shape, row: dict[str, Any]) -> CatalogueSection:
    rects, perimeter = _geometry(shape, row)
    ideal_area = sum((x1 - x0) * (y1 - y0) for x0, x1, y0, y1 in rects)
    area = float(row["a"]) * 100.0
    zxx = float(row["Zxx"]) * 1000.0
    if shape == "equal_angle":
        zyy: float | None = None
        w_el_minor = zxx
        i_major = i_minor = float(row["Ixx"]) * 1e4
        i_uu: float | None = float(row["Iuu"]) * 1e4
        i_vv: float | None = float(row["Ivv"]) * 1e4
        w_pl = _plastic_modulus(rects, "x")
        w_pl_minor = w_pl
        leg: float | None = float(row["A"])
        t: float | None = float(row["t"])
        h = b = tf = tw = None
        slope = None
    else:
        zyy = float(row["Zyy"]) * 1000.0
        w_el_minor = zyy
        i_major = float(row["Ixx"]) * 1e4
        i_minor = float(row["Iyy"]) * 1e4
        i_uu = i_vv = None
        w_pl = _plastic_modulus(rects, "x")
        w_pl_minor = _plastic_modulus(rects, "y")
        leg = t = None
        h, b, tf, tw = (float(row[k]) for k in ("h", "b", "tf", "tw"))
        slope = float(row["slope"])
    return CatalogueSection(
        designation=row["designation"],
        shape=shape,
        table=_TABLE_KEY[shape],
        series=row.get("series"),
        h=h,
        b=b,
        tf=tf,
        tw=tw,
        r1=float(row["r1"]),
        r2=float(row["r2"]),
        t=t,
        leg=leg,
        flange_slope_deg=slope,
        mass_per_m=float(row["w"]),
        area_mm2=area,
        printed_zxx_mm3=zxx,
        printed_zyy_mm3=zyy,
        w_el_major=zxx,
        w_el_minor=w_el_minor,
        second_moment_major=i_major,
        second_moment_minor=i_minor,
        i_uu=i_uu,
        i_vv=i_vv,
        w_pl_major=w_pl,
        w_pl_minor=w_pl_minor,
        idealised_area_mm2=ideal_area,
        surface_area_per_m=perimeter / 1000.0,
        notes=(_IDEALISATION_NOTES[shape],),
    )


def _hollow_perimeters(d: float, b: float, t: float) -> tuple[float, float]:
    """External and internal perimeters (mm) with outside radius 2t and inside radius t."""
    r_out = HOLLOW_OUTER_RADIUS_FACTOR * t
    r_in = HOLLOW_INNER_RADIUS_FACTOR * t
    external = 2 * (d + b) - (8 - 2 * math.pi) * r_out
    internal = 2 * ((d - 2 * t) + (b - 2 * t)) - (8 - 2 * math.pi) * r_in
    return external, internal


def _build_hollow(shape: Shape, row: dict[str, Any]) -> CatalogueSection:
    d = float(row["D"])
    b = float(row["B"]) if shape == "RHS" else d
    t = float(row["t"])
    if shape == "RHS":
        i_major, i_minor = float(row["Ixx"]) * 1e4, float(row["Iyy"]) * 1e4
        z_major, z_minor = float(row["Zxx"]) * 1e3, float(row["Zyy"]) * 1e3
        s_major, s_minor = float(row["Sxx"]) * 1e3, float(row["Syy"]) * 1e3
    else:
        i_major = i_minor = float(row["I"]) * 1e4
        z_major = z_minor = float(row["Z"]) * 1e3
        s_major = s_minor = float(row["S"]) * 1e3
    external, internal = _hollow_perimeters(d, b, t)
    return CatalogueSection(
        designation=row["designation"],
        shape=shape,
        table=_TABLE_KEY[shape],
        series=None,
        h=d,
        b=b,
        tf=t,
        tw=t,
        r1=HOLLOW_OUTER_RADIUS_FACTOR * t,
        r2=HOLLOW_INNER_RADIUS_FACTOR * t,
        t=t,
        leg=None,
        flange_slope_deg=None,
        mass_per_m=float(row["w"]),
        area_mm2=float(row["a"]) * 100.0,
        printed_zxx_mm3=z_major,
        printed_zyy_mm3=z_minor,
        w_el_major=z_major,
        w_el_minor=z_minor,
        second_moment_major=i_major,
        second_moment_minor=i_minor,
        i_uu=None,
        i_vv=None,
        w_pl_major=s_major,
        w_pl_minor=s_minor,
        idealised_area_mm2=2 * t * (d + b - 2 * t),
        surface_area_per_m=external / 1000.0,
        notes=(_IDEALISATION_NOTES[shape],),
        outer_corner_radius=HOLLOW_OUTER_RADIUS_FACTOR * t,
        internal_surface_area_per_m=internal / 1000.0,
    )


@cache
def _read_hollow() -> dict[str, Any]:
    text = files("stainless_csm.data").joinpath("is4923_sections.json").read_text(encoding="utf-8")
    data: dict[str, Any] = json.loads(text)
    return data


@cache
def _read_catalogue() -> dict[str, Any]:
    text = files("stainless_csm.data").joinpath("sp6_1_sections.json").read_text(encoding="utf-8")
    data: dict[str, Any] = json.loads(text)
    return data


def load_catalogue(shapes: tuple[Shape, ...] = ROLLED_SHAPES) -> list[CatalogueSection]:
    """Sections of the chosen shapes, in printed order (duplicate designations differ in mass).

    The default is the three SP 6(1) rolled shapes; pass ``HOLLOW_SHAPES`` (or call
    ``load_hollow_catalogue``) for the IS 4923 square and rectangular hollow sections.
    """
    out: list[CatalogueSection] = []
    for shape in shapes:
        if shape in HOLLOW_SHAPES:
            out.extend(_build_hollow(shape, row) for row in _read_hollow()[_TABLE_KEY[shape]])
        else:
            out.extend(_build(shape, row) for row in _read_catalogue()[_TABLE_KEY[shape]])
    return out


def load_hollow_catalogue() -> list[CatalogueSection]:
    """The 62 square (Table 1) and 26 rectangular (Table 2) IS 4923:1997 hollow sections."""
    return load_catalogue(HOLLOW_SHAPES)
