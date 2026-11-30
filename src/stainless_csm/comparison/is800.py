"""Mild steel to IS 800:2026: classification and cross-section resistances (comparison study).

Cross-section level only. Every result is labelled ``SCOPE_LABEL`` ("cross-section level; no
member buckling"): flexural, torsional and lateral-torsional buckling of the member are NOT
checked. Net-section rupture and holes are left out (no holes in the study).

Source: IS 800:2026 (Fourth Revision, October 2026). Clauses used:

* 9.2.4.1  E = 2.0e5 N/mm2.
* Table 1 viii (IS 2062, with 9.2.4.2)  fy of E250 by thickness, fu.
* Table 5 i  gamma_m0 = 1.10 (resistance governed by yielding).
* 10.7.1  gross properties read from tables; effective section = gross minus the area in
  excess of the effective plate width of a slender section.
* 10.8, Table 2 and Fig. 2A, 2C  classification and the effective width of slender elements.
* 13.2  tension, yielding of the gross section.
* 14.1.2, 14.3.2  compression: A_e f_y / gamma_m0 (the cross-section limit of f_cd), A_e = gross
  area for Class 1 to 3, effective area for Class 4.
* 15.2.1.2  bending, Md = beta_b Zp fy / gamma_m0 with the 1.2 Ze (simply supported and
  cantilever) or 1.5 Ze (other) limit; Class 4 from the beta_b definition in 15.2.2.
* 15.4.1, 15.4.1.1  plastic shear resistance and shear area; 16.2  combined shear and bending.
* 16.3.1.1, 16.3.1.2(c), Table 17  plastic and compact sections, combined N and M; 16.3.1.3
  semi-compact sections.

How the plate widths of Table 2 are measured (Fig. 2A of IS 800:2026; decided here because the
catalogue exposes raw dimensions only):

* I-section: flange outstand b = B / 2 (Fig. 2A draws b from the web centreline to the tip),
  web depth d = h - 2 tf (clear between the inner faces of the flanges). Root radii are NOT
  deducted from d and are not used: the SP 6(1) flange thickness is the mean thickness of the
  tapered flange, and 10.8.3 (c) allows tapered elements to be treated as flat with average
  thickness. This is slightly conservative.
* Channel: b = B (from the back of the web to the tip, as drawn), d = h - 2 tf.
* Equal angle: b = d = leg length A (Fig. 2A draws both legs full), t = leg thickness.
* Square and rectangular hollow sections (IS 4923, "SHS" / "RHS"): Fig. 2A draws b and d for
  a rectangular hollow section between the inner faces of the walls, with no corner radius
  deducted: b = B - 2t (flat width of the flange walls) and d = D - 2t (clear depth of the
  webs). This is read from the drawing; the IS 4923 outer radius is 2t and the flat part of
  the wall is B - 4t, so using B - 2t is slightly conservative. Table 2 ii names the "web of
  I, channel, H, box or RHS" and has no separate row for the flange of a box. The wall that
  lies parallel to the neutral axis (the compression flange, an internal element under
  uniform compression) is therefore classified with the axial-compression limits of row ii
  (27 / 33 / 37 epsilon); the wall perpendicular to the neutral axis uses the non-uniform
  stress, neutral axis at mid-depth limits (70 / 80 / 117 epsilon) in bending and the axial
  limits in compression. For minor-axis bending the roles of the two wall pairs swap. Class 4:
  every compression wall wider than 37 eps t (b in Fig. 2C) keeps an effective width 37 eps t,
  split half to each end; the same idealised sharp-cornered box as ``sections.py`` is used
  for the effective modulus, scaled to the printed IS 4923 Z. Plastic moduli are the printed
  S. Shear area from 15.4.1.1 b); combined N + M from 16.3.1.2 d) and Table 17 iii.
  Slender webs (d/t > 67 eps, 15.4.2) raise NotImplementedError; no IS 4923 row reaches it.
* Thickness for the yield stress band: the largest plate thickness of the section (flange or
  web, or the angle thickness), which gives the lowest fy of the section.
* Where the geometry of an effective section is needed (Class 4 modulus, 10.7.1 b), the same
  idealised rectangles as ``sections.py`` are used; printed areas and moduli are kept and
  the effective modulus is scaled by (printed Ze / idealised Ze) so the ratio is geometric only.
"""

import math
from dataclasses import dataclass, field
from typing import Literal

from stainless_csm.comparison.sections import CatalogueSection

SCOPE_LABEL = "cross-section level; no member buckling"

GAMMA_M0 = 1.10  # IS 800:2026 Table 5 i: resistance governed by yielding
E_MODULUS = 2.0e5  # IS 800:2026 9.2.4.1 b), N/mm2

TraceRow = tuple[str, str, str, str, str]  # symbol, formula, value, unit, clause
Action = Literal["compression", "bending_major", "bending_minor"]
BeamType = Literal["simply_supported", "other"]

# Limiting ratios, in units of epsilon (Table 2). None = not applicable.
_Limits = tuple[float | None, float | None, float, str]
_FLANGE: _Limits = (8.7, 9.7, 13.6, "Table 2 i, outstand under uniform compression")
_WEB_AXIAL: _Limits = (27.0, 33.0, 37.0, "Table 2 ii, web under axial compression")
_WEB_BENDING: _Limits = (
    70.0,
    80.0,
    117.0,
    "Table 2 ii, web, non-uniform stress, neutral axis at mid-depth",
)
_BOX_UNIFORM: _Limits = (
    27.0,
    33.0,
    37.0,
    "Table 2 ii (box or RHS), wall under uniform compression, inside width / t",
)
_ANGLE_BENDING: _Limits = (8.7, 9.7, 14.5, "Table 2 iii, angle in bending")
_ANGLE_AXIAL_LEG: _Limits = (None, None, 14.5, "Table 2 iv, single angle in compression")
_ANGLE_AXIAL_SUM: _Limits = (None, None, 22.3, "Table 2 iv, single angle in compression, (b+d)/t")

# Effective widths of slender elements (Fig. 2C: a and b "to be taken from Table 2").
_A_FLANGE = 13.6  # Table 2 i, column 6
_B_WEB = 37.0  # Table 2 ii, column 6, axial compression
_A_ANGLE_BENDING = 14.5  # Table 2 iii, column 6
_A_ANGLE_AXIAL = 22.3 / 2  # Table 2 iv: (b + d)/t <= 22.3 with b = d
_SHEAR_BUCKLING_D_TW = 67.0  # 15.4.2.1, times epsilon_w


