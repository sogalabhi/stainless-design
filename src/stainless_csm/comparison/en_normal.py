"""Stainless steel, normal method (not CSM): EN 1993-1-4:2025, 7.5 and 8.2, cross-section level.

Label of every result: "cross-section level; no member buckling" (no 8.3 member checks, no shear,
no transverse force, no holes, no fatigue).

Sources
-------
* Classification: EN 1993-1-4:2025, 7.5(1) with Tables 7.2, 7.3 and 7.4; epsilon from 5.1.5(3),
  Formula (5.2); E and nu from 5.1.5(1) (E = 200 000 N/mm2, nu = 0,3).
* Class 4 effective widths: 8.2.2(5), reduction factor rho from Formulas (8.1) and (8.2) (welded
  sections, excluding laser welded) or (8.3) and (8.4) (other sections), relative plate
  slenderness from Formula (8.5); b-bar is c for flat elements and h for angles.
* Resistances: 8.2.3 Formula (8.7) (compression), 8.2.4 Formula (8.8) (bending). Tension:
  8.2.1(1) sends tension to EN 1993-1-1 (not available here); A f_y / gamma_M0 is used, the same
  form as Formula (8.7).
* Combined N and M: EN 1993-1-1:2022, 8.2.9.1 to 8.2.9.3, Formulas (8.43) to (8.58), read from
  the TS EN 1993-1-1:2022-12 edition (English text); 8.2.1(1) of EN 1993-1-4:2025 applies it.
* gamma_M0 is a required argument. 8.1(1) NOTE gives the recommended value 1,10 unless the
  National Annex differs, and the repository has no national-annex value, so the caller types
  it.
* EN 1993-1-5 is NOT available. The buckling factor k_sigma and the position of the ineffective
  widths (stress ratio psi, Tables 4.1 and 4.2) are taken from the SCI Design Manual for
  Structural Stainless Steel, 4th edition, Tables 5.3 (internal) and 5.4 (outstand), which
  reproduce EN 1993-1-5:2006 Tables 4.1 and 4.2. The 2024 edition of EN 1993-1-5 (6.4.1) has not
  been checked. This is flagged in the ``source`` of every k_sigma step.

Choices that are the study's, not the standard's
------------------------------------------------
* Fabrication: ``welded: bool``. False (the default) means "other sections" (Table 7.2 and 7.3
  row "Other", Formulas (8.3) and (8.4)); the SP 6(1) catalogue sections are hot rolled. True
  means welded excluding laser welded ((8.1), (8.2), rows "Welded"). Both rho values are
  reported in the notes.
* Yield strength: ``fy`` defaults to ``grade.fy`` (Table 5.1, sheet and plate). Table 5.1
  footnote a gives 180 N/mm2 for hot rolled open sections in strength class SC210; pass
  ``fy=180`` to use it (a note says so when the grade is in SC210).
* Flat widths c (Tables 7.2 to 7.4 give them as figures; the catalogue gives raw dimensions):
  rolled (``welded=False``): I-section web c = h - 2 tf - 2 r1, flange outstand c = (b - tw)/2 -
  r1; channel web c = h - 2 tf - 2 r1, flange outstand c = b - tw - r1; equal angle leg outstand
  c = A - t - r1, and h = b = A for Table 7.4. Welded (``welded=True``): the same without the r1
  deduction (the weld throat is not known). tf is the printed mean flange thickness; the toe
  radius r2 and the flange taper are ignored. For angles b-bar = h = A in (8.5), as 8.2.2(5)
  says.
* Classification per action. Compression: Table 7.2 "part subject to compression" and Table 7.3
  "part in pure compression". Major-axis bending: web "part subject to bending", compressed
  flange as pure compression. Minor-axis bending of an I-section: outstands with the elastic
  stress ratio of the gross section (Class 1 and 2 with alpha_c = 1, Class 3 with 17 or 21 eps
  sqrt(k_sigma)), the web lies on the neutral axis and is taken as Class 1. Channel minor-axis
  bending and every angle use the (conservative) uniform-compression limits. Angles: Table 7.4
  only has Class 3, so an angle is Class 3 at best.
* Combined N and M: EN 1993-1-4:2025, 8.2.1(1) applies EN 1993-1-1:2022, 8.2.9 to stainless
  steel (8.2.4 keeps W_pl f_y for Class 1 and 2, W_el f_y for Class 3, W_eff f_y for Class 4;
  8.2.1(3) excludes the semi-compact Annex B of EN 1993-1-1, so Class 3 uses (8.57) only). The
  class used for all resistances is the worst class of the actions present (the study's choice;
  the standard classifies the web under the combined stress). ``check`` then applies:

  - Class 1 and 2: Formula (8.43), M_Ed / M_N,Rd <= 1. M_N,Rd for doubly symmetric I-sections
    about y-y: M_pl,y,Rd if N_Ed <= 0,25 N_pl,Rd and N_Ed <= 0,5 h_w t_w f_y / gamma_M0
    ((8.45), (8.46)), else (8.48); about z-z: M_pl,z,Rd if N_Ed <= h_w t_w f_y / gamma_M0 (8.47),
    else (8.49) and (8.50). Rectangular hollow sections and welded boxes of uniform thickness
    (the plate box): (8.51) and (8.52). Bi-axial bending: (8.56) with alpha_y, alpha_z of
    8.2.9.1(9) (I-sections and rectangular hollow sections). A channel about the major axis uses
    the neglect conditions only; a channel about the minor axis, or about the major axis when
    they fail, raises NotImplementedError (8.2.9.1 has no formula). Angles are Class 3 at best.
    The utilisation is the larger of N_Ed / N_pl,Rd and the bending criterion, so the axial
    force alone stays within N_pl,Rd.
  - Class 3: Formula (8.57), sigma_x,Ed = |N_Ed| / A + |M_y,Ed| / W_el,y + |M_z,Ed| / W_el,z
    against f_y / gamma_M0 (W_el is the printed elastic modulus to the extreme fibre).
  - Class 4: Formula (8.58) with the effective properties, sigma_x,Ed = N_Ed / A_eff +
    (|M_y,Ed| + N_Ed e_N,y) / W_eff,y + (|M_z,Ed| + N_Ed e_N,z) / W_eff,z (e_N, the shift of
    the neutral axis of the effective area, 8.2.2.5; the SCI manual 5.4.1). Moments and e_N
    terms are added in absolute value (the signs are not tracked), which is conservative.
    For tension with bending the bending part uses W_eff, also conservative.
  - Tension or compression alone and pure bending give N_Rd and M_Rd of 8.2.3 and 8.2.4.
  Not implemented: the interaction with shear (EN 1993-1-1:2022, 8.2.10; V_Ed is not an input),
  the simplified Class 4 Formula (8.59), the Annex B elasto-plastic Class 3 alternative
  (excluded by EN 1993-1-4:2025, 8.2.1(3)), fastener holes, and M_N,Rd for rectangular solid,
  circular and elliptical sections (Formulas (8.44), (8.53) to (8.55); not in the catalogue).
* Class 4 bending: the stress ratio psi of every plate is recomputed from the neutral axis of
  the current effective section and the calculation is repeated until the neutral axis moves
  less than 1e-6 of the section depth (at most 100 passes, damped after 20). Both bending senses
  are solved and the smaller W_eff is kept (it matters for channels about the minor axis and for
  angles). EN 1993-1-5 and the SCI manual allow psi from the gross flange and the effective-
  flange web; the full iteration is the more refined reading and is not claimed to be the
  standard's wording (6.4.1(3), (4) of the 2024 edition not seen).
* Hollow sections (IS 4923 SHS and RHS, from ``load_hollow_catalogue``): four internal plates
  with c = h - 3t (webs) and b - 3t (flanges), 8.2.2(5) and Table 7.2; the outside corner radius
  (2t) is not used, unlike IS 800. Class 4 uses (8.3) and (8.4), the "other sections" rho
  (``welded=False``, the default; ``welded=True`` is for welded hollow sections). Webs are
  stressed in major, flanges in minor axis bending (psi = -1, bending limits); the other two
  walls are in uniform compression. W_pl is the printed IS 4923 plastic modulus S.
* Effective properties are the printed gross A and I of SP 6(1) minus the ineffective strips.
  Neutral axis positions for channels (minor axis) and angles come from the printed I and Z
  (distance to the far fibre = I / Z).
"""

import math
from dataclasses import dataclass
from typing import Literal

from stainless_csm.comparison.sections import CatalogueSection
from stainless_csm.core import units
from stainless_csm.core.errors import InvalidMaterialError, InvalidSectionError
from stainless_csm.core.trace import CalcStep, Source, SourceKind, code
from stainless_csm.materials.grade import Grade

LABEL = "cross-section level; no member buckling"

ELASTIC_MODULUS = 200_000.0  # N/mm2, EN 1993-1-4:2025, 5.1.5(1)
POISSON = 0.3  # EN 1993-1-4:2025, 5.1.5(1)

Action = Literal["compression", "bending_major", "bending_minor"]

