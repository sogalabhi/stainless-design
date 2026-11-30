"""M_c,Rd of 8.2.4 for the section templates of the CSM engine (B.6.3.1(2), Formula B.18).

The six templates of ``sections.templates`` are mapped to the plates that Tables 7.2 to 7.4 and
8.2.2(5) classify, with the flat widths the templates already derive (and which the review of
2026-11-30 confirmed):

* I-section: web (internal, c_w) and the four flange outstands (c_f); major and minor axis.
* Channel: web (internal) and two flange outstands; major axis as an I-section, minor axis with the
  conservative uniform-compression limits.
* T-section: flange outstands (c_f) and the stem (an outstand of the typed c_stem). Minor axis
  (the axis of symmetry): the flange carries the elastic stress ratio, the stem lies on the neutral
  axis. Major axis: both outstands with the uniform-compression limits (conservative).
* Angle: Table 7.4 (h/t and (b + h)/2t) and the two legs as outstands of Table 7.3, with c = leg - t
  - r. Class 3 at best; a Class 4 angle is not iterated (its effective properties are about the
  principal axes).
* Rectangular hollow section: four internal plates, c = h - 3t and b - 3t (8.2.2(5)); the walls
  across the bending axis are in bending, the others in uniform compression.
* Circular hollow section: Table 7.4, d_e/t with d_e = d. Class 4 is outside the standard's own
  rules for bending (EN 1993-1-6, per the NOTE of Table 7.4).

Welded I-sections, channels and T-sections use the "welded (excluding laser welded)" rows and
Formulas (8.1), (8.2); everything else the "other sections" rows and Formulas (8.3), (8.4). A
rectangular hollow section or an angle carries no fabrication in the template, so the other rows are
used and a note says what the welded rows would give.

The gross area and second moments of the effective-width iteration are the computed properties of
the template (``sections.properties``), not printed ones.
"""

from dataclasses import dataclass, replace
from typing import Literal

from stainless_csm.core import units
from stainless_csm.core.errors import CSMError, InvalidSectionError
from stainless_csm.core.trace import CalcStep, Source, SourceKind, code
from stainless_csm.normal_method.classification import (
    ElementClassification,
    NormalClassification,
    class_from,
    classify_class_only,
    step,
)
from stainless_csm.normal_method.plates import (
    LABEL,
    Action,
    Axis,
    Geometry,
    Plate,
    epsilon,
)
from stainless_csm.normal_method.resistance import bending_resistance_geometry, gamma_step
from stainless_csm.sections.properties import SectionProperties, section_properties
from stainless_csm.sections.templates import (
    CHS,
    RHS,
    Angle,
    Channel,
    Fabrication,
    ISection,
    Template,
    TSection,
)

_AREA_SOURCE = Source(
    SourceKind.DERIVED,
    "Computed from the section template (geometry, not a rule of EN 1993-1-4): the polygon of the "
    "outline, Green's theorem",
)


class NormalMethodUnavailable(CSMError):
    """M_c,Rd of 8.2.4 cannot be computed for this section; the message says why."""


@dataclass(frozen=True)
class ComputedMcRd:
    """M_c,Rd by 8.2.4 for a template, with its class, the modulus behind it and the working."""

    value: float  # N mm
    section_class: int
    basis: str  # "W_pl f_y", "W_el f_y" or "W_eff f_y"
    modulus: float  # mm3
    welded: bool
    axis: str  # "y-y" or "z-z" (the axis of the template)
    trace: tuple[CalcStep, ...]
    notes: tuple[str, ...]
    classification: NormalClassification | None
    label: str = LABEL


def _welded(template: Template) -> bool:
    return (
        isinstance(template, ISection | Channel | TSection)
        and template.fabrication is Fabrication.WELDED
    )


def _corner(template: ISection | Channel | TSection) -> float:
    k = template.r if template.fabrication is Fabrication.ROLLED else template.s
    return 0.0 if k is None else k