def _fmt(value: float) -> str:
    return f"{value:.6g}"


def _row(symbol: str, formula: str, value: float, unit: str, clause: str) -> TraceRow:
    return (symbol, formula, _fmt(value), unit, clause)


# ----------------------------------------------------------------------------------------------
# Grade
# ----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class FyBand:
    """Yield stress for plate thickness up to ``upper_mm`` (None: no upper bound)."""

    upper_mm: float | None
    upper_inclusive: bool
    fy: float
    label: str


@dataclass(frozen=True)
class Is800Grade:
    """A structural steel grade of IS 800:2026 Table 1 (yield stress by thickness, fu)."""

    name: str
    designation: str
    bands: tuple[FyBand, ...]
    fu: float
    source: str
    e_modulus: float = E_MODULUS

    def fy_at(self, thickness_mm: float) -> float:
        """Yield stress (MPa) for the given plate thickness (mm)."""
        if thickness_mm <= 0:
            raise ValueError("thickness must be positive")
        for band in self.bands:
            if band.upper_mm is None:
                return band.fy
            if thickness_mm < band.upper_mm or (
                band.upper_inclusive and thickness_mm == band.upper_mm
            ):
                return band.fy
        raise ValueError("grade bands do not cover the thickness")

    def band_label(self, thickness_mm: float) -> str:
        fy = self.fy_at(thickness_mm)
        return next(b.label for b in self.bands if b.fy == fy)


# IS 800:2026 Table 1 viii (IS 2062): E250 (A, BR, B0, C), thickness d or t: <20, 20 to 40, >40.
E250 = Is800Grade(
    name="E250",
    designation="IS 2062 E250 (A, BR, B0, C)",
    bands=(
        FyBand(20.0, False, 250.0, "t < 20 mm"),
        FyBand(40.0, True, 240.0, "20 mm <= t <= 40 mm"),
        FyBand(None, True, 230.0, "t > 40 mm"),
    ),
    fu=410.0,
    source="IS 800:2026 Table 1 viii (IS 2062); E = 9.2.4.1 b)",
)


# ----------------------------------------------------------------------------------------------
# Geometry
# ----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class _Dims:
    shape: str
    big_b: float  # flange width B (I, channel)
    h: float
    tf: float
    tw: float
    d: float  # clear web depth h - 2 tf
    b_class: float  # flange outstand b for Table 2 (see module docstring)
    out_geom: float  # free outstand of the idealised flange, from the web face
    leg: float
    t: float


def _dims(s: CatalogueSection) -> _Dims:
    if s.is_hollow:
        assert s.h is not None and s.b is not None and s.t is not None
        # b_class and out_geom: clear inside width B - 2t (Fig. 2A), see the module docstring.
        return _Dims(
            s.shape, s.b, s.h, s.t, s.t, s.h - 2 * s.t, s.b - 2 * s.t, s.b - 2 * s.t, 0, s.t
        )
    if s.shape == "equal_angle":
        assert s.leg is not None and s.t is not None
        return _Dims("equal_angle", 0, 0, 0, 0, 0, s.leg, s.leg, s.leg, s.t)
    assert s.h is not None and s.b is not None and s.tf is not None and s.tw is not None
    if s.shape == "I":
        b_class, out_geom = s.b / 2, (s.b - s.tw) / 2
    else:
        b_class, out_geom = s.b, s.b - s.tw
    return _Dims(s.shape, s.b, s.h, s.tf, s.tw, s.h - 2 * s.tf, b_class, out_geom, 0, 0)


def _governing_thickness(s: CatalogueSection) -> float:
    dm = _dims(s)
    return dm.t if s.shape == "equal_angle" else max(dm.tf, dm.tw)


_Rect = tuple[float, float, float, float]  # x0, x1, y0, y1


def _gross_rects(s: CatalogueSection) -> list[_Rect]:
    """Idealised rectangles, the same as sections.py."""
    dm = _dims(s)
    if s.shape == "equal_angle":
        return [(0.0, dm.leg, 0.0, dm.t), (0.0, dm.t, dm.t, dm.leg)]
    xw = (dm.big_b - dm.tw) / 2 if s.shape == "I" else 0.0
    return [
        (0.0, dm.big_b, 0.0, dm.tf),
        (0.0, dm.big_b, dm.h - dm.tf, dm.h),
        (xw, xw + dm.tw, dm.tf, dm.h - dm.tf),
    ]


def _props(
    rects: list[_Rect], coord: Literal["x", "y"]
) -> tuple[float, float, float, float, float]:
    """Area, centroid, second moment about the centroidal axis, lowest and highest coordinate."""
    spans = [(y0, y1, x1 - x0) if coord == "y" else (x0, x1, y1 - y0) for x0, x1, y0, y1 in rects]
    area = sum((hi - lo) * w for lo, hi, w in spans)
    centroid = sum((hi - lo) * w * (lo + hi) / 2 for lo, hi, w in spans) / area
    inertia = sum(
        w * (hi - lo) ** 3 / 12 + (hi - lo) * w * ((lo + hi) / 2 - centroid) ** 2
        for lo, hi, w in spans
    )
    return area, centroid, inertia, min(lo for lo, _, _ in spans), max(hi for _, hi, _ in spans)