SCI_CITATION = (
    "SCI Design Manual, Tables 5.3/5.4 (= EN 1993-1-5:2006 Tables 4.1, 4.2); "
    "2024 edition not checked"
)
_SCI = Source(SourceKind.TEXTBOOK, SCI_CITATION)
_TOL = 1e-9
_MAX_PASSES = 100
_DAMP_AFTER = 20
_CONVERGENCE = 1e-6

# ---------------------------------------------------------------------------------------------
# Buckling factors (SCI manual Tables 5.3 and 5.4) and reduction factors (8.1) to (8.4)
# ---------------------------------------------------------------------------------------------


def k_sigma_internal(psi: float) -> float:
    """k_sigma of an internal element, SCI Table 5.3, for -3 <= psi <= 1."""
    if not -3.0 - _TOL <= psi <= 1.0 + _TOL:
        raise ValueError(f"psi must be between -3 and 1 for an internal element, got {psi!r}.")
    if psi >= 1.0 - _TOL:
        return 4.0
    if psi > _TOL:
        return 8.2 / (1.05 + psi)
    if abs(psi) <= _TOL:
        return 7.81
    if psi > -1.0 + _TOL:
        return 7.81 - 6.29 * psi + 9.78 * psi**2
    if psi >= -1.0 - _TOL:
        return 23.9
    return 5.98 * (1.0 - psi) ** 2


def k_sigma_outstand(psi: float, *, tip_compressed: bool) -> float:
    """k_sigma of an outstand element, SCI Table 5.4.

    ``tip_compressed`` True: the larger compressive stress sigma_1 is at the free edge and
    psi = sigma_2 / sigma_1 is the ratio at the supported edge (-3 <= psi <= 1): 0,43; 0,57; 0,85;
    0,57 - 0,21 psi + 0,07 psi^2. False: sigma_1 is at the supported edge and psi is the ratio at
    the free edge (-1 <= psi <= 1): 0,43; 0,578 / (psi + 0,34); 1,70; 1,7 - 5 psi + 17,1 psi^2;
    23,8.
    """
    low = -3.0 if tip_compressed else -1.0
    if not low - _TOL <= psi <= 1.0 + _TOL:
        raise ValueError(f"psi must be between {low:g} and 1 for this outstand case, got {psi!r}.")
    if tip_compressed:
        return 0.57 - 0.21 * psi + 0.07 * psi**2
    if psi >= 1.0 - _TOL:
        return 0.43
    if psi > _TOL:
        return 0.578 / (psi + 0.34)
    if abs(psi) <= _TOL:
        return 1.70
    if psi > -1.0 + _TOL:
        return 1.7 - 5.0 * psi + 17.1 * psi**2
    return 23.8


def rho_internal(lambda_p: float, psi: float, *, welded: bool) -> float:
    """rho of an internal compression element: Formula (8.1) (welded) or (8.3) (other sections)."""
    if welded:
        limit = 0.328 + math.sqrt(0.100 - 0.003 * psi)
        if lambda_p <= limit:
            return 1.0
        return min(1.0, (0.655 * lambda_p - 0.003 * (3.0 + psi)) / lambda_p**2)
    limit = 0.386 + math.sqrt(0.089 - 0.02 * psi)
    if lambda_p <= limit:
        return 1.0
    return min(1.0, (0.772 * lambda_p - 0.02 * (3.0 + psi)) / lambda_p**2)


def rho_outstand(lambda_p: float, *, welded: bool) -> float:
    """rho of an outstand compression element: Formula (8.2) (welded) or (8.4) (other sections)."""
    if welded:
        if lambda_p <= 0.639:
            return 1.0
        return min(1.0, (0.655 * lambda_p - 0.01) / lambda_p**2)
    if lambda_p <= 0.748:
        return 1.0
    return min(1.0, (lambda_p - 0.188) / lambda_p**2)


def epsilon(fy: float) -> float:
    """Material parameter, EN 1993-1-4:2025, 5.1.5(3), Formula (5.2): sqrt(235 / f_y)."""
    if not math.isfinite(fy) or fy <= 0:
        raise InvalidMaterialError(f"f_y must be a positive number, got {fy!r}.")
    return math.sqrt(235.0 / fy)


# ---------------------------------------------------------------------------------------------
# Result types
# ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class ElementClassification:
    """One plate group (or one angle criterion) against the limits of Tables 7.2 to 7.4."""

    name: str
    kind: Literal["internal", "outstand", "angle"]
    c: float
    t: float
    c_over_t: float
    stress: str
    limit_class1: float | None
    limit_class2: float | None
    limit_class3: float | None
    element_class: int
    table: str


@dataclass(frozen=True)
class NormalClassification:
    """Classification of a section for one action (7.5)."""

    designation: str
    grade: str
    action: Action
    welded: bool
    fy: float
    epsilon: float
    elements: tuple[ElementClassification, ...]
    section_class: int
    trace: tuple[CalcStep, ...]
    notes: tuple[str, ...]
    label: str = LABEL


@dataclass(frozen=True)
class PlateEffective:
    """Effective width result of one plate (8.2.2(5))."""

    name: str
    kind: Literal["internal", "outstand"]
    c: float
    t: float
    psi: float | None  # None: the plate has no compressed part
    k_sigma: float | None
    lambda_p: float | None
    rho: float
    rho_other_fabrication: float
    removed_width: float


@dataclass(frozen=True)
class EffectiveSection:
    """Effective properties for one action (8.2.2). Resistances use them only for Class 4."""

    designation: str
    grade: str
    action: Action
    welded: bool
    fy: float
    epsilon: float
    area_gross: float
    area_eff: float
    w_el: float | None  # gross elastic modulus of the axis (bending only)
    w_eff: float | None  # bending only
    e_n_major: float | None  # compression only: shift of the centroid along the section depth
    e_n_minor: float | None  # compression only: shift along the width
    iterations: int
    converged: bool
    plates: tuple[PlateEffective, ...]
    trace: tuple[CalcStep, ...]
    notes: tuple[str, ...]
    label: str = LABEL


@dataclass(frozen=True)
class Resistance:
    """A design resistance N_Rd (N) or M_Rd (N mm) with the class and property behind it."""

    symbol: str
    value: float
    unit: str
    section_class: int | None  # None for tension
    basis: str
    section_property: float
    fy: float
    gamma_m0: float
    trace: tuple[CalcStep, ...]
    notes: tuple[str, ...]
    label: str = LABEL


@dataclass(frozen=True)
class CrossSectionCheck:
    """Cross-section check with the EN 1993-1-1:2022, 8.2.9 interaction (see module docstring)."""

    designation: str
    grade: str
    welded: bool
    governing_class: int
    classes: tuple[tuple[str, int], ...]
    n_ed: float
    m_ed_major: float
    m_ed_minor: float
    n_rd: float | None
    m_rd_major: float
    m_rd_minor: float
    delta_m_major: float
    delta_m_minor: float
    utilisation_n: float
    utilisation_m_major: float
    utilisation_m_minor: float
    utilisation: float
    passes: bool
    trace: tuple[CalcStep, ...]
    notes: tuple[str, ...]
    label: str = LABEL
    criterion: str = ""  # "8.43", "8.56", "8.57", "8.58", or "8.2.3" / "8.2.4" for one action
    m_n_rd_major: float | None = None  # M_N,y,Rd (Class 1 and 2, N and M present)
    m_n_rd_minor: float | None = None
    sigma_x_ed: float | None = None  # N/mm2, Class 3 and 4 with N and M present


# ---------------------------------------------------------------------------------------------
# Geometry: plates and gross properties
# ---------------------------------------------------------------------------------------------

_Point = tuple[float, float]


@dataclass(frozen=True)
class _Plate:
    """A flat plate. ``a`` is the root (outstand) or one end (internal); ``b`` the other end.

    ``c`` is the flat width of Tables 7.2 to 7.4; ``b_bar`` the width of Formula (8.5), which is
    also the distance a to b (so it equals c except for angles).
    """

    name: str
    group: str
    kind: Literal["internal", "outstand"]
    t: float
    c: float
    b_bar: float
    a: _Point
    b: _Point


@dataclass(frozen=True)
class _Axis:
    z_from: Literal["x", "y"]  # which coordinate is the distance across the bending axis
    z_c: float
    z_lo: float
    z_hi: float
    inertia: float
    w_el: float


@dataclass(frozen=True)
class _Geometry:
    shape: str
    plates: tuple[_Plate, ...]
    area: float
    major: _Axis
    minor: _Axis
    flat_notes: tuple[str, ...]


def _positive(value: float | None, name: str, section: CatalogueSection) -> float:
    if value is None or not math.isfinite(value) or value <= 0:
        raise InvalidSectionError(f"{section.designation}: {name} must be positive, got {value!r}.")
    return float(value)