def _gross(props: SectionProperties | None) -> tuple[Axis, Axis, float]:
    """The gross axes and area, or zeros when the properties could not be computed."""
    if props is None:
        return Axis("y", 0.0, 0.0, 1.0, 0.0, 0.0), Axis("x", 0.0, 0.0, 1.0, 0.0, 0.0), 0.0
    major = Axis("y", props.z_c, 0.0, props.height, props.i_y, props.w_el_y)
    minor = Axis("x", props.y_c, 0.0, props.width, props.i_z, props.w_el_z)
    return major, minor, props.area


def _geometry(
    shape: str,
    plates: tuple[Plate, ...],
    props: SectionProperties | None,
    note: str,
    *,
    designation: str,
    axes: tuple[Axis, Axis] | None = None,
    is_hollow: bool = False,
    angle_legs: tuple[float, float, float] | None = None,
) -> Geometry:
    major, minor, area = _gross(props)
    if axes is not None:
        major, minor = axes
    return Geometry(
        shape,
        plates,
        area,
        major,
        minor,
        (note,),
        designation=designation,
        is_hollow=is_hollow,
        angle_legs=angle_legs,
        area_label="Gross area (section template)",
        area_clause="geometry, not a rule of EN 1993-1-4",
        area_source=_AREA_SOURCE,
    )


def _plates_i(t: ISection, k: float) -> tuple[Plate, ...]:
    c_w, c_f = (p.c for p in t.plates())
    h, b, tw, tf = t.h, t.b, t.tw, t.tf
    web = Plate("web", "web", "internal", tw, c_w, c_w, (b / 2, tf + k), (b / 2, h - tf - k))
    root_l, root_r = b / 2 - tw / 2 - k, b / 2 + tw / 2 + k
    flanges = tuple(
        Plate(
            f"{side} {pos} flange outstand",
            "flange outstand",
            "outstand",
            tf,
            c_f,
            c_f,
            (root, y),
            (tip, y),
        )
        for pos, y in (("bottom", tf / 2), ("top", h - tf / 2))
        for side, root, tip in (("left", root_l, 0.0), ("right", root_r, b))
    )
    return (*flanges, web)


def _plates_channel(t: Channel, k: float) -> tuple[Plate, ...]:
    c_w, c_f = (p.c for p in t.plates())
    h, b, tw, tf = t.h, t.b, t.tw, t.tf
    web = Plate("web", "web", "internal", tw, c_w, c_w, (tw / 2, tf + k), (tw / 2, h - tf - k))
    flanges = tuple(
        Plate(
            f"{pos} flange outstand",
            "flange outstand",
            "outstand",
            tf,
            c_f,
            c_f,
            (tw + k, y),
            (b, y),
        )
        for pos, y in (("bottom", tf / 2), ("top", h - tf / 2))
    )
    return (*flanges, web)


def _plates_t(t: TSection, k: float) -> tuple[Plate, ...]:
    flange_plate, stem_plate = t.plates()
    c_f, c_stem = flange_plate.c, stem_plate.c
    h, b, tw, tf = t.h, t.b, t.tw, t.tf
    y = h - tf / 2
    flanges = tuple(
        Plate(
            f"{side} flange outstand",
            "flange outstand",
            "outstand",
            tf,
            c_f,
            c_f,
            (root, y),
            (tip, y),
        )
        for side, root, tip in (("left", b / 2 - tw / 2 - k, 0.0), ("right", b / 2 + tw / 2 + k, b))
    )
    stem = Plate("stem", "stem", "outstand", tw, c_stem, c_stem, (b / 2, c_stem), (b / 2, 0.0))
    return (*flanges, stem)


def _plates_angle(t: Angle) -> tuple[Plate, ...]:
    t.plates()  # validates
    r = t.r or 0.0
    c_h, c_b = t.h - t.t - r, t.b - t.t - r
    return (
        Plate("leg h", "leg h", "outstand", t.t, c_h, t.h, (t.t / 2, 0.0), (t.t / 2, t.h)),
        Plate("leg b", "leg b", "outstand", t.t, c_b, t.b, (0.0, t.t / 2), (t.b, t.t / 2)),
    )


