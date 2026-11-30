"""CSM designs (EN 1993-1-4:2025, Annex B) for the stainless materials of the comparison study.

The same API as the normal-method designs of ``design``: ``evaluate_csm`` checks one section for
one requirement, ``lightest_catalogue_csm`` and ``lightest_plate_box_csm`` search the same
candidate lists, and ``csm_gain_table`` sets the CSM mass beside the normal-method mass. The
resistances are the engine's (``services``): nothing of Annex B is recomputed here.

Cross-section level only, as ``design``: no member buckling. B.2(b) (member slenderness limits,
8.3.2.1(3), 8.3.3(3)) is therefore not checked and every note says so; lambda_LT = 0 is typed for
the bending run (B.6.3.1(1): B.19 or B.20 apply) because the study has no lateral-torsional
buckling.

Load cases (``design.Requirement``) and the clause the engine uses
------------------------------------------------------------------
* A, axial compression N_Ed: B.5 (B.6) then B.6.2, Formulas (B.15) or (B.16) with (B.17).
* B, major-axis bending M_Ed: B.5 (B.6) for the bending stress pattern, then B.6.3.2, Formula
  (B.19) (strain ratio below 1) or (B.20) with Table B.2.
* C, axial tension N_Ed: B.6.1, Formulas (B.12) to (B.14): N_csm,t,Rd = A f_csm,t / gamma_M0 with
  eps_csm,t / eps_y = min(15, C1 eps_u / eps_y). No hole is present.
* D, N_Ed with M_y,Ed = 0.1 m x N_Ed: B.6.4.1 (RHS, Formulas (B.21) to (B.24)) or B.6.4.2
  (I-section, Formulas (B.23) to (B.27)); the interaction is the engine's, not the linear sum of
  the normal method. The utilisation is the criterion's left-hand side (<= 1 to pass); where
  n_csm = N_Ed / N_csm,Rd >= 1 the criterion has no value and the utilisation is
  n_csm + M_Ed / M_csm,y,Rd (always > 1: the section fails).

Section to engine template
--------------------------
* Rolled I (catalogue idealisation: doubly symmetric, flange tf, web tw): the engine's rolled
  ``ISection`` with the root radius r1, so the flat widths are the ones of ``en_normal`` (web
  c = h - 2 tf - 2 r1, outstand c = (b - tw)/2 - r1, 8.2.2(5)); the radius is a width deduction
  only, the A, W_el of the catalogue (printed) and W_pl (idealised) are used as in the normal
  method.
* SHS and RHS (IS 4923): the engine's ``RHS`` template, c = h - 3t and b - 3t (8.2.2(5)), with
  A, W_el, W_pl as printed (the normal method uses the same).
* Plate box (``make_plate_box``): the same ``RHS`` template, sharp corners (r_o = 0), A, W_el,
  W_pl from the closed-form properties. Channels and equal angles are not supported.

Typed inputs of the engine that Annex B does not give, and where each comes from (no hidden
defaults; every one is also in the notes of every result)
---------------------------------------------------------------------------------------------
* E = 200 000 N/mm2: EN 1993-1-4:2025, 5.1.5(1) (``en_normal.ELASTIC_MODULUS``).
* nu = 0,3: 5.1.5(1) (``en_normal.POISSON``).
* Omega = 15 (``OMEGA_NOTE_VALUE``): the value in the NOTE of 7.4.3.5(3), the parameter of the
  strain cap min(Omega, C1 eps_u / eps_y) of B.5.1. It is the NOTE (recommended) value; the
  standard lets a National Annex or project specification choose Omega.
* gamma_M0 = 1,10: 8.1(1) NOTE, as ``design.STAINLESS_GAMMA_M0``.
* f_y, f_u: Table 5.1 sheet and plate values of the grade (as the normal method, not the
  hot-rolled footnote value); C1, C2, C3 of Table B.1 by family (repository data).
* k_sigma of each plate: SCI Design Manual (4th ed.) Tables 5.3 and 5.4, the same source and
  functions as ``en_normal`` (EN 1993-1-5 is not available): internal plate in uniform
  compression 4,0 (psi = 1), internal plate in bending about its mid-depth 23,9 (psi = -1),
  outstand with the larger stress at the supported edge and uniform compression 0,43. In
  compression every plate is in uniform compression; in major-axis bending of an I-section the web
  is in bending and the compressed flange outstand is uniform; in major-axis bending of a box the
  webs are in bending and the compressed flange (internal) is uniform. Annex B takes sigma_cr,cs
  as the lowest sigma_cr,p of the plates (B.5.2(3), conservative); no numerical sigma_cr,cs is used.
* lambda_LT = 0: cross-section level (above).
* No holes (tension), one equal-flange I-section: b and t_f of B.6.4.2 are the flange width and
  thickness of the template.

Fall-back (never silent)
------------------------
``evaluate_csm`` returns the normal-method result of ``design.evaluate`` for the section, with
``fell_back = True``, ``method = "normal"``, ``fallback_kind`` and ``fallback_reason`` (clause
named), in two cases:

1. ``"scope"``: the engine says the CSM does not apply (B.2(1) with B.5.1: lambda_p,cs above 1,60,
   engine ``NotApplicableError``). In tension the engine does not check the slenderness; B.2 is
   read literally and the slenderness of the section in uniform compression is checked here, so a
   very slender tension section also falls back (the plate box search never reaches one).
2. ``"no_gain"`` (``better_of=True``, the default): the CSM utilisation is higher than the
   normal-method utilisation of the same section. Annex B allows its resistances in place of
   those of 8.2 (B.3), the normal method remains an allowed route, so the designer takes the
   better of the two; the row says so. Typical case: lambda_p,cs in (0,68, 1,60], where the engine's
   strain ratio is below 1 and B.15 or B.19 may fall below the Class 4 effective-width result.
   ``better_of=False`` returns the raw CSM result (or the scope fall-back only).

The B.5.1 base curve changes at lambda_p,cs = 0,68; above it the strain ratio is below 1 but the
engine still gives a resistance up to 1,60, so 0,68 is not by itself a scope limit here.

Notes of a CSM result also state the gain over the normal method for the governing action
(``gain_pct``) and whether the strain ratio was held by the cap (``capped``): the cap
min(Omega, C1 eps_u / eps_y) set eps_csm / eps_y instead of the base curve of B.6.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field, fields
from functools import cache
from typing import Literal

from stainless_csm import services
from stainless_csm.comparison import design as _design
from stainless_csm.comparison import en_normal
from stainless_csm.comparison.design import (
    DEFAULT_CATALOGUE_SHAPES,
    PLATE_BOX_DEPTHS,
    PLATE_BOX_RATIOS,
    PLATE_BOX_THICKNESSES,
    STAINLESS_GAMMA_M0,
    DesignResult,
    Material,
    Requirement,
    SearchResult,
    Skipped,
    is_plate_box,
)
from stainless_csm.comparison.sections import (
    HOLLOW_SHAPES,
    ROLLED_SHAPES,
    CatalogueSection,
    Shape,
)
from stainless_csm.core.enums import SectionType
from stainless_csm.core.errors import InvalidSectionError, NotApplicableError
from stainless_csm.csm.bending import BendingAxis, moment_at, table_b2_row
from stainless_csm.csm.bending import formula_for as bending_formula_for
from stainless_csm.csm.combined import CombinedInput, check_combined
from stainless_csm.csm.deformation_capacity import LIMITS, DeformationResult, SectionFamily
from stainless_csm.material_models.csm_bilinear import CSMBilinearModel
from stainless_csm.sections.templates import Fabrication, PlateRole

OMEGA_NOTE_VALUE = 15.0  # EN 1993-1-4:2025, 7.4.3.5(3) NOTE
ELASTIC_MODULUS = en_normal.ELASTIC_MODULUS  # 5.1.5(1)
POISSON = en_normal.POISSON  # 5.1.5(1)
LAMBDA_LT_CROSS_SECTION = 0.0  # cross-section level: no lateral-torsional buckling
STANDARD = "EN 1993-1-4:2025, Annex B (CSM)"
SLENDERNESS_LIMIT = LIMITS[SectionFamily.FLAT_PLATES].upper  # 1,60 (B.5.1)
_TOL = 1e-9

# k_sigma, SCI Design Manual Tables 5.3 and 5.4, through the functions of en_normal
K_INTERNAL_UNIFORM = en_normal.k_sigma_internal(1.0)  # 4,0
K_INTERNAL_BENDING = en_normal.k_sigma_internal(-1.0)  # 23,9
K_OUTSTAND_UNIFORM = en_normal.k_sigma_outstand(1.0, tip_compressed=False)  # 0,43

FallbackKind = Literal["scope", "no_gain"]


@dataclass(frozen=True)
class CsmDesignResult(DesignResult):
    """A ``DesignResult`` plus what the CSM adds. The base fields are those of the method used.

    ``method`` is "csm", or "normal" when ``fell_back`` (the base fields are then the normal
    method's, from ``design.evaluate``). ``lambda_p_cs`` and ``strain_ratio`` are of the governing
    action's own stress pattern (compression for A, C, D; bending for B); for D the bending ones
    are in ``lambda_p_cs_bending`` and ``strain_ratio_bending``. ``capped`` is True when the cap
    min(Omega, C1 eps_u / eps_y) held a strain ratio. ``csm_utilisation`` is the raw CSM
    utilisation (None when the engine refused). ``gain_pct`` is the CSM resistance over the
    normal-method resistance of the same section, in per cent (N_Rd for A and C, M_Rd for B; for D
    the ratio of the two utilisations, normal over CSM), computed whenever the CSM ran, so it is
    negative where ``fallback_kind == "no_gain"``; None for a scope fall-back.
    """

    method: Literal["csm", "normal"] = "csm"
    fell_back: bool = False
    fallback_kind: FallbackKind | None = None
    fallback_reason: str | None = None
    fallback_clause: str | None = None
    lambda_p_cs: float | None = None
    strain_ratio: float | None = None
    lambda_p_cs_bending: float | None = None
    strain_ratio_bending: float | None = None
    capped: bool = False
    cap: float | None = None
    csm_utilisation: float | None = None
    normal_utilisation: float | None = None
    normal_n_rd: float | None = None
    normal_m_rd: float | None = None
    gain_pct: float | None = None
    normal: DesignResult | None = field(default=None, repr=False, compare=False)


# ----------------------------------------------------------------------------------------------
# Engine inputs
# ----------------------------------------------------------------------------------------------


@cache
def _model(designation: str) -> CSMBilinearModel:
    """B.4 model of a grade: Table 5.1 f_y, f_u, E from 5.1.5(1), Table B.1 coefficients."""
    material = services.build_material(
        services.MaterialForm(designation=designation, elastic_modulus=ELASTIC_MODULUS)
    )
    return CSMBilinearModel(material)


def _section_type(section: CatalogueSection) -> SectionType:
    if section.shape == "I":
        return SectionType.I_SECTION
    if section.shape in ("SHS", "RHS"):
        return SectionType.RHS
    raise ValueError(
        f"{section.designation}: CSM design supports rolled I, SHS, RHS and plate boxes, "
        f"not {section.shape!r}"
    )


def _geometry(section: CatalogueSection, k_web: float, k_flange: float) -> services.GeometryForm:
    """The section as the engine's template (8.2.2(5)); ``k_*`` are the typed k_sigma."""
    k = {PlateRole.WEB: k_web, PlateRole.FLANGE: k_flange}
    kind = services.GeometryKind.TEMPLATE
    if section.shape == "I":
        assert section.h and section.b and section.tw and section.tf
        return services.GeometryForm(
            kind=kind,
            shape=SectionType.I_SECTION,
            fabrication=Fabrication.ROLLED,
            h=section.h,
            b=section.b,
            tw=section.tw,
            tf=section.tf,
            r=section.r1,
            k_sigma=k,
        )
    assert section.h and section.b and section.t
    return services.GeometryForm(
        kind=kind,
        shape=SectionType.RHS,
        h=section.h,
        b=section.b,
        t=section.t,
        r_o=section.outer_corner_radius,
        k_sigma=k,
    )


def _k_sigmas(
    section: CatalogueSection, pattern: Literal["compression", "bending"]
) -> tuple[float, float]:
    """(web, flange) k_sigma of the stress pattern: see the module docstring."""
    flange = K_OUTSTAND_UNIFORM if section.shape == "I" else K_INTERNAL_UNIFORM
    web = K_INTERNAL_BENDING if pattern == "bending" else K_INTERNAL_UNIFORM
    return web, flange


def _deformation(
    section: CatalogueSection, pattern: Literal["compression", "bending"]
) -> services.DeformationForm:
    web, flange = _k_sigmas(section, pattern)
    return services.DeformationForm(
        geometry=_geometry(section, web, flange), omega=OMEGA_NOTE_VALUE, poisson_ratio=POISSON
    )


# ----------------------------------------------------------------------------------------------
# One CSM run
# ----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class _Run:
    utilisation: float
    n_rd: float | None
    m_rd: float | None
    clause: str
    lam: float
    ratio: float | None
    lam_bending: float | None
    ratio_bending: float | None
    capped: bool
    cap: float
    trace: tuple[object, ...]
    notes: tuple[str, ...]


def _cap_note(capped: bool, deformation: DeformationResult, what: str) -> str | None:
    if not capped:
        return None
    return (
        f"{what}: eps_csm/eps_y = {deformation.strain_ratio:.4g} is held by the cap "
        f"min(Omega, C1 eps_u/eps_y) = {deformation.cap:.4g} ({deformation.cap_source.value}); "
        f"the base curve (B.6) gave {deformation.raw_ratio:.4g}."
    )


@dataclass(frozen=True)
class _Bending:
    m_rd: float
    deformation: services.DeformationOutcome
    ratio: float
    alpha: float
    formula: str
    trace: tuple[object, ...]


def _require(value: float | None) -> float:
    if value is None:
        raise InvalidSectionError("a dimension of the section is missing")
    return float(value)


def _bending_fast(
    section: CatalogueSection,
    stype: SectionType,
    model: CSMBilinearModel,
    form: services.DeformationForm,
    gamma: float,
) -> _Bending:
    """B.5 then B.19 / B.20 with Table B.2 by the engine's own functions, major axis of a doubly
    symmetric section, lambda_LT = 0. It is what ``services.run_bending`` returns without building
    the Section Stage frames (about 0,6 s per call), which a search of hundreds of sections cannot
    afford; the tests check the two agree. ``full_trace=True`` uses ``services`` instead."""
    outcome = services.run_deformation_capacity(model, form)
    capacity = outcome.capacity
    capacity.require_allowed()  # NotApplicableError beyond the B.5 limit
    assert capacity.strain_ratio is not None
    row = table_b2_row(stype, BendingAxis.MAJOR, _require(section.h) / _require(section.b), None)
    m_rd = moment_at(
        model, capacity.strain_ratio, section.w_el_major, section.w_pl_major, row.alpha, gamma
    )
    return _Bending(
        m_rd,
        outcome,
        capacity.strain_ratio,
        row.alpha,
        bending_formula_for(capacity.strain_ratio).value,
        tuple(outcome.trace),
    )


def _run_csm(
    section: CatalogueSection, material: Material, requirement: Requirement, full_trace: bool
) -> _Run:
    """The engine run for the case; raises NotApplicableError where the CSM does not apply."""
    assert material.grade is not None
    model = _model(material.grade.designation)
    gamma = material.gamma_m0
    area = section.area_mm2
    case = requirement.case
    stype = _section_type(section)
    comp_form = _deformation(section, "compression")

    if case == "C":
        outcome = services.run_deformation_capacity(model, comp_form)
        capacity = outcome.capacity
        if not capacity.allowed:
            raise NotApplicableError(capacity.message or "B.5.1 slenderness limit exceeded")
        t = services.run_tension(model, services.TensionForm(area, stype, gamma))
        n_rd = t.resistance
        return _Run(
            requirement.n_ed / n_rd,
            n_rd,
            None,
            "B.6.1, Formulas (B.12) to (B.14)",
            outcome.slenderness.slenderness,
            t.strain_ratio,
            None,
            None,
            False,
            capacity.cap,
            tuple(t.trace),
            (
                f"Tension: eps_csm,t/eps_y = min(15, C1 eps_u/eps_y) = {t.strain_ratio:.4g} "
                f"({t.governing.value}); no holes. B.2 slenderness read on the section in uniform "
                f"compression: lambda_p,cs = {outcome.slenderness.slenderness:.3f} <= "
                f"{SLENDERNESS_LIMIT:g}.",
            ),
        )

    if case == "A":
        comp = services.run_compression(model, services.CompressionForm(comp_form, area, gamma))
        cap = comp.deformation.capacity
        notes = [n for n in (_cap_note(cap.capped, cap, "Compression"),) if n]
        return _Run(
            requirement.n_ed / comp.result.resistance,
            comp.result.resistance,
            None,
            f"B.6.2, Formula ({comp.result.formula.value})",
            comp.deformation.slenderness.slenderness,
            comp.result.strain_ratio,
            None,
            None,
            cap.capped,
            cap.cap,
            tuple(comp.trace),
            tuple(notes),
        )

    bend_form = _deformation(section, "bending")
    if case == "B":
        if full_trace:
            b = services.run_bending(
                model,
                services.BendingForm(
                    deformation=bend_form,
                    section_type=stype,
                    axis=BendingAxis.MAJOR,
                    w_el=section.w_el_major,
                    w_pl=section.w_pl_major,
                    gamma_m0=gamma,
                    lambda_lt=LAMBDA_LT_CROSS_SECTION,
                ),
            )
            bend = _Bending(
                b.result.design_resistance,
                b.deformation,
                b.result.strain_ratio,
                b.result.alpha,
                b.result.formula.value,
                tuple(b.trace),
            )
        else:
            bend = _bending_fast(section, stype, model, bend_form, gamma)
        cap = bend.deformation.capacity
        notes = [n for n in (_cap_note(cap.capped, cap, "Bending"),) if n]
        return _Run(
            requirement.m_ed / bend.m_rd,
            None,
            bend.m_rd,
            f"B.6.3.2, Formula ({bend.formula}), alpha = {bend.alpha:g} (Table B.2)",
            bend.deformation.slenderness.slenderness,
            bend.ratio,
            None,
            None,
            cap.capped,
            cap.cap,
            bend.trace if full_trace else (*model.trace, *bend.trace),
            tuple(notes),
        )

    # case D
    if full_trace:
        combined = services.run_combined(
            model,
            services.CombinedForm(
                section_type=stype,
                compression=comp_form,
                area=area,
                gamma_m0=gamma,
                n_ed=requirement.n_ed,
                m_y_ed=requirement.m_ed,
                m_z_ed=0.0,
                bending_y=services.CombinedAxisForm(
                    geometry=bend_form.geometry,
                    w_el=section.w_el_major,
                    w_pl=section.w_pl_major,
                    lambda_lt=LAMBDA_LT_CROSS_SECTION,
                ),
            ),
        )
        assert combined.bending_y is not None
        res = combined.result
        comp_def = combined.compression.deformation
        n_rd = combined.compression.result.resistance
        bend = _Bending(
            combined.bending_y.result.design_resistance,
            combined.bending_y.deformation,
            combined.bending_y.result.strain_ratio,
            combined.bending_y.result.alpha,
            combined.bending_y.result.formula.value,
            (),
        )
        comp_ratio = combined.compression.result.strain_ratio
        trace: tuple[object, ...] = tuple(combined.trace)
        extra = list(combined.notes)
    else:
        comp = services.run_compression(model, services.CompressionForm(comp_form, area, gamma))
        bend = _bending_fast(section, stype, model, bend_form, gamma)
        comp_def = comp.deformation
        n_rd = comp.result.resistance
        comp_ratio = comp.result.strain_ratio
        is_i = stype is SectionType.I_SECTION
        res = check_combined(
            CombinedInput(
                section_type=stype,
                n_ed=requirement.n_ed,
                m_y_ed=requirement.m_ed,
                m_z_ed=0.0,
                n_rd=n_rd,
                lambda_p_cs=comp.deformation.slenderness.slenderness,
                m_y_rd=bend.m_rd,
                m_z_rd=None,
                area=area,
                b=_require(section.b),
                h=None if is_i else _require(section.h),
                t=_require(section.tf if is_i else section.t),
            )
        )
        trace = (*comp.trace, *bend.trace, *res.trace)
        extra = []
    comp_cap = comp_def.capacity
    bend_cap = bend.deformation.capacity
    if res.criterion is not None:
        utilisation = res.criterion
    else:  # n_csm >= 1: B.21 to B.23 give no moment capacity
        utilisation = res.n_csm + requirement.m_ed / bend.m_rd
    notes = [
        n
        for n in (
            _cap_note(comp_cap.capped, comp_cap, "Compression"),
            _cap_note(bend_cap.capped, bend_cap, "Bending"),
        )
        if n
    ]
    notes.extend(extra)
    notes.append(
        f"Combined criterion {res.formula.value}: n_csm = {res.n_csm:.4f}"
        + (f", M_N,y,Rd = {res.m_n_y_rd / 1e6:.2f} kN m" if res.m_n_y_rd is not None else "")
        + f"; satisfied = {res.satisfied}."
    )
    if res.reason:
        notes.append(res.reason)
    return _Run(
        utilisation,
        n_rd,
        res.m_n_y_rd,
        f"B.6.4, Formula ({res.formula.value})",
        comp_def.slenderness.slenderness,
        comp_ratio,
        bend.deformation.slenderness.slenderness,
        bend.ratio,
        comp_cap.capped or bend_cap.capped,
        comp_cap.cap,
        trace,
        tuple(notes),
    )


# ----------------------------------------------------------------------------------------------
# Public evaluation
# ----------------------------------------------------------------------------------------------

_INPUT_NOTE = (
    f"CSM inputs not given by Annex B: E = {ELASTIC_MODULUS:g} N/mm2 and nu = {POISSON:g} "
    f"(5.1.5(1)); Omega = {OMEGA_NOTE_VALUE:g} (7.4.3.5(3) NOTE value); gamma_M0 = "
    f"{STAINLESS_GAMMA_M0:g} (8.1(1) NOTE); k_sigma from SCI Design Manual Tables 5.3, 5.4 "
    f"(compression: internal {K_INTERNAL_UNIFORM:g}, outstand {K_OUTSTAND_UNIFORM:g}; bending: "
    f"web {K_INTERNAL_BENDING:g}); lambda_LT = {LAMBDA_LT_CROSS_SECTION:g} (cross-section level). "
    "B.2(b) member slenderness limits are not checked (cross-section level)."
)


def _base_fields(result: DesignResult) -> dict[str, object]:
    return {f.name: getattr(result, f.name) for f in fields(DesignResult)}


def _normal_resistance(normal: DesignResult, case: str) -> float | None:
    return normal.m_rd if case == "B" else normal.n_rd


def _fallback(
    normal: DesignResult,
    kind: FallbackKind,
    reason: str,
    clause: str,
    *,
    run: _Run | None = None,
    gain_pct: float | None = None,
) -> CsmDesignResult:
    notes = (
        *normal.notes,
        f"CSM FALL-BACK ({kind}, {clause}): {reason} The normal-method result is used.",
        _INPUT_NOTE,
    )
    base = _base_fields(normal)
    base["notes"] = notes
    return CsmDesignResult(
        **base,  # type: ignore[arg-type]
        method="normal",
        fell_back=True,
        fallback_kind=kind,
        fallback_reason=reason,
        fallback_clause=clause,
        lambda_p_cs=None if run is None else run.lam,
        strain_ratio=None if run is None else run.ratio,
        lambda_p_cs_bending=None if run is None else run.lam_bending,
        strain_ratio_bending=None if run is None else run.ratio_bending,
        capped=False if run is None else run.capped,
        cap=None if run is None else run.cap,
        csm_utilisation=None if run is None else run.utilisation,
        normal_utilisation=normal.utilisation,
        normal_n_rd=normal.n_rd,
        normal_m_rd=normal.m_rd,
        gain_pct=gain_pct,
        normal=normal,
    )


def _gain_pct(run: _Run, normal: DesignResult, case: str) -> float | None:
    if case == "D":
        return (normal.utilisation / run.utilisation - 1.0) * 100.0
    csm = run.m_rd if case == "B" else run.n_rd
    ref = _normal_resistance(normal, case)
    if csm is None or ref is None or ref <= 0:
        return None
    return (csm / ref - 1.0) * 100.0


def evaluate_csm(
    section: CatalogueSection,
    material: Material,
    requirement: Requirement,
    *,
    better_of: bool = True,
    full_trace: bool = False,
) -> CsmDesignResult:
    """CSM check of one section for one requirement (module docstring: engine, inputs, fall-back).

    ``material`` must be a stainless grade of ``design.stainless``; mild steel raises ValueError.
    The result is a ``CsmDesignResult``; when the CSM does not apply (``fallback_kind="scope"``) or
    is worse than the normal method (``"no_gain"``, only with ``better_of=True``) the base fields
    are the normal method's and ``fell_back`` is True with the reason and clause. May raise
    InvalidSectionError (invalid geometry) and ValueError (a shape the CSM design does not support).

    ``full_trace=True`` runs the engine's full ``services.run_bending`` / ``run_combined`` (the
    complete Annex B working, but about 0,7 s per call because it builds the Section Stage
    frames); the default computes the same resistances by the engine's own B.5, B.19, B.20, Table
    B.2 and B.21 to B.27 functions and the trace holds B.4, B.5 and the compression working.
    """
    if not material.is_stainless or material.grade is None:
        raise ValueError(
            f"CSM (EN 1993-1-4 Annex B) applies to stainless steel only; {material.key!r} is not"
        )
    _section_type(section)  # unsupported shapes raise before any work
    normal = _design.evaluate(section, material, requirement)
    try:
        run = _run_csm(section, material, requirement, full_trace)
    except NotApplicableError as exc:
        return _fallback(normal, "scope", str(exc), "B.2(1), B.5.1")
    gain = _gain_pct(run, normal, requirement.case)
    if better_of and run.utilisation > normal.utilisation + _TOL:
        return _fallback(
            normal,
            "no_gain",
            f"CSM utilisation {run.utilisation:.4f} is above the normal-method utilisation "
            f"{normal.utilisation:.4f} (lambda_p,cs = {run.lam:.3f}, eps_csm/eps_y = "
            f"{run.ratio if run.ratio is not None else float('nan'):.4g}); the better of the two "
            "allowed methods is taken (B.3).",
            run.clause,
            run=run,
            gain_pct=gain,
        )
    notes = list(run.notes)
    if gain is not None:
        basis = "utilisation" if requirement.case == "D" else "resistance"
        notes.insert(
            0,
            f"CSM {basis} is {gain:+.1f} % against the normal method for this section "
            f"({'CSM exceeds' if gain > 0 else 'CSM does not exceed'} the normal method).",
        )
    notes.append(
        "Normal-method utilisation of the same section: "
        f"{normal.utilisation:.4f} (CSM {run.utilisation:.4f})."
    )
    notes.append(_INPUT_NOTE)
    if material.density != _design.REFERENCE_DENSITY:
        notes.append(f"Mass scaled to the density of {material.key} ({material.density:g} kg/m3).")
    return CsmDesignResult(
        section.designation,
        section.shape,
        "plate box" if is_plate_box(section) else "catalogue",
        material.key,
        STANDARD,
        requirement,
        section.h,
        section.b,
        normal.thickness,
        None,
        normal.mass_per_m,
        section.surface_area_per_m,
        material.fy_nominal,
        material.gamma_m0,
        None,
        run.n_rd,
        run.m_rd,
        run.utilisation,
        run.utilisation <= 1.0 + 1e-12,
        run.clause,
        tuple(notes),
        run.trace,
        method="csm",
        fell_back=False,
        lambda_p_cs=run.lam,
        strain_ratio=run.ratio,
        lambda_p_cs_bending=run.lam_bending,
        strain_ratio_bending=run.ratio_bending,
        capped=run.capped,
        cap=run.cap,
        csm_utilisation=run.utilisation,
        normal_utilisation=normal.utilisation,
        normal_n_rd=normal.n_rd,
        normal_m_rd=normal.m_rd,
        gain_pct=gain,
        normal=normal,
    )


# ----------------------------------------------------------------------------------------------
# Searches
# ----------------------------------------------------------------------------------------------


def _try(
    section: CatalogueSection,
    material: Material,
    requirement: Requirement,
    skipped: list[Skipped],
    better_of: bool,
) -> CsmDesignResult | None:
    try:
        return evaluate_csm(section, material, requirement, better_of=better_of)
    except (NotImplementedError, InvalidSectionError) as exc:
        skipped.append(Skipped(section.designation, f"{type(exc).__name__}: {exc}"))
        return None


def lightest_catalogue_csm(
    material: Material,
    requirement: Requirement,
    shapes: tuple[Shape, ...] = DEFAULT_CATALOGUE_SHAPES,
    *,
    better_of: bool = True,
) -> SearchResult:
    """Lightest catalogue section that passes by the CSM (with the fall-back), as
    ``design.lightest_catalogue``: same candidates, every section evaluated, sorted by mass then
    depth. The candidates are ``CsmDesignResult`` objects."""
    for s in shapes:
        if s not in (*ROLLED_SHAPES, *HOLLOW_SHAPES):
            raise ValueError(f"unknown shape {s!r}")
    skipped: list[Skipped] = []
    results: list[DesignResult] = []
    for section in _design._catalogue(tuple(shapes)):
        r = _try(section, material, requirement, skipped, better_of)
        if r is not None:
            results.append(r)
    results.sort(key=_design._sort_key)
    return _design._finish(results, skipped, len(results) + len(skipped))


def _cannot_pass_csm(section: CatalogueSection, material: Material, req: Requirement) -> bool:
    """Sound necessary conditions for the CSM (or its fall-back) to pass.

    N_Ed <= A f_max / gamma_M0 and M_Ed <= W_pl f_y (1 + (E_sh/E)(r_max - 1)) / gamma_M0, with
    r_max the strain-ratio cap min(Omega, C1 eps_u/eps_y) and f_max = f_y + E_sh eps_y (r_max - 1)
    the greatest stress of the engine's formulas (B.12, B.17, B.20 with W_el <= W_pl); the normal
    method's A f_y / gamma_M0 and W_pl f_y / gamma_M0 are also allowed (fall-back). The interaction
    of B.21 to B.27 has a plateau, so no sum is used.
    """
    assert material.grade is not None
    model = _model(material.grade.designation)
    cap = max(min(OMEGA_NOTE_VALUE, model.strain_limit_ratio_c1), 1.0)
    fy = material.fy_nominal
    e_sh_over_e = model.hardening_ratio
    stress = fy * (1.0 + e_sh_over_e * (cap - 1.0))  # f_y + E_sh eps_y (r - 1)
    n_cap = 15.0 if req.is_tension else cap
    n_stress = fy * (1.0 + e_sh_over_e * (max(n_cap, 1.0) - 1.0))
    gamma = material.gamma_m0
    n_max = section.area_mm2 * max(n_stress, stress) / gamma
    m_max = section.w_pl_major * stress / gamma
    return req.n_ed > n_max or req.m_ed > m_max


def lightest_plate_box_csm(
    material: Material,
    requirement: Requirement,
    depths: Sequence[float] = PLATE_BOX_DEPTHS,
    ratios: Sequence[float] = PLATE_BOX_RATIOS,
    thicknesses: Sequence[float] = PLATE_BOX_THICKNESSES,
    *,
    better_of: bool = True,
) -> SearchResult:
    """Lightest fabricated plate box that passes by the CSM (with the fall-back), as
    ``design.lightest_plate_box``: same grid and order, stop at the first pass; boxes that cannot
    pass the gross CSM bounds (``_cannot_pass_csm``) are not evaluated."""
    boxes = _design._plate_boxes(tuple(depths), tuple(ratios), tuple(thicknesses))
    skipped: list[Skipped] = []
    results: list[DesignResult] = []
    evaluated = 0
    for section in boxes:
        if _cannot_pass_csm(section, material, requirement):
            continue
        evaluated += 1
        r = _try(section, material, requirement, skipped, better_of)
        if r is None:
            continue
        results.append(r)
        if r.passes:
            break
    if not results and not skipped and boxes:
        strongest = max(boxes, key=lambda s: s.w_pl_major + s.area_mm2)
        r = _try(strongest, material, requirement, skipped, better_of)
        if r is not None:
            results.append(r)
            evaluated += 1
    return _design._finish(results, skipped, evaluated)


# ----------------------------------------------------------------------------------------------
# Gain table
# ----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class GainRow:
    """Normal-method and CSM sizing of one requirement, one material, one section family.

    ``saving_pct`` = (1 - CSM mass / normal mass) x 100, None when either has no section.
    ``fell_back`` is True when the CSM best is a fall-back (it then equals the normal result of
    that section, flagged by ``fallback_kind`` and ``fallback_reason``).
    """

    material: str
    requirement: Requirement
    origin: Literal["catalogue", "plate box"]
    normal_section: str | None
    normal_mass: float | None
    csm_section: str | None
    csm_mass: float | None
    saving_pct: float | None
    fell_back: bool
    fallback_kind: FallbackKind | None
    fallback_reason: str | None
    csm_utilisation: float | None
    normal_utilisation: float | None
    csm: CsmDesignResult | None = field(default=None, repr=False, compare=False)
    normal: DesignResult | None = field(default=None, repr=False, compare=False)


def _row(
    material: Material,
    requirement: Requirement,
    origin: Literal["catalogue", "plate box"],
    normal: SearchResult,
    csm: SearchResult,
) -> GainRow:
    nb, cb = normal.best, csm.best
    assert cb is None or isinstance(cb, CsmDesignResult)
    saving = None
    if nb is not None and cb is not None:
        saving = (1.0 - cb.mass_per_m / nb.mass_per_m) * 100.0
    return GainRow(
        material.key,
        requirement,
        origin,
        None if nb is None else nb.designation,
        None if nb is None else nb.mass_per_m,
        None if cb is None else cb.designation,
        None if cb is None else cb.mass_per_m,
        saving,
        bool(cb is not None and cb.fell_back),
        None if cb is None else cb.fallback_kind,
        None if cb is None else cb.fallback_reason,
        None if cb is None else cb.utilisation,
        None if nb is None else nb.utilisation,
        cb,
        nb,
    )


def csm_gain_table(
    materials: Iterable[Material],
    requirements: Iterable[Requirement],
    *,
    origins: Sequence[Literal["catalogue", "plate box"]] = ("catalogue", "plate box"),
    shapes: tuple[Shape, ...] = DEFAULT_CATALOGUE_SHAPES,
    better_of: bool = True,
) -> list[GainRow]:
    """Per requirement, material and section family: the normal-method lightest section
    (``design.lightest_*``) and the CSM lightest section, their masses (kg/m, at the density of
    the material) and the saving. Rows are ordered material, requirement, origin."""
    reqs = list(requirements)
    rows: list[GainRow] = []
    for material in materials:
        for req in reqs:
            for origin in origins:
                if origin == "catalogue":
                    normal = _design.lightest_catalogue(material, req, shapes)
                    csm = lightest_catalogue_csm(material, req, shapes, better_of=better_of)
                else:
                    normal = _design.lightest_plate_box(material, req)
                    csm = lightest_plate_box_csm(material, req, better_of=better_of)
                rows.append(_row(material, req, origin, normal, csm))
    return rows