def _hollow_geometry(section: CatalogueSection) -> _Geometry:
    """Square or rectangular hollow section: four internal plates, c = h - 3t and b - 3t.

    8.2.2(5) (printed in the plan as "c = h - 3t or b - 3t"): the flat width is the outside
    dimension less three wall thicknesses, whatever the corner radius (IS 4923: outside 2t, inside
    t, not used). The flat is centred on each wall, so its two ends carry the stresses used for
    psi. "web" plates are the two walls of depth h, "flange" plates the two walls of width b.
    """
    h = _positive(section.h, "h", section)
    b = _positive(section.b, "b", section)
    t = _positive(section.t, "t", section)
    web_c, flange_c = h - 3 * t, b - 3 * t
    if web_c <= 0 or flange_c <= 0:
        raise InvalidSectionError(f"{section.designation}: a flat width is not positive.")
    walls = (
        _Plate("left web", "web", "internal", t, web_c, web_c, (t / 2, h / 2 - web_c / 2),
               (t / 2, h / 2 + web_c / 2)),
        _Plate("right web", "web", "internal", t, web_c, web_c, (b - t / 2, h / 2 - web_c / 2),
               (b - t / 2, h / 2 + web_c / 2)),
        _Plate("bottom flange", "flange", "internal", t, flange_c, flange_c,
               (b / 2 - flange_c / 2, t / 2), (b / 2 + flange_c / 2, t / 2)),
        _Plate("top flange", "flange", "internal", t, flange_c, flange_c,
               (b / 2 - flange_c / 2, h - t / 2), (b / 2 + flange_c / 2, h - t / 2)),
    )  # fmt: skip
    major = _Axis("y", h / 2, 0.0, h, section.second_moment_major, section.w_el_major)
    minor = _Axis("x", b / 2, 0.0, b, section.second_moment_minor, section.w_el_minor)
    note = (
        f"{section.shape} flat widths (8.2.2(5)): web c = h - 3t = {web_c:.4g} mm, flange "
        f"c = b - 3t = {flange_c:.4g} mm; the corner radius is not used (IS 4923 outside 2t)."
    )
    return _Geometry(section.shape, walls, section.area_mm2, major, minor, (note,))


def _geometry(section: CatalogueSection, welded: bool) -> _Geometry:
    r = 0.0 if welded else section.r1
    deduction = "no root radius deducted (welded)" if welded else f"root radius r1 = {r:g} deducted"
    if section.shape == "equal_angle":
        leg = _positive(section.leg, "leg", section)
        t = _positive(section.t, "t", section)
        c = leg - t - r
        if c <= 0:
            raise InvalidSectionError(
                f"{section.designation}: leg flat width {c:g} is not positive."
            )
        plates = (
            _Plate("leg 1", "leg", "outstand", t, c, leg, (0.0, t / 2), (leg, t / 2)),
            _Plate("leg 2", "leg", "outstand", t, c, leg, (t / 2, 0.0), (t / 2, leg)),
        )
        z_c = leg - section.second_moment_major / section.w_el_major
        axis = _Axis("y", z_c, 0.0, leg, section.second_moment_major, section.w_el_major)
        return _Geometry(
            "equal_angle",
            plates,
            section.area_mm2,
            axis,
            axis,
            (f"Angle legs: outstand c = A - t - r1 ({deduction}); b-bar = h = A for (8.5).",),
        )
    if section.is_hollow:
        return _hollow_geometry(section)
    h = _positive(section.h, "h", section)
    b = _positive(section.b, "b", section)
    tf = _positive(section.tf, "tf", section)
    tw = _positive(section.tw, "tw", section)
    web_c = h - 2 * tf - 2 * r
    if section.shape == "I":
        flange_c = (b - tw) / 2 - r
        xw = b / 2
        root_l, root_r = b / 2 - tw / 2 - r, b / 2 + tw / 2 + r
        flange_plates = tuple(
            _Plate(
                f"{side} {pos} flange outstand",
                "flange outstand",
                "outstand",
                tf,
                flange_c,
                flange_c,
                (root, y),
                (tip, y),
            )
            for pos, y in (("bottom", tf / 2), ("top", h - tf / 2))
            for side, root, tip in (("left", root_l, 0.0), ("right", root_r, b))
        )
        major = _Axis("y", h / 2, 0.0, h, section.second_moment_major, section.w_el_major)
        minor = _Axis("x", b / 2, 0.0, b, section.second_moment_minor, section.w_el_minor)
    else:
        flange_c = b - tw - r
        xw = tw / 2
        flange_plates = tuple(
            _Plate(
                f"{pos} flange outstand",
                "flange outstand",
                "outstand",
                tf,
                flange_c,
                flange_c,
                (tw + r, y),
                (b, y),
            )
            for pos, y in (("bottom", tf / 2), ("top", h - tf / 2))
        )
        x_c = b - section.second_moment_minor / section.w_el_minor
        major = _Axis("y", h / 2, 0.0, h, section.second_moment_major, section.w_el_major)
        minor = _Axis("x", x_c, 0.0, b, section.second_moment_minor, section.w_el_minor)
    if web_c <= 0 or flange_c <= 0:
        raise InvalidSectionError(f"{section.designation}: a flat width is not positive.")
    web = _Plate("web", "web", "internal", tw, web_c, web_c, (xw, tf + r), (xw, h - tf - r))
    note = (
        f"{section.shape} flat widths: web c = h - 2 tf - 2 r ({deduction}) = {web_c:.4g} mm, "
        f"flange outstand c = {flange_c:.4g} mm; tf is the printed mean thickness."
    )
    return _Geometry(section.shape, (*flange_plates, web), section.area_mm2, major, minor, (note,))


# ---------------------------------------------------------------------------------------------
# Classification (7.5)
# ---------------------------------------------------------------------------------------------


def _step(
    symbol: str,
    description: str,
    clause: str,
    formula: str,
    substituted: str,
    value: float,
    unit: str,
    source: Source | None = None,
) -> CalcStep:
    return CalcStep(
        symbol,
        description,
        clause,
        formula,
        substituted,
        value,
        unit,
        source=source or code(clause),
    )


def _resolve_fy(grade: Grade, fy: float | None) -> tuple[float, list[CalcStep], list[str]]:
    value = grade.fy if fy is None else fy
    if not math.isfinite(value) or value <= 0:
        raise InvalidMaterialError(f"f_y must be a positive number, got {value!r}.")
    steps = [
        _step(
            "f_y",
            f"Yield strength of {grade.designation}",
            "Table 5.1",
            "Table 5.1" if fy is None else "typed by the caller",
            f"{value:g}",
            value,
            units.STRESS,
            code("Table 5.1") if fy is None else Source(SourceKind.INPUT, "fy argument"),
        )
    ]
    notes: list[str] = []
    if fy is None and grade.strength_class is not None and grade.strength_class.value == "SC210":
        notes.append(
            f"f_y = {value:g} N/mm2 is the Table 5.1 sheet and plate value; footnote a gives "
            "180 N/mm2 "
            "for hot rolled open sections, pass fy=180 to use it."
        )
    return value, steps, notes


def _class_from(ratio: float, limits: tuple[float | None, float | None, float | None]) -> int:
    for number, limit in enumerate(limits, 1):
        if limit is not None and ratio <= limit + 1e-12:
            return number
    return 4


def _internal_limits(
    action: Action, shape: str, welded: bool, eps: float, group: str = "web"
) -> tuple[tuple[float, float, float], str, str]:
    hollow_bending = shape in ("SHS", "RHS") and (
        (action == "bending_major" and group == "web")
        or (action == "bending_minor" and group == "flange")
    )
    if hollow_bending or (action == "bending_major" and shape in ("I", "channel")):
        class3 = 87.0 if welded else 99.0
        axis = "minor" if action == "bending_minor" else "major"
        return (
            (72 * eps, 76 * eps, class3 * eps),
            f"bending about the {axis} axis (psi = -1)",
            "bending",
        )
    class3 = 35.4 if welded else 37.0
    return (33 * eps, 35 * eps, class3 * eps), "uniform compression", "compression"


def _outstand_limits(
    action: Action, shape: str, welded: bool, eps: float, geom: _Geometry
) -> tuple[tuple[float, float, float], str, str]:
    if action == "bending_minor" and shape == "I":
        plate = next(p for p in geom.plates if p.group == "flange outstand")
        axis = geom.minor
        z_root = plate.a[0] - axis.z_c
        z_tip = plate.b[0] - axis.z_c
        tip_is_far = abs(z_tip) >= abs(z_root)
        psi = (z_root / z_tip) if tip_is_far else (z_tip / z_root)
        psi = max(-3.0 if tip_is_far else -1.0, min(1.0, psi))
        k = k_sigma_outstand(psi, tip_compressed=tip_is_far)
        class3 = (17.0 if welded else 21.0) * eps * math.sqrt(k)
        return (
            (9 * eps, 10 * eps, class3),
            f"bending about the minor axis (alpha_c = 1; elastic psi = {psi:.3f}, "
            f"k_sigma = {k:.3f})",
            "bending",
        )
    class3 = 11.5 if welded else 14.0
    return (9 * eps, 10 * eps, class3 * eps), "uniform compression", "compression"