def _rhs_geometry(t: RHS, props: SectionProperties | None, about: str) -> Geometry:
    """Four internal plates, the depth D across the bending axis called the web height.

    About y-y the depth is h; about z-z it is b: the section is turned so that the bending axis is
    always the major axis of the geometry (the walls are alike under it).
    """
    if about == "y":
        depth, width = t.h, t.b
    else:
        depth, width = t.b, t.h
    plain = RHS(depth, width, t.t, t.r_o)
    web_p, flange_p = plain.plates()
    web_c, flange_c = web_p.c, flange_p.c
    tt = t.t

    def wall(name: str, group: str, c: float, centre: tuple[float, float], vertical: bool) -> Plate:
        half = c / 2
        a, b = (
            ((centre[0], centre[1] - half), (centre[0], centre[1] + half))
            if vertical
            else ((centre[0] - half, centre[1]), (centre[0] + half, centre[1]))
        )
        return Plate(name, group, "internal", tt, c, c, a, b)

    walls = (
        wall("left web", "web", web_c, (tt / 2, depth / 2), True),
        wall("right web", "web", web_c, (width - tt / 2, depth / 2), True),
        wall("bottom flange", "flange", flange_c, (width / 2, tt / 2), False),
        wall("top flange", "flange", flange_c, (width / 2, depth - tt / 2), False),
    )
    axes = None
    if props is not None:
        i_about, i_other = (props.i_y, props.i_z) if about == "y" else (props.i_z, props.i_y)
        w_about, w_other = (
            (props.w_el_y, props.w_el_z) if about == "y" else (props.w_el_z, props.w_el_y)
        )
        axes = (
            Axis("y", depth / 2, 0.0, depth, i_about, w_about),
            Axis("x", width / 2, 0.0, width, i_other, w_other),
        )
    note = (
        f"RHS flat widths (8.2.2(5)): web c = D - 3t = {web_c:.4g} mm (D = {depth:g} mm across the "
        f"bending axis), flange c = B - 3t = {flange_c:.4g} mm; the corner radius is not used."
    )
    return _geometry(
        "RHS", walls, props, note, designation="RHS template", axes=axes, is_hollow=True
    )


def geometry_of_template(
    template: Template, props: SectionProperties | None, about: str
) -> Geometry:
    """The plates and gross properties of a template (not a CHS), for bending about y or z."""
    if isinstance(template, RHS):
        return _rhs_geometry(template, props, about)
    if isinstance(template, ISection | Channel | TSection):
        k = _corner(template)
        if isinstance(template, ISection):
            shape, plates = "I", _plates_i(template, k)
        elif isinstance(template, Channel):
            shape, plates = "channel", _plates_channel(template, k)
        else:
            shape, plates = "T", _plates_t(template, k)
        corner = "r" if template.fabrication is Fabrication.ROLLED else "s"
        note = (
            f"{shape} template: flat widths of the template (8.2.2(5), {corner} = {k:g} mm), "
            "as the engine derives them for B.5."
        )
        return _geometry(shape, plates, props, note, designation=f"{shape} template")
    if isinstance(template, Angle):
        shape = "equal_angle" if template.h == template.b else "angle"
        note = (
            "Angle template: legs as outstands, c = leg - t - r (r = 0 where the root radius is "
            f"not given); Table 7.4 with h = {template.h:g}, b = {template.b:g}, "
            f"t = {template.t:g}."
        )
        return _geometry(
            shape,
            _plates_angle(template),
            props,
            note,
            designation="angle template",
            angle_legs=(template.h, template.b, template.t),
        )
    raise InvalidSectionError("A circular hollow section has no plates: use classify_chs_bending.")