def _effective_rects(
    s: CatalogueSection,
    eps: float,
    coord: Literal["x", "y"],
    side: Literal["hi", "lo"],
    include_web: bool,
    angle_a: float,
) -> list[_Rect]:
    """Idealised effective rectangles with the compression side ``side`` reduced (Fig. 2C).

    The effective strip is kept next to the supported edge (the web, or the corner of an angle).
    """
    dm = _dims(s)
    if s.shape == "equal_angle":
        e = angle_a * eps * dm.t
        return [
            (0.0, min(dm.leg, e), 0.0, dm.t),
            (0.0, dm.t, dm.t, dm.t + min(dm.leg - dm.t, e)),
        ]
    flange_slender = dm.b_class / dm.tf > _A_FLANGE * eps
    e = min(dm.out_geom, _A_FLANGE * eps * dm.tf) if flange_slender else dm.out_geom
    is_i = s.shape == "I"
    xw = (dm.big_b - dm.tw) / 2 if is_i else 0.0
    y_top = dm.h - dm.tf
    web_slender = dm.d / dm.tw > _B_WEB * eps
    web_active = web_slender and (
        include_web or (s.shape == "channel" and coord == "x" and side == "lo")
    )
    if web_active:
        hw = min(_B_WEB * eps * dm.tw / 2, dm.d / 2)
        web = [(xw, xw + dm.tw, dm.tf, dm.tf + hw), (xw, xw + dm.tw, y_top - hw, y_top)]
    else:
        web = [(xw, xw + dm.tw, dm.tf, y_top)]

    def flange(y0: float, y1: float, reduce_lo: bool, reduce_hi: bool) -> _Rect:
        # I: outstands on both sides of the web; channel: only the tip side exists.
        x_lo = xw - e if (is_i and reduce_lo) else 0.0
        x_hi = xw + dm.tw + e if reduce_hi else dm.big_b
        return (x_lo, x_hi, y0, y1)

    if coord == "y":
        return [*_major_flanges(dm, xw, e, is_i, side == "hi", side == "lo"), *web]
    # coord == "x": bending about the vertical axis
    if side == "hi":
        return [flange(0.0, dm.tf, False, True), flange(y_top, dm.h, False, True), *web]
    if is_i:
        return [flange(0.0, dm.tf, True, False), flange(y_top, dm.h, True, False), *web]
    return [flange(0.0, dm.tf, False, False), flange(y_top, dm.h, False, False), *web]


def _major_flanges(
    dm: _Dims, xw: float, e: float, is_i: bool, reduce_top: bool, reduce_bot: bool
) -> list[_Rect]:
    def one(y0: float, y1: float, reduce: bool) -> _Rect:
        if not reduce:
            return (0.0, dm.big_b, y0, y1)
        if is_i:
            return (xw - e, xw + dm.tw + e, y0, y1)
        return (0.0, dm.tw + e, y0, y1)

    return [one(0.0, dm.tf, reduce_bot), one(dm.h - dm.tf, dm.h, reduce_top)]


def _hollow_effective_modulus(
    s: CatalogueSection, eps: float, axis: Literal["major", "minor"], include_web: bool
) -> float:
    """Effective modulus of a hollow section, mm3 (10.7.1 b, Fig. 2C).

    Idealised sharp-cornered box dd x bb (dd along the bending plane; the box is transposed for
    minor-axis bending). The compression flange (and the tension flange too when ``include_web``
    marks axial compression) keeps an effective width 37 eps t split half to each end; the
    webs are reduced the same way only when ``include_web``. Modulus to the compression fibre,
    scaled by printed Ze / idealised Ze, never above the printed Ze.
    """
    dm = _dims(s)
    t = dm.t
    dd, bb = (dm.h, dm.big_b) if axis == "major" else (dm.big_b, dm.h)
    half = _B_WEB * eps * t / 2
    flange_slender = (bb - 2 * t) / t > _B_WEB * eps
    web_slender = (dd - 2 * t) / t > _B_WEB * eps

    def flange(y0: float, y1: float, reduce: bool) -> list[_Rect]:
        if reduce and flange_slender:
            return [(0.0, t + half, y0, y1), (bb - t - half, bb, y0, y1)]
        return [(0.0, bb, y0, y1)]

    def web(x0: float, x1: float) -> list[_Rect]:
        if include_web and web_slender:
            hw = min(half, (dd - 2 * t) / 2)
            return [(x0, x1, t, t + hw), (x0, x1, dd - t - hw, dd - t)]
        return [(x0, x1, t, dd - t)]

    gross: list[_Rect] = [
        (0.0, bb, 0.0, t),
        (0.0, bb, dd - t, dd),
        (0.0, t, t, dd - t),
        (bb - t, bb, t, dd - t),
    ]
    rects = [
        *flange(0.0, t, include_web),
        *flange(dd - t, dd, True),
        *web(0.0, t),
        *web(bb - t, bb),
    ]
    _, c_g, i_g, _, hi_g = _props(gross, "y")
    _, c_e, i_e, _, hi_e = _props(rects, "y")
    z_gross = i_g / (hi_g - c_g)
    z_eff = i_e / (hi_e - c_e)
    w_el = s.w_el_major if axis == "major" else s.w_el_minor
    return min(w_el, w_el * z_eff / z_gross)


def _effective_modulus(
    s: CatalogueSection,
    eps: float,
    axis: Literal["major", "minor"],
    include_web: bool,
    angle_a: float,
) -> float:
    """Effective elastic modulus, mm3 (10.7.1 b, Fig. 2C), about the given axis.

    Section modulus of the effective rectangles to the extreme compression fibre of the gross
    section, lowest over the two senses of the moment, scaled by printed Ze / idealised Ze.
    """
    if s.is_hollow:
        return _hollow_effective_modulus(s, eps, axis, include_web)
    coord: Literal["x", "y"] = "y" if axis == "major" or s.shape == "equal_angle" else "x"
    w_el = s.w_el_major if axis == "major" else s.w_el_minor
    gross = _gross_rects(s)
    _, c_g, i_g, lo_g, hi_g = _props(gross, coord)
    z_gross = min(i_g / (hi_g - c_g), i_g / (c_g - lo_g))
    z_eff = math.inf
    for side in ("hi", "lo"):
        rects = _effective_rects(s, eps, coord, side, include_web, angle_a)
        _, c_e, i_e, _, _ = _props(rects, coord)
        dist = (hi_g - c_e) if side == "hi" else (c_e - lo_g)
        z_eff = min(z_eff, i_e / dist)
    return min(w_el, w_el * z_eff / z_gross)


# ----------------------------------------------------------------------------------------------
# Classification (10.8, Table 2)
# ----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Is800Element:
    """One plate element of the section with its ratio, limits (already times epsilon) and class."""

    name: str
    ratio_symbol: str
    ratio: float
    limit_plastic: float | None
    limit_compact: float | None
    limit_semi_compact: float
    element_class: int
    clause: str


@dataclass(frozen=True)
class Is800Classification:
    """Classification of the section for one action (compression, major or minor bending)."""

    designation: str
    shape: str
    action: str
    fy: float
    epsilon: float
    governing_thickness: float
    elements: tuple[Is800Element, ...]
    governing_class: int
    governing_element: str
    trace: tuple[TraceRow, ...]
    notes: tuple[str, ...]
    scope: str = SCOPE_LABEL