def classify(
    section: CatalogueSection,
    grade: Grade,
    *,
    action: Action = "compression",
    welded: bool = False,
    fy: float | None = None,
) -> NormalClassification:
    """Class of each plate and of the section for one action, 7.5 and Tables 7.2 to 7.4."""
    f_y, steps, notes = _resolve_fy(grade, fy)
    eps = epsilon(f_y)
    geom = _geometry(section, welded)
    trace = [
        *steps,
        _step(
            "epsilon",
            "Material parameter",
            "5.1.5(3)",
            "sqrt(235 / f_y)",
            f"sqrt(235 / {f_y:g})",
            eps,
            units.DIMENSIONLESS,
            code("5.1.5(3), Formula (5.2)"),
        ),
    ]
    notes.extend(geom.flat_notes)
    if section.is_hollow:
        notes.append(
            "Hollow section: every wall is an internal plate (Table 7.2); stress per wall from the "
            "gross section: uniform compression, or bending (psi = -1) for the walls whose stress "
            "varies across the flat (webs in major, flanges in minor axis bending); the "
            "'other sections' rows are used unless welded=True."
        )
    elements: list[ElementClassification] = []
    seen: set[str] = set()
    for plate in geom.plates:
        if plate.group in seen:
            continue
        seen.add(plate.group)
        ratio = plate.c / plate.t
        if plate.kind == "internal":
            if action == "bending_minor" and section.shape == "I":
                elements.append(
                    ElementClassification(
                        "web",
                        "internal",
                        plate.c,
                        plate.t,
                        ratio,
                        "on the neutral axis in minor-axis bending (not stressed)",
                        None,
                        None,
                        None,
                        1,
                        "Table 7.2",
                    )
                )
                notes.append(
                    "I-section web in minor-axis bending lies on the neutral axis: Class 1."
                )
                continue
            limits, stress, _ = _internal_limits(action, section.shape, welded, eps, plate.group)
            table = "Table 7.2"
            if action == "bending_minor" and not section.is_hollow:
                notes.append(
                    "Channel minor-axis bending: web classified with the (conservative) "
                    "uniform-compression limits."
                )
        else:
            limits, stress, _ = _outstand_limits(action, section.shape, welded, eps, geom)
            table = "Table 7.3"
            if action == "bending_minor" and section.shape != "I":
                notes.append(
                    f"{section.shape} minor-axis bending: outstands classified with the "
                    "(conservative) uniform-compression limits."
                )
        cls = _class_from(ratio, limits)
        elements.append(
            ElementClassification(
                plate.group,
                plate.kind,
                plate.c,
                plate.t,
                ratio,
                stress,
                limits[0],
                limits[1],
                limits[2],
                cls,
                table,
            )
        )
    if section.shape == "equal_angle":
        leg = _positive(section.leg, "leg", section)
        t = _positive(section.t, "t", section)
        for name, ratio, lim in (
            ("angle h/t", leg / t, 15 * eps),
            ("angle (b + h)/(2 t)", (leg + leg) / (2 * t), 11.5 * eps),
        ):
            elements.append(
                ElementClassification(
                    name,
                    "angle",
                    leg,
                    t,
                    ratio,
                    "compression (angle, any action)",
                    None,
                    None,
                    lim,
                    3 if ratio <= lim + 1e-12 else 4,
                    "Table 7.4",
                )
            )
        notes.append(
            "Angles: Table 7.4 has only a Class 3 limit, so an angle is Class 3 at best; the legs "
            "are "
            "also checked as outstands of Table 7.3 (c = A - t - r1) and every action uses the "
            "uniform-compression limits (conservative)."
        )
    section_class = max(e.element_class for e in elements)
    for e in elements:
        lims = ", ".join(
            f"{v:.4g}" if v is not None else "-"
            for v in (e.limit_class1, e.limit_class2, e.limit_class3)
        )
        trace.append(
            _step(
                f"class({e.name})",
                f"{e.table}, {e.stress}: c/t = {e.c_over_t:.4g}, limits Class 1/2/3 = {lims}",
                f"7.5(1), {e.table}",
                "smallest class whose limit is not exceeded",
                f"c/t = {e.c_over_t:.4g}",
                float(e.element_class),
                units.DIMENSIONLESS,
                code(f"7.5(1), {e.table}"),
            )
        )
    other = _classify_class_only(section, grade, action, not welded, f_y)
    notes.append(
        f"With welded={not welded} the {action} class would be {other} (welded={welded} used)."
    )
    trace.append(
        _step(
            "class",
            f"Section class for {action}",
            "7.5(1)",
            "largest element class",
            ", ".join(str(e.element_class) for e in elements),
            float(section_class),
            units.DIMENSIONLESS,
        )
    )
    return NormalClassification(
        section.designation,
        grade.designation,
        action,
        welded,
        f_y,
        eps,
        tuple(elements),
        section_class,
        tuple(trace),
        tuple(notes),
    )


def _classify_class_only(
    section: CatalogueSection, grade: Grade, action: Action, welded: bool, f_y: float
) -> int:
    eps = epsilon(f_y)
    geom = _geometry(section, welded)
    classes: list[int] = []
    seen: set[str] = set()
    for plate in geom.plates:
        if plate.group in seen:
            continue
        seen.add(plate.group)
        if plate.kind == "internal":
            if action == "bending_minor" and section.shape == "I":
                classes.append(1)
                continue
            limits, _, _ = _internal_limits(action, section.shape, welded, eps, plate.group)
        else:
            limits, _, _ = _outstand_limits(action, section.shape, welded, eps, geom)
        classes.append(_class_from(plate.c / plate.t, limits))
    if section.shape == "equal_angle":
        leg = _positive(section.leg, "leg", section)
        t = _positive(section.t, "t", section)
        ok = leg / t <= 15 * eps + 1e-12 and leg / t <= 11.5 * eps + 1e-12
        classes.append(3 if ok else 4)
    return max(classes)


# ---------------------------------------------------------------------------------------------
# Effective cross-section (8.2.2)
# ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class _Strip:
    area: float
    x: float
    y: float
    width: float
    t: float
    vertical: bool


@dataclass(frozen=True)
class _Outcome:
    psi: float | None
    k_sigma: float | None
    lambda_p: float | None
    rho: float
    rho_other: float
    strip: _Strip | None
    clamped: bool


def _direction(p: _Point, q: _Point) -> _Point:
    dx, dy = q[0] - p[0], q[1] - p[1]
    length = math.hypot(dx, dy)
    return dx / length, dy / length


def _outcome(plate: _Plate, sigma_a: float, sigma_b: float, eps: float, welded: bool) -> _Outcome:
    s_max = max(sigma_a, sigma_b)
    if s_max <= _TOL:
        return _Outcome(None, None, None, 1.0, 1.0, None, False)
    length = plate.b_bar
    clamped = False
    if plate.kind == "internal":
        psi = min(sigma_a, sigma_b) / s_max
        psi_k = max(-3.0, psi)
        clamped = psi_k != psi
        k = k_sigma_internal(psi_k)
        lam = (plate.b_bar / plate.t) / (27.7 * eps * math.sqrt(k))
        rho = rho_internal(lam, psi_k, welded=welded)
        rho_other = rho_internal(lam, psi_k, welded=not welded)
        if rho >= 1.0 - 1e-12:
            return _Outcome(psi, k, lam, 1.0, rho_other, None, clamped)
        b_c = length if psi >= 0 else length / (1.0 - psi)
        b_eff = rho * b_c
        be1 = (2.0 / (5.0 - psi_k) if psi_k >= 0 else 0.4) * b_eff
        start, end = (plate.a, plate.b) if sigma_a >= sigma_b else (plate.b, plate.a)
        distance = be1 + (b_c - b_eff) / 2
    else:
        tip_compressed = sigma_b >= sigma_a
        if tip_compressed:
            psi = sigma_a / sigma_b
            psi_k = max(-3.0, psi)
        else:
            psi = sigma_b / sigma_a
            psi_k = max(-1.0, psi)
        clamped = psi_k != psi
        k = k_sigma_outstand(psi_k, tip_compressed=tip_compressed)
        lam = (plate.b_bar / plate.t) / (27.7 * eps * math.sqrt(k))
        rho = rho_outstand(lam, welded=welded)
        rho_other = rho_outstand(lam, welded=not welded)
        if rho >= 1.0 - 1e-12:
            return _Outcome(psi, k, lam, 1.0, rho_other, None, clamped)
        b_c = length if psi >= 0 else length / (1.0 - psi)
        b_eff = rho * b_c
        zone_start = length - b_c if tip_compressed else 0.0
        start, end = plate.a, plate.b
        distance = zone_start + b_eff + (b_c - b_eff) / 2
    ux, uy = _direction(start, end)
    removed = b_c - b_eff
    strip = _Strip(
        removed * plate.t,
        start[0] + ux * distance,
        start[1] + uy * distance,
        removed,
        plate.t,
        abs(uy) > 0.5,
    )
    return _Outcome(psi, k, lam, rho, rho_other, strip, clamped)


def _effective_props(
    geom: _Geometry, axis: _Axis, strips: list[_Strip]
) -> tuple[float, float, float]:
    """A_eff, neutral axis position z_eff and I_eff (about it) from the printed gross A and I."""
    removed = sum(s.area for s in strips)
    z_strips = [(s.y if axis.z_from == "y" else s.x) for s in strips]
    area_eff = geom.area - removed
    z_eff = geom.area * axis.z_c - sum(s.area * z for s, z in zip(strips, z_strips, strict=True))
    z_eff /= area_eff
    inertia = axis.inertia + geom.area * (axis.z_c - z_eff) ** 2
    for s, z in zip(strips, z_strips, strict=True):
        along_z = s.vertical == (axis.z_from == "y")
        own = s.t * s.width**3 / 12 if along_z else s.width * s.t**3 / 12
        inertia -= own + s.area * (z - z_eff) ** 2
    return area_eff, z_eff, inertia