def classify_chs_bending(d: float, t: float, f_y: float, fy_step: CalcStep) -> NormalClassification:
    """Table 7.4, circular hollow section in bending: d_e/t <= 50, 70, 280 eps^2 (d_e = d)."""
    eps = epsilon(f_y)
    ratio = d / t
    limits = (50 * eps**2, 70 * eps**2, 280 * eps**2)
    cls = class_from(ratio, limits)
    element = ElementClassification(
        "tube",
        "tube",
        d,
        t,
        ratio,
        "section in bending (d_e = d)",
        limits[0],
        limits[1],
        limits[2],
        cls,
        "Table 7.4",
    )
    trace = (
        fy_step,
        step(
            "epsilon",
            "Material parameter",
            "5.1.5(3)",
            "sqrt(235 / f_y)",
            f"sqrt(235 / {f_y:g})",
            eps,
            units.DIMENSIONLESS,
            code("5.1.5(3), Formula (5.2)"),
        ),
        step(
            "class(tube)",
            f"Table 7.4, section in bending: d_e/t = {ratio:.4g}, limits Class 1/2/3 = "
            + ", ".join(f"{v:.4g}" for v in limits),
            "7.5(1), Table 7.4",
            "smallest class whose limit is not exceeded",
            f"d_e/t = {ratio:.4g}",
            float(cls),
            units.DIMENSIONLESS,
            code("7.5(1), Table 7.4"),
        ),
        step(
            "class",
            "Section class for bending",
            "7.5(1)",
            "class of the tube",
            str(cls),
            float(cls),
            units.DIMENSIONLESS,
        ),
    )
    notes = (
        "Circular hollow section: Table 7.4 with d_e = d (8.2.2(6) and the NOTE of the table send "
        "d_e/t above 280 eps^2 to EN 1993-1-6).",
    )
    return NormalClassification(
        "CHS template", "", "bending_major", False, f_y, eps, (element,), cls, trace, notes
    )


def _retag(steps: tuple[CalcStep, ...]) -> list[CalcStep]:
    """The working with glossary-ready symbols, unique against the CSM trace (clause 8.2.4)."""
    seen: set[str] = set()
    tagged: list[CalcStep] = []
    for s in steps:
        sym = s.symbol
        if sym == "f_y":
            new = "f_y [8.2.4]"
        elif sym == "epsilon":
            new = "ε [8.2.4]"
        elif sym == "gamma_M0":
            new = "γ_M0 [8.2.4]"
        elif sym == "class":
            new = "class [section]"
        elif sym.startswith("class("):
            new = f"class [{sym[6:-1]}]"
        elif sym.startswith("k_sigma("):
            new = f"k_σ(ψ) [{sym[8:-1]}]"
        elif sym.startswith("lambda_p("):
            new = f"λ_p [{sym[9:-1]}, 8.2.2]"
        elif sym.startswith("rho("):
            new = f"ρ_p [{sym[4:-1]}]"
        elif sym == "A":
            new = "A [8.2.2]"
        elif sym.startswith("M_c,Rd,"):
            new = "M_c,Rd [8.2.4, computed]"
        else:
            new = sym
        if new in seen:
            continue
        seen.add(new)
        tagged.append(replace(s, symbol=new))
    return tagged