def _classify_ratio(ratio: float, eps: float, limits: _Limits) -> int:
    c1, c2, c3, _ = limits
    if c1 is not None and ratio <= c1 * eps:
        return 1
    if c2 is not None and ratio <= c2 * eps:
        return 2
    return 3 if ratio <= c3 * eps else 4


def _element(name: str, symbol: str, ratio: float, eps: float, limits: _Limits) -> Is800Element:
    c1, c2, c3, clause = limits
    return Is800Element(
        name,
        symbol,
        ratio,
        None if c1 is None else c1 * eps,
        None if c2 is None else c2 * eps,
        c3 * eps,
        _classify_ratio(ratio, eps, limits),
        clause,
    )


def classify(
    section: CatalogueSection, grade: Is800Grade, action: Action = "bending_major"
) -> Is800Classification:
    """Classify per 10.8 and Table 2 for the given action; the least favourable element governs.

    ``action``: ``compression`` (web under axial compression limits), ``bending_major`` (web
    with the neutral axis at mid-depth limits) or ``bending_minor``. Flange outstands are
    always taken as under uniform compression (the non-uniform rows of Table 2 give higher
    limits, so this is conservative for the Class 3 / Class 4 boundary).
    """
    dm = _dims(section)
    t_gov = _governing_thickness(section)
    fy = grade.fy_at(t_gov)
    eps = math.sqrt(250.0 / fy)  # Table 2 note 2
    notes: list[str] = []
    elements: list[Is800Element] = []
    if section.shape == "equal_angle":
        if action == "compression":
            elements.append(_element("leg b", "b/t", dm.leg / dm.t, eps, _ANGLE_AXIAL_LEG))
            elements.append(_element("leg d", "d/t", dm.leg / dm.t, eps, _ANGLE_AXIAL_LEG))
            elements.append(
                _element("legs b + d", "(b+d)/t", 2 * dm.leg / dm.t, eps, _ANGLE_AXIAL_SUM)
            )
            notes.append(
                "Table 2 iv has no Class 1 or 2 limits: an angle in compression is 3 or 4."
            )
        else:
            elements.append(_element("leg b", "b/t", dm.leg / dm.t, eps, _ANGLE_BENDING))
            elements.append(_element("leg d", "d/t", dm.leg / dm.t, eps, _ANGLE_BENDING))
            notes.append("Table 2 iii: both criteria must be satisfied.")
    elif section.is_hollow:
        wide, deep = dm.b_class, dm.d  # B - 2t and D - 2t
        if action == "compression":
            elements.append(_element("flange walls", "b/t", wide / dm.t, eps, _BOX_UNIFORM))
            elements.append(_element("web walls", "d/t", deep / dm.t, eps, _BOX_UNIFORM))
        elif action == "bending_major":
            elements.append(_element("flange walls", "b/t", wide / dm.t, eps, _BOX_UNIFORM))
            elements.append(_element("web walls", "d/t", deep / dm.t, eps, _WEB_BENDING))
        else:
            elements.append(_element("side walls", "d/t", deep / dm.t, eps, _BOX_UNIFORM))
            elements.append(_element("top and bottom walls", "b/t", wide / dm.t, eps, _WEB_BENDING))
            notes.append("Minor axis: the wall pairs swap roles (flange walls become the webs).")
        notes.append(
            "Hollow section: b = B - 2t, d = D - 2t (Fig. 2A, no corner radius deducted); the "
            "compression flange uses the row ii axial limits (no separate box flange row)."
        )
    else:
        elements.append(_element("flange outstand", "b/tf", dm.b_class / dm.tf, eps, _FLANGE))
        if action == "compression":
            elements.append(_element("web", "d/tw", dm.d / dm.tw, eps, _WEB_AXIAL))
        elif action == "bending_major":
            elements.append(_element("web", "d/tw", dm.d / dm.tw, eps, _WEB_BENDING))
        elif section.shape == "channel":
            elements.append(_element("web", "d/tw", dm.d / dm.tw, eps, _WEB_AXIAL))
            notes.append("Channel, minor axis: web taken as uniformly compressed (conservative).")
        else:
            notes.append("I-section, minor axis: the web lies on the neutral axis; flange governs.")
    governing = max(elements, key=lambda el: el.element_class)
    trace: list[TraceRow] = [
        _row("t", "largest plate thickness", t_gov, "mm", "Table 1 viii"),
        _row("f_y", f"{grade.name}, {grade.band_label(t_gov)}", fy, "MPa", "Table 1 viii"),
        _row("epsilon", "sqrt(250 / f_y)", eps, "-", "Table 2 note 2"),
    ]
    for el in elements:
        limits = " / ".join(
            "n.a." if v is None else _fmt(v)
            for v in (el.limit_plastic, el.limit_compact, el.limit_semi_compact)
        )
        trace.append(
            (
                el.name,
                f"{el.ratio_symbol} = {_fmt(el.ratio)}; limits class 1/2/3 = {limits}",
                str(el.element_class),
                "class",
                el.clause,
            )
        )
    trace.append(
        (
            "class",
            f"least favourable element: {governing.name}",
            str(governing.element_class),
            "class",
            "10.8.2, Table 2 note 4",
        )
    )
    return Is800Classification(
        designation=section.designation,
        shape=section.shape,
        action=action,
        fy=fy,
        epsilon=eps,
        governing_thickness=t_gov,
        elements=tuple(elements),
        governing_class=governing.element_class,
        governing_element=governing.name,
        trace=tuple(trace),
        notes=tuple(notes),
    )


# ----------------------------------------------------------------------------------------------
# Resistances
# ----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Is800Resistance:
    """A cross-section resistance (N or N mm) with its clause and trace."""

    action: str
    value: float
    unit: str
    clause: str
    section_class: int
    slender_reduction_used: bool
    fy: float
    trace: tuple[TraceRow, ...]
    notes: tuple[str, ...]
    scope: str = SCOPE_LABEL