@dataclass(frozen=True)
class _Solved:
    area_eff: float
    z_eff: float
    i_eff: float
    w_eff: float | None
    iterations: int
    converged: bool
    outcomes: tuple[_Outcome, ...]
    strips: tuple[_Strip, ...]


def _solve_compression(geom: _Geometry, eps: float, welded: bool) -> _Solved:
    outcomes = tuple(_outcome(p, 1.0, 1.0, eps, welded) for p in geom.plates)
    strips = [o.strip for o in outcomes if o.strip is not None]
    area_eff, z_eff, i_eff = _effective_props(geom, geom.major, strips)
    return _Solved(area_eff, z_eff, i_eff, None, 1, True, outcomes, tuple(strips))


def _solve_bending(geom: _Geometry, axis: _Axis, eps: float, welded: bool) -> _Solved:
    best: _Solved | None = None
    depth = axis.z_hi - axis.z_lo
    for sense in (1.0, -1.0):
        z_na = axis.z_c
        converged = False
        solved: _Solved | None = None
        for count in range(1, _MAX_PASSES + 1):
            outcomes = []
            for p in geom.plates:
                za = p.a[1] if axis.z_from == "y" else p.a[0]
                zb = p.b[1] if axis.z_from == "y" else p.b[0]
                outcomes.append(_outcome(p, sense * (za - z_na), sense * (zb - z_na), eps, welded))
            strips = [o.strip for o in outcomes if o.strip is not None]
            area_eff, z_eff, i_eff = _effective_props(geom, axis, strips)
            far = max(axis.z_hi - z_eff, z_eff - axis.z_lo)
            # The printed Z is rounded; an effective modulus never exceeds the gross one.
            w_pass = min(i_eff / far, axis.w_el)
            solved = _Solved(
                area_eff, z_eff, i_eff, w_pass, count, False, tuple(outcomes), tuple(strips)
            )
            if abs(z_eff - z_na) <= _CONVERGENCE * depth:
                converged = True
                break
            z_na = z_eff if count <= _DAMP_AFTER else 0.5 * (z_na + z_eff)
        assert solved is not None
        solved = _Solved(
            solved.area_eff,
            solved.z_eff,
            solved.i_eff,
            solved.w_eff,
            solved.iterations,
            converged,
            solved.outcomes,
            solved.strips,
        )
        if best is None or (solved.w_eff or 0.0) < (best.w_eff or 0.0):
            best = solved
    assert best is not None
    return best


def _plate_results(geom: _Geometry, solved: _Solved) -> tuple[PlateEffective, ...]:
    return tuple(
        PlateEffective(
            p.name,
            p.kind,
            p.c,
            p.t,
            o.psi,
            o.k_sigma,
            o.lambda_p,
            o.rho,
            o.rho_other,
            o.strip.width if o.strip else 0.0,
        )
        for p, o in zip(geom.plates, solved.outcomes, strict=True)
    )


def effective_section(
    section: CatalogueSection,
    grade: Grade,
    *,
    action: Action = "compression",
    welded: bool = False,
    fy: float | None = None,
) -> EffectiveSection:
    """Effective properties of the section for one action, 8.2.2(5), whatever its class.

    Compression: psi = 1 on every plate, A_eff and the neutral-axis shifts e_N. Bending: the
    stress ratio is iterated on the effective section, W_eff of the weaker bending sense.
    """
    f_y, steps, notes = _resolve_fy(grade, fy)
    eps = epsilon(f_y)
    geom = _geometry(section, welded)
    trace: list[CalcStep] = [
        *steps,
        _step(
            "epsilon",
            "Material parameter",
            "5.1.5(3)",
            "sqrt(235 / f_y)",
            f"sqrt(235 / {f_y:g})",
            eps,
            units.DIMENSIONLESS,
            code("5.1.5(3), Formula (5.2)"),
        ),
    ]
    notes.extend(geom.flat_notes)
    notes.append(
        f"E = {ELASTIC_MODULUS:g} N/mm2 and nu = {POISSON:g} (5.1.5(1)); lambda_p from (8.5) "
        "(27,7 already contains them)."
    )
    other = not welded
    axis_label: str | None
    w_el: float | None
    w_eff: float | None
    e_major: float | None
    e_minor: float | None
    if action == "compression":
        solved = _solve_compression(geom, eps, welded)
        alt = _solve_compression(geom, eps, other)
        axis_major = geom.major
        axis_minor = geom.minor
        z_minor = _effective_props(geom, axis_minor, list(solved.strips))[1]
        e_major = solved.z_eff - axis_major.z_c
        e_minor = z_minor - axis_minor.z_c
        w_el = w_eff = None
        alt_text = f"A_eff = {alt.area_eff:.6g} mm2"
        axis_label = None
        if section.shape == "equal_angle":
            e_minor = e_major
    else:
        axis_label = "major" if action == "bending_major" else "minor"
        axis = (
            geom.major if (axis_label == "major" or section.shape == "equal_angle") else geom.minor
        )
        solved = _solve_bending(geom, axis, eps, welded)
        alt = _solve_bending(geom, axis, eps, other)
        w_el, w_eff = axis.w_el, solved.w_eff
        e_major = e_minor = None
        alt_text = f"W_eff = {alt.w_eff:.6g} mm3"
        if section.shape == "equal_angle" and axis_label == "minor":
            notes.append(
                "Equal angle: both axes are the axis parallel to a leg; the major result is used."
            )
        notes.append(
            f"Bending: {solved.iterations} pass(es) on the weaker sense, neutral axis "
            f"{'converged' if solved.converged else 'DID NOT converge'} "
            f"(tolerance {_CONVERGENCE:g} of depth); "
            f"alternative fabrication needed {alt.iterations} pass(es)."
        )
        if not solved.converged:
            notes.append("The iteration did not converge in 100 passes; the last pass is reported.")
    plates = _plate_results(geom, solved)
    for p, po in zip(plates, _plate_results(geom, alt), strict=True):
        if p.psi is None:
            continue
        if p.rho < 1.0 or po.rho < 1.0:
            notes.append(
                f"{p.name}: rho = {p.rho:.4f} (welded={welded}), "
                f"{po.rho:.4f} (welded={other}); psi = {p.psi:.3f}, lambda_p = {p.lambda_p:.4f}."
            )
    notes.append(f"With welded={other}: {alt_text} (welded={welded} used).")
    if section.shape == "equal_angle":
        notes.append(
            "Angle effective legs: b-bar = h = A for each leg, the strip is removed from that "
            "length "
            "(corner overlap ignored); bending is about the axis parallel to a leg."
        )
    if any(o.clamped for o in solved.outcomes):
        notes.append(
            "psi outside the tabulated range of k_sigma was clamped to the range limit (k_sigma is "
            "then equal to or below the true value)."
        )
    sci_flagged = False
    for p in plates:
        if p.psi is None or p.k_sigma is None or p.lambda_p is None:
            continue
        sym = f"rho({p.name})"
        if not sci_flagged:
            sci_flagged = True
        trace.append(
            _step(
                f"k_sigma({p.name})",
                f"Buckling factor, psi = {p.psi:.4f}",
                "8.2.2(5)",
                "SCI Table 5.3 (internal) / 5.4 (outstand)",
                f"psi = {p.psi:.4f}",
                p.k_sigma,
                units.DIMENSIONLESS,
                _SCI,
            )
        )
        trace.append(
            _step(
                f"lambda_p({p.name})",
                "Relative plate slenderness",
                "8.2.2(5), Formula (8.5)",
                "(b-bar / t) / (27,7 eps sqrt(k_sigma))",
                f"({p.c:.4g} / {p.t:.4g}) / (27,7 x {eps:.4f} x sqrt({p.k_sigma:.4f}))"
                if section.shape != "equal_angle"
                else f"b-bar / t = {section.leg:g} / {p.t:.4g}, k_sigma = {p.k_sigma:.4f}",
                p.lambda_p,
                units.DIMENSIONLESS,
                code("8.2.2(5), Formula (8.5)"),
            )
        )
        formula = {
            (True, "internal"): "(8.1)",
            (True, "outstand"): "(8.2)",
            (False, "internal"): "(8.3)",
            (False, "outstand"): "(8.4)",
        }[(welded, p.kind)]
        trace.append(
            _step(
                sym,
                f"Reduction factor, Formula {formula}",
                f"8.2.2(5), Formula {formula}",
                f"rho from Formula {formula}",
                f"lambda_p = {p.lambda_p:.4f}",
                p.rho,
                units.DIMENSIONLESS,
                code(f"8.2.2(5), Formula {formula}"),
            )
        )
    trace.append(
        _step(
            "A",
            "Gross area (SP 6(1) printed)",
            "input",
            "printed value",
            f"{geom.area:.6g}",
            geom.area,
            "mm2",
            Source(SourceKind.INPUT, "SP 6(1):1964 printed area"),
        )
    )
    trace.append(
        _step(
            "A_eff",
            "Effective area: gross minus ineffective strips",
            "8.2.2(2)",
            "A - sum(ineffective widths x t)",
            f"{geom.area:.6g} - {geom.area - solved.area_eff:.6g}",
            solved.area_eff,
            "mm2",
        )
    )
    if w_eff is not None:
        trace.append(
            _step(
                "W_eff",
                f"Effective elastic modulus, {axis_label} axis (weaker sense)",
                "8.2.2(2)",
                "I_eff / max distance to an extreme fibre",
                f"{solved.i_eff:.6g} / {solved.i_eff / w_eff:.6g}",
                w_eff,
                "mm3",
            )
        )
    return EffectiveSection(
        section.designation,
        grade.designation,
        action,
        welded,
        f_y,
        eps,
        geom.area,
        solved.area_eff,
        w_el,
        w_eff,
        e_major,
        e_minor,
        solved.iterations,
        solved.converged,
        plates,
        tuple(trace),
        tuple(notes),
    )