def computed_m_c_rd(
    template: Template,
    *,
    f_y: float,
    gamma_m0: float,
    about: str,
    w_el: float,
    w_pl: float,
) -> ComputedMcRd:
    """M_c,Rd of 8.2.4, Formula (8.8), of a template about its y-y or z-z axis.

    ``w_el`` and ``w_pl`` are the moduli the CSM bending run uses (typed or from the section
    properties), so the two resistances are on the same footing. ``f_y`` is the material's yield
    strength and ``gamma_m0`` the typed partial factor. Raises :class:`NormalMethodUnavailable`,
    with the reason, for a case 8.2.4 cannot be evaluated by this module.
    """
    fy_step = step(
        "f_y",
        "Yield strength of the material (Table 5.1 or typed)",
        "5.1.5(3)",
        "input",
        f"{f_y:g}",
        f_y,
        units.STRESS,
        Source(SourceKind.INPUT, "the material of this run"),
    )
    welded = _welded(template)
    if isinstance(template, CHS):
        c = classify_chs_bending(template.d, template.t, f_y, fy_step)
        if c.section_class == 4:
            raise NormalMethodUnavailable(
                "The circular hollow section is Class 4 in bending "
                f"(d/t = {template.d / template.t:.4g} is above 280 eps^2 = "
                f"{280 * epsilon(f_y) ** 2:.4g}); Table 7.4 sends it to EN 1993-1-6, which this "
                "tool does not have."
            )
        modulus, basis = (w_pl, "W_pl f_y") if c.section_class <= 2 else (w_el, "W_el f_y")
        symbol = basis.split()[0]
        value = modulus * f_y / gamma_m0
        res_trace = (
            *c.trace,
            gamma_step(gamma_m0),
            step(
                "M_c,Rd,major",
                f"Bending resistance, Class {c.section_class}",
                "8.2.4(1)",
                f"{symbol} f_y / gamma_M0",
                f"{modulus:.6g} x {f_y:g} / {gamma_m0:g}",
                value,
                units.MOMENT,
                code("8.2.4(1), Formula (8.8)"),
            ),
        )
        return ComputedMcRd(
            value,
            c.section_class,
            basis,
            modulus,
            False,
            "any",
            tuple(_retag(res_trace)),
            c.notes,
            c,
        )
    try:
        props: SectionProperties | None = section_properties(template)
    except InvalidSectionError:
        props = None  # needs a radius not given: only Class 1 to 3 can be evaluated
    geom = geometry_of_template(template, props, about)
    fabrication_known = isinstance(template, ISection | Channel | TSection)
    if isinstance(template, RHS):
        axis: Literal["major", "minor"] = "major"  # turned so that the bending axis is its major
    elif about == "y" or isinstance(template, Angle):
        axis = "major"  # an angle's class does not depend on the axis (uniform compression)
    else:
        axis = "minor"
    label = f"{about}-{about}"
    action: Action = "bending_major" if axis == "major" else "bending_minor"
    if classify_class_only(geom, action, welded, f_y) == 4:
        if isinstance(template, Angle):
            raise NormalMethodUnavailable(
                "The angle is Class 4: its effective modulus is about the principal axes, which "
                "this tool does not iterate."
            )
        if props is None:
            raise NormalMethodUnavailable(
                "The section is Class 4, so M_c,Rd needs the effective modulus, which needs the "
                "gross second moments of the section; the template lacks the radius for them "
                "(r_o of the hollow section or r of the angle)."
            )
    res = bending_resistance_geometry(
        geom,
        "",
        f_y,
        [fy_step],
        [],
        gamma_m0,
        axis=axis,
        w_el=w_el,
        w_pl=w_pl,
        w_pl_note="W_pl is the value the CSM bending run uses (typed, or from the section "
        "properties).",
        welded=welded,
        other=None if fabrication_known else geom,
        axis_label=label,
    )
    # the notes on "the other fabrication" belong to the catalogue study: a template's flat widths
    # are fixed by its fabrication, so what they would say here would mislead
    notes = list(dict.fromkeys(n for n in res.notes if "welded=" not in n))
    if not fabrication_known:
        notes.append(
            "The template carries no fabrication for this shape: the 'other sections' rows of "
            "Tables 7.2 and 7.3 and Formulas (8.3), (8.4) are used."
        )
    if res.section_class == 4:
        notes.append(
            "Class 4: W_eff is for the weaker bending sense (sagging or hogging); k_sigma and the "
            "position of the ineffective widths are from the SCI Design Manual Tables 5.3 and 5.4 "
            "(EN 1993-1-5 is not available)."
        )
    return ComputedMcRd(
        res.value,
        res.section_class or 0,
        res.basis,
        res.section_property,
        welded,
        label,
        tuple(_retag(res.trace)),
        tuple(notes),
        None,
    )