def axial_tension_resistance(section: CatalogueSection, grade: Is800Grade) -> Is800Resistance:
    """T_dg = A_g f_y / gamma_m0 (13.2). Net-section rupture (13.3) is left out: no holes."""
    fy = grade.fy_at(_governing_thickness(section))
    td = section.area_mm2 * fy / GAMMA_M0
    trace = (
        _row("A_g", "printed gross area (SP 6(1))", section.area_mm2, "mm2", "10.7.1 a)"),
        _row("f_y", grade.name, fy, "MPa", "Table 1 viii"),
        _row("gamma_m0", "partial factor, yielding", GAMMA_M0, "-", "Table 5 i"),
        _row("T_dg", "A_g f_y / gamma_m0", td, "N", "13.2"),
    )
    return Is800Resistance(
        "tension",
        td,
        "N",
        "13.2",
        0,
        False,
        fy,
        trace,
        ("Net-section rupture and block shear (13.3, 13.4) omitted: no holes.",),
    )


def _effective_area(section: CatalogueSection, eps: float) -> tuple[float, float, list[TraceRow]]:
    """Effective area (mm2) and the deduction, for slender elements in compression (Fig. 2C)."""
    dm = _dims(section)
    rows: list[TraceRow] = []
    deduction = 0.0
    if section.shape == "equal_angle":
        e = _A_ANGLE_AXIAL * eps * dm.t
        if 2 * dm.leg / dm.t > 22.3 * eps or dm.leg / dm.t > 14.5 * eps:
            deduction = (max(0.0, dm.leg - e) + max(0.0, dm.leg - dm.t - e)) * dm.t
            rows.append(
                _row(
                    "b_eff",
                    "(22.3/2) eps t per leg (so that (b+d)/t = 22.3 eps)",
                    e,
                    "mm",
                    "Fig. 2C, Table 2 iv",
                )
            )
    elif section.is_hollow:
        e = _B_WEB * eps * dm.t
        for label, width in (("flange walls", dm.b_class), ("web walls", dm.d)):
            if width / dm.t > _B_WEB * eps:
                ded = 2 * (width - e) * dm.t
                deduction += ded
                rows.append(_row(f"b_eff ({label})", "37 eps t per wall", e, "mm", "Fig. 2C"))
                rows.append(
                    _row(f"dA ({label})", "2 (width - b_eff) t", ded, "mm2", "10.7.1 b) 1)")
                )
    else:
        n_out = 4 if section.shape == "I" else 2
        if dm.b_class / dm.tf > _A_FLANGE * eps:
            e = _A_FLANGE * eps * dm.tf
            ded = n_out * max(0.0, dm.out_geom - e) * dm.tf
            deduction += ded
            rows.append(_row("b_eff,f", "13.6 eps tf per outstand", e, "mm", "Fig. 2C, Table 2 i"))
            rows.append(
                _row("dA_f", f"{n_out} (outstand - b_eff,f) tf", ded, "mm2", "10.7.1 b) 1)")
            )
        if dm.d / dm.tw > _B_WEB * eps:
            e = _B_WEB * eps * dm.tw
            ded = max(0.0, dm.d - e) * dm.tw
            deduction += ded
            rows.append(_row("d_eff,w", "37 eps tw", e, "mm", "Fig. 2C, Table 2 ii"))
            rows.append(_row("dA_w", "(d - d_eff,w) tw", ded, "mm2", "10.7.1 b) 1)"))
    return section.area_mm2 - deduction, deduction, rows


def axial_compression_resistance(section: CatalogueSection, grade: Is800Grade) -> Is800Resistance:
    """N_c,Rd = A_e f_y / gamma_m0 (14.1.2 with f_cd at its cross-section limit f_y/gamma_m0).

    A_e is the gross area for Class 1 to 3 (14.3.2) and the effective area for Class 4
    (10.7.1 b) 1), 10.8.2 d), Fig. 2C). No flexural or torsional buckling.
    """
    cls = classify(section, grade, "compression")
    area_e, _deduction, rows = _effective_area(section, cls.epsilon)
    slender = cls.governing_class == 4
    if not slender:
        area_e, rows = section.area_mm2, []
    nc = area_e * cls.fy / GAMMA_M0
    trace = (
        *cls.trace,
        _row("A_g", "printed gross area (SP 6(1))", section.area_mm2, "mm2", "10.7.1 a)"),
        *rows,
        _row("A_e", "A_g (class 1-3) or A_g - deductions (class 4)", area_e, "mm2", "14.3.2"),
        _row("gamma_m0", "partial factor, yielding", GAMMA_M0, "-", "Table 5 i"),
        _row("N_c,Rd", "A_e f_y / gamma_m0", nc, "N", "14.1.2, 14.3.2"),
    )
    notes = [
        "Cross-section limit of f_cd = chi f_y / gamma_m0 at chi = 1 (14.1.2); "
        "member buckling (14.1.2.1) not applied."
    ]
    if slender:
        notes.append(
            "Class 4: effective width of Fig. 2C (strength beyond elastic local buckling is "
            "outside IS 800; 10.8.3 refers to IS 801)."
        )
        if section.shape == "equal_angle":
            notes.append(
                "Angle: effective leg taken as 11.15 eps t so that (b+d)/t = 22.3 eps "
                "(Table 2 iv); "
                "Fig. 2C gives only a eps t. Reading of the standard, not stated in it."
            )
    return Is800Resistance(
        "compression",
        nc,
        "N",
        "14.1.2, 14.3.2",
        cls.governing_class,
        slender,
        cls.fy,
        trace,
        tuple(notes),
    )


def _guard_shear_buckling(section: CatalogueSection, eps: float) -> None:
    dm = _dims(section)
    if section.shape != "equal_angle" and dm.d / dm.tw > _SHEAR_BUCKLING_D_TW * eps:
        raise NotImplementedError(
            f"{section.designation}: d/tw = {dm.d / dm.tw:.1f} exceeds 67 eps; the web is "
            "susceptible to shear buckling (15.2.1.1, 15.4.2), which is not implemented"
        )


def _guard_hollow_web(section: CatalogueSection, eps: float, axis: str) -> None:
    dm = _dims(section)
    web = dm.d if axis == "major" else dm.b_class
    if web / dm.t > _SHEAR_BUCKLING_D_TW * eps:
        raise NotImplementedError(
            f"{section.designation}: web d/t = {web / dm.t:.1f} exceeds 67 eps; shear buckling "
            "(15.4.2) is not implemented"
        )