# ---------------------------------------------------------------------------------------------
# Resistances (8.2.3, 8.2.4) and the check
# ---------------------------------------------------------------------------------------------


def _require_gamma(gamma_m0: float) -> None:
    if not math.isfinite(gamma_m0) or gamma_m0 <= 0:
        raise InvalidMaterialError(f"gamma_M0 must be a positive number, got {gamma_m0!r}.")


def _gamma_step(gamma_m0: float) -> CalcStep:
    return _step(
        "gamma_M0",
        "Partial factor, typed by the caller",
        "8.1(1)",
        "typed by the caller",
        f"{gamma_m0:g}",
        gamma_m0,
        units.DIMENSIONLESS,
        Source(SourceKind.INPUT, "gamma_m0 argument (8.1(1) NOTE recommends 1,10)"),
    )


def axial_tension_resistance(
    section: CatalogueSection, grade: Grade, gamma_m0: float, *, fy: float | None = None
) -> Resistance:
    """N_t,Rd = A f_y / gamma_M0, gross section only (no holes, no net-section fracture check)."""
    _require_gamma(gamma_m0)
    f_y, steps, notes = _resolve_fy(grade, fy)
    value = section.area_mm2 * f_y / gamma_m0
    source = Source(
        SourceKind.CODE,
        "EN 1993-1-4:2025, 8.2.1(1) (tension per EN 1993-1-1, not available); "
        "form of Formula (8.7)",
    )
    trace = (
        *steps,
        _gamma_step(gamma_m0),
        _step(
            "N_t,Rd",
            "Plastic resistance of the gross section",
            "8.2.1(1)",
            "A f_y / gamma_M0",
            f"{section.area_mm2:.6g} x {f_y:g} / {gamma_m0:g}",
            value,
            units.FORCE,
            source,
        ),
    )
    notes.append("No holes: the net-section fracture resistance (gamma_M2, f_u) is not checked.")
    return Resistance(
        "N_t,Rd",
        value,
        units.FORCE,
        None,
        "A f_y",
        section.area_mm2,
        f_y,
        gamma_m0,
        trace,
        tuple(notes),
    )


def _compression(
    section: CatalogueSection,
    grade: Grade,
    gamma_m0: float,
    welded: bool,
    fy: float | None,
    cls: int | None,
) -> Resistance:
    _require_gamma(gamma_m0)
    c = classify(section, grade, action="compression", welded=welded, fy=fy)
    used = c.section_class if cls is None else cls
    notes = list(c.notes)
    if used == 4:
        eff = effective_section(section, grade, action="compression", welded=welded, fy=fy)
        area, basis, symbol = eff.area_eff, "A_eff f_y", "A_eff"
        notes.extend(eff.notes)
        extra = eff.trace
    else:
        area, basis, symbol = section.area_mm2, "A f_y", "A"
        extra = ()
    value = area * c.fy / gamma_m0
    trace = (
        *c.trace,
        *extra,
        _gamma_step(gamma_m0),
        _step(
            "N_c,Rd",
            f"Compression resistance, Class {used}",
            "8.2.3(1)",
            f"{symbol} f_y / gamma_M0",
            f"{area:.6g} x {c.fy:g} / {gamma_m0:g}",
            value,
            units.FORCE,
            code("8.2.3(1), Formula (8.7)"),
        ),
    )
    return Resistance(
        "N_c,Rd", value, units.FORCE, used, basis, area, c.fy, gamma_m0, trace, tuple(notes)
    )


def axial_compression_resistance(
    section: CatalogueSection,
    grade: Grade,
    gamma_m0: float,
    *,
    welded: bool = False,
    fy: float | None = None,
) -> Resistance:
    """N_c,Rd, 8.2.3, Formula (8.7): A f_y / gamma_M0 (Class 1-3), A_eff f_y / gamma_M0 (4)."""
    return _compression(section, grade, gamma_m0, welded, fy, None)


def _bending(
    section: CatalogueSection,
    grade: Grade,
    gamma_m0: float,
    welded: bool,
    fy: float | None,
    axis: Literal["major", "minor"],
    cls: int | None,
) -> Resistance:
    _require_gamma(gamma_m0)
    action: Action = "bending_major" if axis == "major" else "bending_minor"
    c = classify(section, grade, action=action, welded=welded, fy=fy)
    used = c.section_class if cls is None else cls
    w_pl = section.w_pl_major if axis == "major" else section.w_pl_minor
    w_el = section.w_el_major if axis == "major" else section.w_el_minor
    notes = list(c.notes)
    extra: tuple[CalcStep, ...] = ()
    if used <= 2:
        modulus, basis, symbol = w_pl, "W_pl f_y", "W_pl"
        notes.append(
            "W_pl is the printed plastic modulus S of IS 4923 (corner radii included)."
            if section.is_hollow
            else "W_pl is the plastic modulus of the idealised section (sections.py), not printed."
        )
    elif used == 3:
        modulus, basis, symbol = w_el, "W_el f_y", "W_el"
    else:
        eff = effective_section(section, grade, action=action, welded=welded, fy=fy)
        assert eff.w_eff is not None
        modulus, basis, symbol = eff.w_eff, "W_eff f_y", "W_eff"
        notes.extend(eff.notes)
        extra = eff.trace
    value = modulus * c.fy / gamma_m0
    name = f"M_c,Rd,{axis}"
    trace = (
        *c.trace,
        *extra,
        _gamma_step(gamma_m0),
        _step(
            name,
            f"Bending resistance about the {axis} axis, Class {used}",
            "8.2.4(1)",
            f"{symbol} f_y / gamma_M0",
            f"{modulus:.6g} x {c.fy:g} / {gamma_m0:g}",
            value,
            units.MOMENT,
            code("8.2.4(1), Formula (8.8)"),
        ),
    )
    notes.append(
        "Class 3 uses W_el f_y; 8.2.1(3) excludes the semi-compact rules of EN 1993-1-1 Annex B."
    )
    return Resistance(
        name, value, units.MOMENT, used, basis, modulus, c.fy, gamma_m0, trace, tuple(notes)
    )


def bending_resistance_major(
    section: CatalogueSection,
    grade: Grade,
    gamma_m0: float,
    *,
    welded: bool = False,
    fy: float | None = None,
) -> Resistance:
    """M_c,Rd about the major axis, 8.2.4, Formula (8.8): W_pl (Class 1, 2), W_el (3), W_eff (4)."""
    return _bending(section, grade, gamma_m0, welded, fy, "major", None)


def bending_resistance_minor(
    section: CatalogueSection,
    grade: Grade,
    gamma_m0: float,
    *,
    welded: bool = False,
    fy: float | None = None,
) -> Resistance:
    """M_c,Rd about the minor axis, 8.2.4, Formula (8.8): W_pl (Class 1, 2), W_el (3), W_eff (4)."""
    return _bending(section, grade, gamma_m0, welded, fy, "minor", None)


_NEGLECT_TOL = 1e-9


def _ratio(m_ed: float, m_rd: float | None) -> float:
    if m_rd is None or m_rd <= 0:
        return math.inf if m_ed > 0 else 0.0
    return m_ed / m_rd


def _biaxial_alpha(section: CatalogueSection, n: float) -> tuple[float, float, str]:
    """alpha_y, alpha_z of Formula (8.56), 8.2.9.1(9), for I-sections and rectangular hollows."""
    if section.is_hollow:
        alpha = 6.0 if n > 0.8 else min(1.66 / (1.0 - 1.13 * n**2), 6.0)
        return alpha, alpha, f"rectangular hollow section, n = {n:.4f}, alpha = {alpha:.4f}"
    if section.shape == "I":
        return 2.0, max(5.0 * n, 1.0), f"I-section, alpha_y = 2, alpha_z = max(5 n, 1), n = {n:.4f}"
    raise NotImplementedError(
        f"EN 1993-1-1:2022, 8.2.9.1(9), Formula (8.56) gives alpha only for I- and H-sections "
        f"and hollow sections; {section.shape} sections are not covered."
    )


