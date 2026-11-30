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
from stainless_csm.normal_method.classification import (
    ElementClassification,
    NormalClassification,
    classify_geometry,
)
from stainless_csm.normal_method.classification import (
    step as _step,
)
from stainless_csm.normal_method.effective import (
    EffectiveSection,
    PlateEffective,
    effective_geometry,
)
from stainless_csm.normal_method.plates import (
    ELASTIC_MODULUS,
    LABEL,
    POISSON,
    SCI_CITATION,
    Action,
    Axis,
    Geometry,
    Plate,
    epsilon,
    k_sigma_internal,
    k_sigma_outstand,
    rho_internal,
    rho_outstand,
)
from stainless_csm.normal_method.resistance import (
    Resistance,
    bending_resistance_geometry,
)
from stainless_csm.normal_method.resistance import (
    gamma_step as _gamma_step,
)
from stainless_csm.normal_method.resistance import (
    require_gamma as _require_gamma,
)

__all__ = [
    "ELASTIC_MODULUS",
    "LABEL",
    "POISSON",
    "SCI_CITATION",
    "Action",
    "CrossSectionCheck",
    "EffectiveSection",
    "ElementClassification",
    "NormalClassification",
    "PlateEffective",
    "Resistance",
    "axial_compression_resistance",
    "axial_tension_resistance",
    "bending_resistance_major",
    "bending_resistance_minor",
    "check",
    "classify",
    "effective_section",
    "epsilon",
    "k_sigma_internal",
    "k_sigma_outstand",
    "rho_internal",
    "rho_outstand",
]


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
# Geometry of the catalogue sections (printed A and I, flat widths of Tables 7.2 to 7.4)
# ---------------------------------------------------------------------------------------------


def _positive(value: float | None, name: str, section: CatalogueSection) -> float:
    if value is None or not math.isfinite(value) or value <= 0:
        raise InvalidSectionError(f"{section.designation}: {name} must be positive, got {value!r}.")
    return float(value)


def _hollow_geometry(section: CatalogueSection) -> Geometry:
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
        Plate("left web", "web", "internal", t, web_c, web_c, (t / 2, h / 2 - web_c / 2),
               (t / 2, h / 2 + web_c / 2)),
        Plate("right web", "web", "internal", t, web_c, web_c, (b - t / 2, h / 2 - web_c / 2),
               (b - t / 2, h / 2 + web_c / 2)),
        Plate("bottom flange", "flange", "internal", t, flange_c, flange_c,
               (b / 2 - flange_c / 2, t / 2), (b / 2 + flange_c / 2, t / 2)),
        Plate("top flange", "flange", "internal", t, flange_c, flange_c,
               (b / 2 - flange_c / 2, h - t / 2), (b / 2 + flange_c / 2, h - t / 2)),
    )  # fmt: skip
    major = Axis("y", h / 2, 0.0, h, section.second_moment_major, section.w_el_major)
    minor = Axis("x", b / 2, 0.0, b, section.second_moment_minor, section.w_el_minor)
    note = (
        f"{section.shape} flat widths (8.2.2(5)): web c = h - 3t = {web_c:.4g} mm, flange "
        f"c = b - 3t = {flange_c:.4g} mm; the corner radius is not used (IS 4923 outside 2t)."
    )
    return Geometry(
        section.shape,
        walls,
        section.area_mm2,
        major,
        minor,
        (note,),
        designation=section.designation,
        is_hollow=True,
    )


def _geometry(section: CatalogueSection, welded: bool) -> Geometry:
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
            Plate("leg 1", "leg", "outstand", t, c, leg, (0.0, t / 2), (leg, t / 2)),
            Plate("leg 2", "leg", "outstand", t, c, leg, (t / 2, 0.0), (t / 2, leg)),
        )
        z_c = leg - section.second_moment_major / section.w_el_major
        axis = Axis("y", z_c, 0.0, leg, section.second_moment_major, section.w_el_major)
        return Geometry(
            "equal_angle",
            plates,
            section.area_mm2,
            axis,
            axis,
            (f"Angle legs: outstand c = A - t - r1 ({deduction}); b-bar = h = A for (8.5).",),
            designation=section.designation,
            angle_legs=(leg, leg, t),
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
            Plate(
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
        major = Axis("y", h / 2, 0.0, h, section.second_moment_major, section.w_el_major)
        minor = Axis("x", b / 2, 0.0, b, section.second_moment_minor, section.w_el_minor)
    else:
        flange_c = b - tw - r
        xw = tw / 2
        flange_plates = tuple(
            Plate(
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
        major = Axis("y", h / 2, 0.0, h, section.second_moment_major, section.w_el_major)
        minor = Axis("x", x_c, 0.0, b, section.second_moment_minor, section.w_el_minor)
    if web_c <= 0 or flange_c <= 0:
        raise InvalidSectionError(f"{section.designation}: a flat width is not positive.")
    web = Plate("web", "web", "internal", tw, web_c, web_c, (xw, tf + r), (xw, h - tf - r))
    note = (
        f"{section.shape} flat widths: web c = h - 2 tf - 2 r ({deduction}) = {web_c:.4g} mm, "
        f"flange outstand c = {flange_c:.4g} mm; tf is the printed mean thickness."
    )
    return Geometry(
        section.shape,
        (*flange_plates, web),
        section.area_mm2,
        major,
        minor,
        (note,),
        designation=section.designation,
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
    return classify_geometry(
        _geometry(section, welded),
        grade.designation,
        f_y,
        steps,
        notes,
        action=action,
        welded=welded,
        other=_geometry(section, not welded),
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
    return effective_geometry(
        _geometry(section, welded),
        grade.designation,
        f_y,
        steps,
        notes,
        action=action,
        welded=welded,
    )


# ---------------------------------------------------------------------------------------------
# Resistances (8.2.3, 8.2.4) and the check
# ---------------------------------------------------------------------------------------------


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
    f_y, steps, notes = _resolve_fy(grade, fy)
    w_pl = section.w_pl_major if axis == "major" else section.w_pl_minor
    w_el = section.w_el_major if axis == "major" else section.w_el_minor
    w_pl_note = (
        "W_pl is the printed plastic modulus S of IS 4923 (corner radii included)."
        if section.is_hollow
        else "W_pl is the plastic modulus of the idealised section (sections.py), not printed."
    )
    return bending_resistance_geometry(
        _geometry(section, welded),
        grade.designation,
        f_y,
        steps,
        notes,
        gamma_m0,
        axis=axis,
        w_el=w_el,
        w_pl=w_pl,
        w_pl_note=w_pl_note,
        welded=welded,
        other=_geometry(section, not welded),
        cls=cls,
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