def _bending(
    section: CatalogueSection,
    grade: Is800Grade,
    axis: Literal["major", "minor"],
    beam_type: BeamType,
    class_override: int | None = None,
    include_web: bool = False,
) -> Is800Resistance:
    cls = classify(section, grade, "bending_major" if axis == "major" else "bending_minor")
    if section.is_hollow:
        _guard_hollow_web(section, cls.epsilon, axis)
    elif axis == "major" or section.shape == "equal_angle":
        _guard_shear_buckling(section, cls.epsilon)
    section_class = max(cls.governing_class, class_override or 0)
    zp = section.w_pl_major if axis == "major" else section.w_pl_minor
    ze = section.w_el_major if axis == "major" else section.w_el_minor
    fy = cls.fy
    cap = 1.2 if beam_type == "simply_supported" else 1.5
    if section.is_hollow:
        zp_source, ze_source = "printed plastic modulus S (IS 4923)", "printed Z (IS 4923)"
    else:
        zp_source = "plastic modulus, idealised section (sections.py)"
        ze_source = "elastic modulus (SP 6(1) printed)"
    trace: list[TraceRow] = [
        *cls.trace,
        _row("Z_p", zp_source, zp, "mm3", "15.2.1.2"),
        _row("Z_e", ze_source, ze, "mm3", "15.2.1.2"),
        _row("gamma_m0", "partial factor, yielding", GAMMA_M0, "-", "Table 5 i"),
    ]
    notes: list[str] = []
    slender = section_class == 4
    if section_class <= 2:
        z_used = min(zp, cap * ze)
        clause = "15.2.1.2"
        trace.append(_row("beta_b", "1.0 (plastic, compact)", 1.0, "-", "15.2.1.2"))
        trace.append(
            _row("Z_used", f"min(Z_p, {cap} Z_e)", z_used, "mm3", "15.2.1.2, 1.2 / 1.5 limit")
        )
        if zp > cap * ze:
            notes.append(f"Limited to {cap} Ze f_y / gamma_m0 (15.2.1.2, serviceability).")
    elif section_class == 3:
        z_used = ze
        clause = "15.2.1.2"
        trace.append(_row("beta_b", "Z_e / Z_p (semi-compact)", ze / zp, "-", "15.2.1.2"))
        trace.append(_row("Z_used", "beta_b Z_p = Z_e", z_used, "mm3", "15.2.1.2"))
    else:
        angle_a = _A_ANGLE_BENDING
        z_used = _effective_modulus(section, cls.epsilon, axis, include_web, angle_a)
        clause = "15.2.2 (beta_b = Z_eff/Z_p), 10.7.1 b), Fig. 2C"
        trace.append(
            _row("Z_eff", "effective modulus to extreme compression fibre", z_used, "mm3", clause)
        )
        notes.append(
            "Class 4: 15.2.1.2 lists beta_b for Class 1 to 3 only; Z_eff / Z_p is taken from the "
            "beta_b definition in 15.2.2 (reading of the standard)."
        )
        if section.shape == "equal_angle":
            notes.append("Angle Class 4: both legs reduced to 14.5 eps t, lowest sense of moment.")
        if section.is_hollow:
            notes.append(
                "Hollow Class 4: compression flange reduced to an effective width 37 eps t "
                "(Fig. 2C), sharp-cornered box scaled to the printed Z."
            )
    md = z_used * fy / GAMMA_M0
    trace.append(_row("M_d", "Z_used f_y / gamma_m0", md, "N mm", clause))
    return Is800Resistance(
        f"bending_{axis}",
        md,
        "N mm",
        clause,
        section_class,
        slender,
        fy,
        tuple(trace),
        tuple(notes),
    )


def bending_resistance_major(
    section: CatalogueSection, grade: Is800Grade, beam_type: BeamType = "simply_supported"
) -> Is800Resistance:
    """Major-axis M_d (15.2.1.2) for a laterally supported beam; no lateral-torsional buckling."""
    return _bending(section, grade, "major", beam_type)


def bending_resistance_minor(
    section: CatalogueSection, grade: Is800Grade, beam_type: BeamType = "simply_supported"
) -> Is800Resistance:
    """Minor-axis M_d (15.2.1.2); lateral-torsional buckling does not govern (15.2.2 a)."""
    return _bending(section, grade, "minor", beam_type)


def shear_resistance(
    section: CatalogueSection, grade: Is800Grade, axis: Literal["major", "minor"] = "major"
) -> Is800Resistance:
    """V_d = A_v f_yw / (sqrt(3) gamma_m0) (15.4, 15.4.1), I and channel (hot rolled), hollow.

    A_v = h tw (major axis) or 2 b tf (minor axis) from 15.4.1.1 a); for a rectangular hollow
    section A h / (b + h) (loaded parallel to the depth) or A b / (b + h) (parallel to the
    width) from 15.4.1.1 b), with the printed area. Angles are not covered by
    15.4.1.1 and raise ValueError; webs with d/tw > 67 eps raise NotImplementedError.
    """
    if section.shape == "equal_angle":
        raise ValueError("15.4.1.1 gives no shear area for angles")
    dm = _dims(section)
    fy = grade.fy_at(_governing_thickness(section))
    eps = math.sqrt(250.0 / fy)
    if section.is_hollow:
        _guard_hollow_web(section, eps, axis)
        if axis == "major":
            av, expr = section.area_mm2 * dm.h / (dm.big_b + dm.h), "A h / (b + h)"
        else:
            av, expr = section.area_mm2 * dm.big_b / (dm.big_b + dm.h), "A b / (b + h)"
        vd = av * fy / (math.sqrt(3.0) * GAMMA_M0)
        trace = (
            _row("A_v", expr, av, "mm2", "15.4.1.1 b)"),
            _row("f_yw", grade.name, fy, "MPa", "Table 1 viii"),
            _row("V_d", "A_v f_yw / (sqrt(3) gamma_m0)", vd, "N", "15.4, 15.4.1"),
        )
        return Is800Resistance(f"shear_{axis}", vd, "N", "15.4.1", 0, False, fy, trace, ())
    if axis == "major":
        _guard_shear_buckling(section, eps)
        av, expr = dm.h * dm.tw, "h tw"
    else:
        av, expr = 2 * dm.big_b * dm.tf, "2 b tf"
    vd = av * fy / (math.sqrt(3.0) * GAMMA_M0)
    trace = (
        _row("A_v", f"{expr} (hot rolled)", av, "mm2", "15.4.1.1 a)"),
        _row("f_yw", grade.name, fy, "MPa", "Table 1 viii"),
        _row("V_d", "A_v f_yw / (sqrt(3) gamma_m0)", vd, "N", "15.4, 15.4.1"),
    )
    return Is800Resistance(f"shear_{axis}", vd, "N", "15.4.1", 0, False, fy, trace, ())