def _m_n_rd(
    section: CatalogueSection,
    axis: Literal["major", "minor"],
    n_ed: float,
    n_pl: float,
    m_pl: float,
    fy: float,
    gamma_m0: float,
    n: float,
) -> tuple[float, list[CalcStep]]:
    """M_N,Rd for a Class 1 or 2 section, EN 1993-1-1:2022, 8.2.9.1(4) to (6).

    ``n_ed`` is |N_Ed| and ``n_pl`` N_pl,Rd (A f_y / gamma_M0), both in N; ``m_pl`` the plastic
    resistance about the axis. Returns the value (never above M_pl,Rd, never below zero) and the
    trace steps. Rectangular solid (8.44), circular and elliptical sections are not in the
    catalogue; channels and angles have no formula (NotImplementedError), except that a channel
    about the major axis may use the neglect conditions (8.45) and (8.46).
    """
    sym = "y" if axis == "major" else "z"
    steps: list[CalcStep] = []
    a_area = section.area_mm2

    def add(
        symbol: str, desc: str, clause: str, formula: str, sub: str, value: float, unit: str
    ) -> None:
        steps.append(_step(symbol, desc, clause, formula, sub, value, unit, code(clause)))

    shape = section.shape
    flanged = shape in ("I", "channel")
    if flanged:
        assert section.h and section.b and section.tf and section.tw
        h_w = section.h - 2 * section.tf
        n_web = h_w * section.tw * fy / gamma_m0
        add(
            "N_web",
            "Axial resistance of the web, h_w t_w f_y / gamma_M0",
            "8.2.9.1(4)",
            "h_w t_w f_y / gamma_M0",
            f"{h_w:.6g} x {section.tw:g} x {fy:g} / {gamma_m0:g}",
            n_web,
            units.FORCE,
        )
    if flanged and axis == "major":
        c1 = 0.25 * n_pl
        c2 = 0.5 * n_web
        neglect = n_ed <= c1 * (1 + _NEGLECT_TOL) and n_ed <= c2 * (1 + _NEGLECT_TOL)
        add(
            "N_lim,y",
            "Limit of Formulas (8.45) and (8.46), smaller of 0,25 N_pl,Rd and 0,5 h_w t_w f_y / "
            "gamma_M0",
            "8.2.9.1(4), Formulas (8.45), (8.46)",
            "min(0,25 N_pl,Rd, 0,5 h_w t_w f_y / gamma_M0)",
            f"min({c1:.6g}, {c2:.6g}), N_Ed = {n_ed:.6g}",
            min(c1, c2),
            units.FORCE,
        )
        if neglect:
            add(
                "M_N,y,Rd",
                "Axial force neglected: M_N,y,Rd = M_pl,y,Rd",
                "8.2.9.1(4)",
                "M_pl,y,Rd",
                f"{m_pl:.6g}",
                m_pl,
                units.MOMENT,
            )
            return m_pl, steps
        if shape != "I":
            raise NotImplementedError(
                "EN 1993-1-1:2022, 8.2.9.1 gives no M_N,Rd formula for a channel when "
                "Formulas (8.45) and (8.46) are not satisfied (Formula (8.48) is for doubly "
                "symmetric I- and H-sections)."
            )
    if shape == "I":
        assert section.b and section.tf
        a_raw = (a_area - 2 * section.b * section.tf) / a_area
        a = min(a_raw, 0.5)
        add(
            "a",
            "Web area ratio, (A - 2 b t_f) / A but a <= 0,5",
            "8.2.9.1(5)",
            "min((A - 2 b t_f) / A, 0,5)",
            f"min(({a_area:.6g} - 2 x {section.b:g} x {section.tf:g}) / {a_area:.6g}, 0,5)",
            a,
            units.DIMENSIONLESS,
        )
        if axis == "major":
            raw = m_pl * (1 - n) / (1 - 0.5 * a)
            value = min(max(raw, 0.0), m_pl)
            add(
                "M_N,y,Rd",
                "Plastic moment reduced by the axial force, I-section",
                "8.2.9.1(5), Formula (8.48)",
                "M_pl,y,Rd (1 - n) / (1 - 0,5 a) but <= M_pl,y,Rd",
                f"{m_pl:.6g} x (1 - {n:.4f}) / (1 - 0,5 x {a:.4f})",
                value,
                units.MOMENT,
            )
            return value, steps
        if n_ed <= n_web * (1 + _NEGLECT_TOL):
            add(
                "M_N,z,Rd",
                "Formula (8.47) satisfied: axial force neglected, M_N,z,Rd = M_pl,z,Rd",
                "8.2.9.1(4), Formula (8.47)",
                "M_pl,z,Rd",
                f"{m_pl:.6g}",
                m_pl,
                units.MOMENT,
            )
            return m_pl, steps
        if n <= a:
            value = m_pl
            clause = "8.2.9.1(5), Formula (8.49)"
            sub = f"n = {n:.4f} <= a = {a:.4f}: {m_pl:.6g}"
        else:
            value = max(m_pl * (1 - ((n - a) / (1 - a)) ** 2), 0.0)
            clause = "8.2.9.1(5), Formula (8.50)"
            sub = f"{m_pl:.6g} x (1 - (({n:.4f} - {a:.4f}) / (1 - {a:.4f}))^2)"
        add(
            "M_N,z,Rd",
            "Plastic moment reduced by the axial force, I-section",
            clause,
            "M_pl,z,Rd for n <= a; M_pl,z,Rd (1 - ((n - a) / (1 - a))^2) for n > a",
            sub,
            value,
            units.MOMENT,
        )
        return value, steps
    if section.is_hollow:
        assert section.b and section.h and section.t
        # Overall width b and depth h; a_w from the webs (major axis), a_f from the flanges
        # (minor axis). Same expression for hollow sections and welded boxes of uniform t.
        if axis == "major":
            a_raw = (a_area - 2 * section.b * section.t) / a_area
            name, formula_no = "a_w", "8.51"
            sub_a = f"({a_area:.6g} - 2 x {section.b:g} x {section.t:g}) / {a_area:.6g}"
        else:
            a_raw = (a_area - 2 * section.h * section.t) / a_area
            name, formula_no = "a_f", "8.52"
            sub_a = f"({a_area:.6g} - 2 x {section.h:g} x {section.t:g}) / {a_area:.6g}"
        a = min(a_raw, 0.5)
        add(
            name,
            "Area ratio of the walls parallel to the axis, but <= 0,5",
            "8.2.9.1(6)",
            "min((A - 2 b t) / A, 0,5)" if axis == "major" else "min((A - 2 h t) / A, 0,5)",
            f"min({sub_a}, 0,5)",
            a,
            units.DIMENSIONLESS,
        )
        raw = m_pl * (1 - n) / (1 - 0.5 * a)
        value = min(max(raw, 0.0), m_pl)
        add(
            f"M_N,{sym},Rd",
            "Plastic moment reduced by the axial force, rectangular hollow section / box",
            f"8.2.9.1(6), Formula ({formula_no})",
            f"M_pl,{sym},Rd (1 - n) / (1 - 0,5 {name}) but <= M_pl,{sym},Rd",
            f"{m_pl:.6g} x (1 - {n:.4f}) / (1 - 0,5 x {a:.4f})",
            value,
            units.MOMENT,
        )
        return value, steps
    raise NotImplementedError(
        f"EN 1993-1-1:2022, 8.2.9.1 gives M_N,Rd only for rectangular solid, I- and H-, "
        f"rectangular and circular hollow, and welded box sections (Formulas (8.44) to (8.55)); "
        f"a {shape} section about the {axis} axis is not covered."
    )