# ----------------------------------------------------------------------------------------------
# Checks
# ----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Is800Check:
    """Result of ``check``: utilisation, pass/fail and the resistances behind it."""

    case: str
    utilisation: float
    passed: bool
    governing_clause: str
    section_class: int
    shear_utilisation: float | None
    resistances: tuple[Is800Resistance, ...]
    trace: tuple[TraceRow, ...]
    notes: tuple[str, ...]
    scope: str = SCOPE_LABEL
    designation: str = field(default="")


def _interaction(
    section: CatalogueSection,
    cls: int,
    n: float,
    nd: float,
    m_maj: float,
    md_maj: float,
    m_min: float,
    md_min: float,
) -> tuple[float, str, list[TraceRow]]:
    """Section interaction value (<= 1 passes), clause and trace (16.3.1)."""
    n_r = n / nd if nd > 0 else 0.0
    r_maj = m_maj / md_maj if md_maj > 0 else 0.0
    r_min = m_min / md_min if md_min > 0 else 0.0
    rows: list[TraceRow] = [
        _row("n", "N / N_d", n_r, "-", "16.3.1.1"),
        _row("M_z/M_dz", "major-axis moment ratio", r_maj, "-", "16.3.1.1"),
        _row("M_y/M_dy", "minor-axis moment ratio", r_min, "-", "16.3.1.1"),
    ]
    if cls <= 2 and section.shape == "I" and n_r < 1.0:
        mndz = min(md_maj, 1.11 * md_maj * (1.0 - n_r))
        mndy = md_min if n_r <= 0.2 else min(md_min, 1.56 * md_min * (1.0 - n_r) * (n_r + 0.6))
        a1, a2 = max(5.0 * n_r, 1.0), 2.0
        t_min = m_min / mndy if m_min > 0 else 0.0
        t_maj = m_maj / mndz if m_maj > 0 else 0.0
        rows.append(_row("M_ndz", "min(M_dz, 1.11 M_dz (1 - n))", mndz, "N mm", "16.3.1.2 c)"))
        rows.append(
            _row("M_ndy", "M_dy (n <= 0.2) or 1.56 M_dy (1-n)(n+0.6)", mndy, "N mm", "16.3.1.2 c)")
        )
        rows.append(_row("alpha_1, alpha_2", "5n >= 1, 2", a1, "-", "Table 17 i"))
        # One term only: report the base ratio (pass/fail identical to term <= 1).
        value = max(t_min, t_maj) if t_min == 0.0 or t_maj == 0.0 else t_min**a1 + t_maj**a2
        rows.append(
            _row(
                "U",
                "(M_y/M_ndy)^a1 + (M_z/M_ndz)^a2 (single term: base ratio)",
                value,
                "-",
                "16.3.1.1",
            )
        )
        return value, "16.3.1.1, 16.3.1.2 c), Table 17", rows
    if cls <= 2 and section.is_hollow and n_r < 1.0:
        return _hollow_interaction(section, n_r, m_maj, md_maj, m_min, md_min, rows)
    value = n_r + r_min + r_maj
    clause = "16.3.1.3" if cls == 3 else "16.3.1.1 (conservative linear form)"
    if cls == 4:
        clause = "16.3.1.3 applied to effective properties (reading of the standard)"
    rows.append(_row("U", "N/N_d + M_y/M_dy + M_z/M_dz", value, "-", clause))
    return value, clause, rows


def _hollow_interaction(
    section: CatalogueSection,
    n_r: float,
    m_maj: float,
    md_maj: float,
    m_min: float,
    md_min: float,
    rows: list[TraceRow],
) -> tuple[float, str, list[TraceRow]]:
    """16.3.1.1 with 16.3.1.2 d) and Table 17 iii for a Class 1 or 2 rectangular hollow section."""
    dm = _dims(section)
    area = section.area_mm2
    a_f = min(0.5, (area - 2 * dm.h * dm.tw) / area)
    a_w = min(0.5, (area - 2 * dm.big_b * dm.tf) / area)
    mndy = min(md_min, md_min * (1.0 - n_r) / (1.0 - 0.5 * a_f))
    mndz = min(md_maj, md_maj * (1.0 - n_r) / (1.0 - 0.5 * a_w))
    denom = 1.0 - 1.13 * n_r**2
    alpha = 6.0 if denom <= 0 else min(6.0, 1.66 / denom)
    t_min = m_min / mndy if m_min > 0 else 0.0
    t_maj = m_maj / mndz if m_maj > 0 else 0.0
    rows.append(_row("M_ndy", "min(M_dy, M_dy (1-n)/(1-0.5 a_f))", mndy, "N mm", "16.3.1.2 d)"))
    rows.append(_row("M_ndz", "min(M_dz, M_dz (1-n)/(1-0.5 a_w))", mndz, "N mm", "16.3.1.2 d)"))
    rows.append(
        _row("alpha_1 = alpha_2", "min(6, 1.66/(1 - 1.13 n^2))", alpha, "-", "Table 17 iii")
    )
    if t_min == 0.0 or t_maj == 0.0:
        # One term only: report the base ratio (pass/fail identical to term <= 1).
        value = max(t_min, t_maj)
        formula = "(M/M_nd)^alpha <= 1 (single term: base ratio)"
    else:
        value = t_min**alpha + t_maj**alpha
        formula = "(M_y/M_ndy)^alpha_1 + (M_z/M_ndz)^alpha_2"
    rows.append(_row("U", formula, value, "-", "16.3.1.1"))
    return value, "16.3.1.1, 16.3.1.2 d), Table 17 iii", rows


def check(
    section: CatalogueSection,
    grade: Is800Grade,
    n_ed: float = 0.0,
    m_ed_major: float = 0.0,
    m_ed_minor: float = 0.0,
    v_ed_major: float = 0.0,
    t_ed: float = 0.0,
    beam_type: BeamType = "simply_supported",
) -> Is800Check:
    """Cross-section check. ``n_ed`` is compression (N), ``t_ed`` tension (N), moments in N mm.

    Cases: pure compression, pure tension, pure bending, combined N + M (16.3.1.1 for Class 1/2,
    16.3.1.3 for Class 3, and the same linear form with effective properties for Class 4).
    The combined section class is the worst of the compression class and the bending classes
    (conservative: the stress distribution of 16.3.1 is not resolved). ``v_ed_major`` adds the
    shear check 15.4 and, above 0.6 V_d, the reduced moment of 16.2 (I and channel, major axis).
    """
    for name, v in (
        ("n_ed", n_ed),
        ("m_ed_major", m_ed_major),
        ("m_ed_minor", m_ed_minor),
        ("v_ed_major", v_ed_major),
        ("t_ed", t_ed),
    ):
        if v < 0:
            raise ValueError(
                f"{name} must be zero or positive (compression positive, tension in t_ed)"
            )
    if n_ed > 0 and t_ed > 0:
        raise ValueError("give either n_ed (compression) or t_ed (tension), not both")
    if n_ed == t_ed == m_ed_major == m_ed_minor == v_ed_major == 0:
        raise ValueError("no action given")
    resistances: list[Is800Resistance] = []
    trace: list[TraceRow] = []
    notes: list[str] = []
    has_m = m_ed_major > 0 or m_ed_minor > 0
    n_force = n_ed if n_ed > 0 else t_ed
    comp = tens = None
    if n_ed > 0:
        comp = axial_compression_resistance(section, grade)
        resistances.append(comp)
    if t_ed > 0:
        tens = axial_tension_resistance(section, grade)
        resistances.append(tens)
    # Class of the section for the combined case: worst of the compression and bending classes.
    classes = [comp.section_class] if comp is not None else []
    for axis, m in (("bending_major", m_ed_major), ("bending_minor", m_ed_minor)):
        if m > 0:
            classes.append(classify(section, grade, axis).governing_class)  # type: ignore[arg-type]
    section_class = max(classes, default=0)

    case: str
    util: float
    clause: str
    if not has_m and n_force == 0:
        # shear only
        case, util, clause = "shear", 0.0, "15.4"
    elif not has_m:
        res = comp or tens
        assert res is not None
        util = n_force / res.value
        case = "pure compression" if comp else "pure tension"
        clause = res.clause
        trace.extend(res.trace)
        trace.append(_row("U", "N_Ed / resistance", util, "-", clause))
    else:
        include_web = comp is not None and comp.section_class == 4
        md_maj = md_min = 0.0
        if m_ed_major > 0:
            r = _bending(section, grade, "major", beam_type, section_class, include_web)
            resistances.append(r)
            md_maj = r.value
        if m_ed_minor > 0:
            r = _bending(section, grade, "minor", beam_type, section_class, include_web)
            resistances.append(r)
            md_min = r.value
        v_notes: list[str] = []
        if v_ed_major > 0 and m_ed_major > 0:
            md_maj, v_notes = _reduce_for_shear(section, grade, v_ed_major, md_maj, section_class)
            notes.extend(v_notes)
        if n_force == 0:
            if m_ed_major > 0 and m_ed_minor > 0:
                case = "biaxial bending"
            else:
                case = "pure bending major" if m_ed_major > 0 else "pure bending minor"
        else:
            case = "combined N + M" if comp else "combined T + M"
        nd = 0.0
        if n_force > 0:
            nd = comp.value if comp is not None else _tension_nd(tens)
        util, clause, rows = _interaction(
            section, section_class, n_force, nd, m_ed_major, md_maj, m_ed_minor, md_min
        )
        for r in resistances:
            trace.extend(r.trace)
        trace.extend(rows)
        if comp is None and tens is not None:
            notes.append("Tension with moment: 16.3.1 uses N_d = T_d (13.2); 16.3.2.1 not applied.")
        if n_force > 0 and comp is not None and section_class == 4:
            notes.append("Class 4 combined check uses effective area and effective modulus.")
    shear_util: float | None = None
    if v_ed_major > 0:
        vres = shear_resistance(section, grade, "major")
        resistances.append(vres)
        shear_util = v_ed_major / vres.value
        trace.extend(vres.trace)
        trace.append(_row("V_Ed/V_d", "shear utilisation", shear_util, "-", "15.4"))
        if case == "shear":
            util = shear_util
            clause = "15.4"
    passed = util <= 1.0 and (shear_util is None or shear_util <= 1.0)
    return Is800Check(
        case=case,
        utilisation=util,
        passed=passed,
        governing_clause=clause,
        section_class=section_class,
        shear_utilisation=shear_util,
        resistances=tuple(resistances),
        trace=tuple(trace),
        notes=tuple(notes),
        designation=section.designation,
    )


def _tension_nd(tens: Is800Resistance | None) -> float:
    assert tens is not None
    return tens.value


def _reduce_for_shear(
    section: CatalogueSection, grade: Is800Grade, v_ed: float, md: float, section_class: int
) -> tuple[float, list[str]]:
    """M_dv of 16.2 for V_Ed > 0.6 V_d (I and channel, major axis, Class 1 to 3; hollow Class 3)."""
    vres = shear_resistance(section, grade, "major")
    if v_ed <= 0.6 * vres.value:
        return md, ["V_Ed <= 0.6 V_d: no moment reduction (16.2.1)."]
    if section_class == 4 or section.shape == "equal_angle":
        raise NotImplementedError("high shear with Class 4 or angle sections is not implemented")
    fy = vres.fy
    ze = section.w_el_major
    if section_class == 3:
        return ze * fy / GAMMA_M0, ["V_Ed > 0.6 V_d: M_dv = Z_e f_y / gamma_m0 (16.2.2 b)."]
    if section.is_hollow:
        raise NotImplementedError(
            "high shear (V_Ed > 0.6 V_d) with a Class 1 or 2 hollow section: M_fd of 16.2.2 a) "
            "for the area outside the shear area is not implemented"
        )
    dm = _dims(section)
    mfd = dm.big_b * dm.tf * (dm.h - dm.tf) * fy / GAMMA_M0
    beta = (2.0 * v_ed / vres.value - 1.0) ** 2
    mdv = min(md - beta * (md - mfd), 1.2 * ze * fy / GAMMA_M0)
    return mdv, [
        "V_Ed > 0.6 V_d: M_dv = M_d - beta (M_d - M_fd) <= 1.2 Z_e f_y / gamma_m0 (16.2.2 a); "
        "M_fd from the two flanges of the idealised section."
    ]