def check(
    section: CatalogueSection,
    grade: Grade,
    gamma_m0: float,
    n_ed: float = 0.0,
    m_ed_major: float = 0.0,
    m_ed_minor: float = 0.0,
    *,
    welded: bool = False,
    fy: float | None = None,
) -> CrossSectionCheck:
    """Cross-section check. N_Ed in N (positive compression, negative tension), moments in N mm.

    Follows EN 1993-1-1:2022, 8.2.9 (see the module docstring): ``criterion`` names the formula
    used ("8.43", "8.56", "8.57", "8.58"; "8.2.3" or "8.2.4" when only one action is present).
    ``utilisation`` is the left-hand side of that criterion divided by its limit (the larger of
    N_Ed / N_pl,Rd and the bending criterion for Class 1 and 2). Raises NotImplementedError where
    8.2.9.1 gives no M_N,Rd formula (channels, angles).
    """
    _require_gamma(gamma_m0)
    m_major, m_minor = abs(m_ed_major), abs(m_ed_minor)
    classes: list[tuple[str, int]] = []
    if n_ed > 0:
        classes.append(
            (
                "compression",
                classify(section, grade, action="compression", welded=welded, fy=fy).section_class,
            )
        )
    if m_major > 0:
        classes.append(
            (
                "bending_major",
                classify(
                    section, grade, action="bending_major", welded=welded, fy=fy
                ).section_class,
            )
        )
    if m_minor > 0:
        classes.append(
            (
                "bending_minor",
                classify(
                    section, grade, action="bending_minor", welded=welded, fy=fy
                ).section_class,
            )
        )
    if not classes:
        classes.append(
            (
                "compression",
                classify(section, grade, action="compression", welded=welded, fy=fy).section_class,
            )
        )
    governing = max(c for _, c in classes)
    notes = [
        "Combined N and M follows EN 1993-1-1:2022, 8.2.9 (applied to stainless steel by "
        "EN 1993-1-4:2025, 8.2.1(1)): Class 1 and 2 Formula (8.43) with M_N,Rd, Class 3 Formula "
        "(8.57), Class 4 Formula (8.58). Not implemented: shear interaction (8.2.10, V_Ed is not "
        "an input), the Annex B elasto-plastic Class 3 alternative (excluded for stainless "
        "steel by 8.2.1(3)), the simplified Class 4 Formula (8.59).",
        f"All resistances use the worst class of the actions present (Class {governing}).",
    ]
    trace: list[CalcStep] = []
    n_rd: float | None = None
    u_n = 0.0
    dm_major = dm_minor = 0.0
    if n_ed > 0:
        res = _compression(section, grade, gamma_m0, welded, fy, governing)
        n_rd = res.value
        u_n = n_ed / n_rd
        trace.extend(res.trace)
        notes.extend(res.notes)
        if governing == 4:
            eff = effective_section(section, grade, action="compression", welded=welded, fy=fy)
            dm_major = n_ed * abs(eff.e_n_major or 0.0)
            dm_minor = n_ed * abs(eff.e_n_minor or 0.0)
    elif n_ed < 0:
        res_t = axial_tension_resistance(section, grade, gamma_m0, fy=fy)
        n_rd = res_t.value
        u_n = -n_ed / n_rd
        trace.extend(res_t.trace)
    res_major = _bending(section, grade, gamma_m0, welded, fy, "major", governing)
    res_minor = _bending(section, grade, gamma_m0, welded, fy, "minor", governing)
    u_major = (m_major + dm_major) / res_major.value
    u_minor = (m_minor + dm_minor) / res_minor.value
    has_major = m_major > 0 or dm_major > 0
    has_minor = m_minor > 0 or dm_minor > 0
    if has_major:
        trace.extend(res_major.trace)
    if has_minor:
        trace.extend(res_minor.trace)
    combined = n_ed != 0 and (has_major or has_minor)
    f_y = res_major.fy
    mn_major: float | None = None
    mn_minor: float | None = None
    sigma: float | None = None
    if not combined:
        total = u_n + u_major + u_minor
        criterion = "8.2.3" if n_ed != 0 else ("8.2.4" if (has_major or has_minor) else "8.2.3")
        trace.append(
            _step(
                "utilisation",
                "Single action: N / N_Rd or M / M_Rd",
                "8.2.3(1)" if n_ed != 0 else "8.2.4(1)",
                "N_Ed / N_Rd + M_Ed / M_Rd (only one term is non-zero, apart from e_N)",
                f"{u_n:.4f} + {u_major:.4f} + {u_minor:.4f}",
                total,
                units.DIMENSIONLESS,
                code("8.2.3(1), 8.2.4(1)"),
            )
        )
    elif governing >= 3:
        # Formulas (8.57) and (8.58): maximum longitudinal stress, N/A + M/W (+ N e_N / W for
        # Class 4), against f_y / gamma_M0. Class 3 uses A and W_el, Class 4 A_eff and W_eff
        # (compression) or the gross A (tension).
        limit = f_y / gamma_m0
        sigma_n = u_n * limit
        sigma_my = u_major * limit
        sigma_mz = u_minor * limit
        sigma = sigma_n + sigma_my + sigma_mz
        total = sigma / limit
        criterion = "8.57" if governing == 3 else "8.58"
        formula_note = (
            "A and W_el (Class 3)"
            if governing == 3
            else "A_eff, W_eff and the shift moments N_Ed e_N (Class 4)"
        )
        clause = f"8.2.9.{governing - 1}(1), Formula ({criterion})"
        trace.extend(
            (
                _step(
                    "sigma_N",
                    "Stress from the axial force",
                    clause,
                    "|N_Ed| / A (A_eff for Class 4 compression)",
                    f"{u_n:.4f} x {limit:.6g}",
                    sigma_n,
                    units.STRESS,
                    code(clause),
                ),
                _step(
                    "sigma_M,y",
                    "Stress from the major-axis moment (with N_Ed e_N,y for Class 4)",
                    clause,
                    "(|M_y,Ed| + N_Ed e_N,y) / W_y",
                    f"{u_major:.4f} x {limit:.6g}",
                    sigma_my,
                    units.STRESS,
                    code(clause),
                ),
                _step(
                    "sigma_M,z",
                    "Stress from the minor-axis moment (with N_Ed e_N,z for Class 4)",
                    clause,
                    "(|M_z,Ed| + N_Ed e_N,z) / W_z",
                    f"{u_minor:.4f} x {limit:.6g}",
                    sigma_mz,
                    units.STRESS,
                    code(clause),
                ),
                _step(
                    "sigma_x,Ed",
                    f"Maximum longitudinal stress, {formula_note}",
                    clause,
                    "sigma_N + sigma_M,y + sigma_M,z",
                    f"{sigma_n:.6g} + {sigma_my:.6g} + {sigma_mz:.6g}",
                    sigma,
                    units.STRESS,
                    code(clause),
                ),
                _step(
                    "utilisation",
                    f"Criterion ({criterion}): sigma_x,Ed / (f_y / gamma_M0)",
                    clause,
                    "sigma_x,Ed / (f_y / gamma_M0)",
                    f"{sigma:.6g} / {limit:.6g}",
                    total,
                    units.DIMENSIONLESS,
                    code(clause),
                ),
            )
        )
        notes.append(
            f"Class {governing}: Formula ({criterion}) with the stresses added in absolute value "
            "(the signs of the e_N moments are not tracked, so the sum is conservative)."
        )
    else:
        assert n_rd is not None
        n_pl = n_rd
        n_ratio = abs(n_ed) / n_pl
        notes.append(
            "Class 1 and 2: Formula (8.43), M_Ed / M_N,Rd <= 1, with M_N,Rd from 8.2.9.1(4) to "
            "(6); the axial force is also kept within N_pl,Rd (utilisation is the larger of "
            "N_Ed / N_pl,Rd and the bending criterion)."
        )
        trace.append(
            _step(
                "n",
                "Axial force ratio",
                "8.2.9.1(5)",
                "|N_Ed| / N_pl,Rd",
                f"{abs(n_ed):.6g} / {n_pl:.6g}",
                n_ratio,
                units.DIMENSIONLESS,
                code("8.2.9.1(5)"),
            )
        )
        if m_major > 0:
            mn_major, steps = _m_n_rd(
                section, "major", abs(n_ed), n_pl, res_major.value, f_y, gamma_m0, n_ratio
            )
            trace.extend(steps)
        if m_minor > 0:
            mn_minor, steps = _m_n_rd(
                section, "minor", abs(n_ed), n_pl, res_minor.value, f_y, gamma_m0, n_ratio
            )
            trace.extend(steps)
        u_my = _ratio(m_major, mn_major) if mn_major is not None else 0.0
        u_mz = _ratio(m_minor, mn_minor) if mn_minor is not None else 0.0
        u_major, u_minor = u_my, u_mz
        if mn_major is not None and mn_minor is not None:
            criterion = "8.56"
            alpha_y, alpha_z, alpha_note = _biaxial_alpha(section, n_ratio)
            bending = u_my**alpha_y + u_mz**alpha_z
            trace.append(
                _step(
                    "bi-axial",
                    f"Bi-axial criterion, {alpha_note}",
                    "8.2.9.1(9), Formula (8.56)",
                    "(M_y,Ed / M_N,y,Rd)^alpha_y + (M_z,Ed / M_N,z,Rd)^alpha_z",
                    f"({u_my:.4f})^{alpha_y:.4g} + ({u_mz:.4f})^{alpha_z:.4g}",
                    bending,
                    units.DIMENSIONLESS,
                    code("8.2.9.1(9), Formula (8.56)"),
                )
            )
            notes.append(
                "Bi-axial bending: the utilisation is the left-hand side of (8.56), which is not "
                "proportional to the load (the exponents alpha are above 1)."
            )
        else:
            criterion = "8.43"
            bending = max(u_my, u_mz)
            trace.append(
                _step(
                    "M_Ed / M_N,Rd",
                    "Criterion (8.43)",
                    "8.2.9.1(2), Formula (8.43)",
                    "M_Ed / M_N,Rd <= 1,0",
                    f"{bending:.4f}",
                    bending,
                    units.DIMENSIONLESS,
                    code("8.2.9.1(2), Formula (8.43)"),
                )
            )
        total = max(u_n, bending)
        trace.append(
            _step(
                "utilisation",
                "Governing of N_Ed / N_pl,Rd and the bending criterion",
                "8.2.9.1(2), 8.2.3(1)",
                "max(N_Ed / N_pl,Rd, criterion)",
                f"max({u_n:.4f}, {bending:.4f})",
                total,
                units.DIMENSIONLESS,
                code("8.2.9.1(2)"),
            )
        )
    return CrossSectionCheck(
        section.designation,
        grade.designation,
        welded,
        governing,
        tuple(classes),
        n_ed,
        m_major,
        m_minor,
        n_rd,
        res_major.value,
        res_minor.value,
        dm_major,
        dm_minor,
        u_n,
        u_major,
        u_minor,
        total,
        total <= 1.0 + 1e-12,
        tuple(trace),
        tuple(notes),
        criterion=criterion,
        m_n_rd_major=mn_major,
        m_n_rd_minor=mn_minor,
        sigma_x_ed=sigma,
    )
