"""B.6.3.1 to B.6.3.3: CSM bending resistance, Table B.2, Formula B.18 and ε_csm,max.

Units: N, mm, N/mm². The moment is in N mm; convert to kN m only at the UI edge.

The strain limit ε_csm / ε_y comes from B.5.1 (a :class:`DeformationResult`) run for the section
*in bending*: the plates carry a bending stress pattern, so their k_σ (or σ_cr,cs) are not the ones
of compression. Below 1.0 the section buckles before it yields and Formula B.19 is linear in the
ratio; from 1.0 Formula B.20 credits strain hardening and the plastic reserve, with the bending
parameter α of Table B.2.

W_el, W_pl and λ_LT are not defined by Annex B and are inputs. Bending about an axis of symmetry is
calculated for λ_LT <= 0.4: up to 0.2 the resistance is B.19 or B.20, and from 0.2 to 0.4 Formula
B.18 interpolates between it and M_c,Rd of 8.2.4, an input. λ_LT above 0.4 raises
:class:`NotApplicableError` (B.6.3.1 does not apply), and so does a B.18 case where M_csm,c,Rd
is not greater than M_c,Rd (B.6.3.1(2) then gives no CSM resistance).

B.6.3.3, bending about an axis that is not one of symmetry (channel minor axis, T-section major
axis, angles): B.19 or B.20 with ε_csm,max/ε_y in place of ε_csm/ε_y, and W_el relative to the fibre
that yields first (typed). ε_csm,max is the larger of ε_csm (the extreme compression fibre, B.5.1)
and the outer-fibre tensile strain ε_csm,t. A linear strain distribution about the neutral axis
gives ε_csm,t = ε_csm d_t / d_c (derived; the standard states the assumption, not the formula),
with d_c and d_t the distances from the neutral axis to the extreme compression and tension fibres.
The neutral axes are typed (never taken from the geometry module). First the elastic axis is used;
if ε_csm,max > ε_y the design axis is recalculated, at the mid-distance between the elastic and
plastic axes (the approximation printed in B.6.3.3(3)) or from cross-section equilibrium.

Distances are measured along the direction of bending from the extreme TENSION fibre (the side
that is in tension for the moment you check) to the extreme compression fibre, so the same typed
numbers are right for sagging and hogging: the hogging flag of the Stage only decides which edge of
the drawing the tension fibre is. The equilibrium solve takes the extreme compression fibre at
ε_csm (the B.5.1 value, the strain the section can reach at the compression fibre), finds the
axis from ∫σ dA = 0 with σ from the B.4 curve, and then ε_csm,t follows from the straight line.
"""

import math
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum

from stainless_csm.core import units
from stainless_csm.core.decision import DecisionStep
from stainless_csm.core.enums import SectionType
from stainless_csm.core.errors import (
    InvalidMaterialError,
    InvalidSectionError,
    MissingInputError,
    NotApplicableError,
    NotBuiltYetError,
)
from stainless_csm.core.latex import tex
from stainless_csm.core.trace import CalcStep, CalcTrace, Source, SourceKind, code, user_input
from stainless_csm.csm.deformation_capacity import DeformationResult, decision_step
from stainless_csm.csm.equilibrium import equilibrium_axis
from stainless_csm.csm.stage import StageFrames, bending_frames
from stainless_csm.data.repository import BendingParameterRow, bending_parameter_rows
from stainless_csm.material_models.csm_bilinear import CSMBilinearModel
from stainless_csm.sections.properties import WidthProfile

_CLAUSE = "B.6.3.2"
_GATE_CLAUSE = "B.6.3.1"
_MAX_CLAUSE = "B.6.3.3"
CLAUSES = (_GATE_CLAUSE, _CLAUSE, _MAX_CLAUSE)

# The strain ratio at which B.19 ends and B.20 starts.
BRANCH_STRAIN_RATIO = 1.0
# B.6.3.1(1): B.19 or B.20 apply for λ_LT <= 0.2; (2): B.18 interpolates up to 0.4.
LAMBDA_LT_DIRECT = 0.2
LAMBDA_LT_LIMIT = 0.4

NOT_APPLICABLE_LAMBDA_LT = "B.6.3.1 does not apply; use 8.2.4"

MEMBER_NOTE = (
    "This is the cross-section resistance of B.6.3.2. Lateral-torsional buckling (8.3) is outside "
    "Annex B and is not checked: λ_LT is the value you give."
)


class BendingAxis(Enum):
    """The axis the section bends about (Table B.2): y-y is the major axis, z-z the minor axis."""

    MAJOR = "major"
    MINOR = "minor"


class BendingFormula(Enum):
    """Which formula of B.6.3.2 gave the resistance."""

    B19 = "B.19"
    B20 = "B.20"


# The cases B.6.3.2 covers: bending about an axis of symmetry. The T-section is symmetric about its
# stem (the minor axis); a channel about the axis through its two flanges (the major axis).
_SYMMETRY_AXES: dict[SectionType, frozenset[BendingAxis]] = {
    SectionType.I_SECTION: frozenset(BendingAxis),
    SectionType.RHS: frozenset(BendingAxis),
    SectionType.CHS: frozenset(BendingAxis),
    SectionType.CHANNEL: frozenset({BendingAxis.MAJOR}),
    SectionType.T_SECTION: frozenset({BendingAxis.MINOR}),
    SectionType.ANGLE: frozenset(),
}


def about_axis_of_symmetry(section_type: SectionType, axis: BendingAxis | None) -> bool:
    """True where B.6.3.2 applies: bending about an axis of symmetry of the section."""
    if section_type is SectionType.CHS:
        return True
    return axis in _SYMMETRY_AXES[section_type]


def require_axis(section_type: SectionType, axis: BendingAxis | None) -> None:
    """A circular hollow section bends alike about every axis; any other shape needs the choice."""
    if axis is None and section_type is not SectionType.CHS:
        raise MissingInputError(
            "Please give the axis of bending (major y-y or minor z-z): Table B.2 and the "
            "section moduli depend on it.",
            ("axis of bending",),
        )


def check_scope(section_type: SectionType, axis: BendingAxis | None, lambda_lt: float) -> None:
    """The gate of B.6.3.1 and the scope of B.6.3.2, before any calculation.

    - λ_LT above 0.4: refused, B.6.3.1 does not apply (use 8.2.4).

    A shape about an axis that is not one of symmetry is in scope (B.6.3.3): it needs the
    neutral-axis inputs, checked by :func:`require_neutral_axis`. 0.2 < λ_LT <= 0.4 is in scope:
    B.18 interpolates, and needs M_c,Rd (checked by :func:`require_m_c_rd`).
    """
    if not math.isfinite(lambda_lt) or lambda_lt < 0:
        raise InvalidSectionError(f"λ_LT must be zero or more, got {lambda_lt!r}.")
    if lambda_lt > LAMBDA_LT_LIMIT:
        raise NotApplicableError(
            f"{NOT_APPLICABLE_LAMBDA_LT}: λ_LT = {lambda_lt:g} is above {LAMBDA_LT_LIMIT:g}, "
            "so the CSM bending resistance of B.6.3 is not used."
        )
    require_axis(section_type, axis)


class DesignAxisMethod(Enum):
    """How the design neutral axis of B.6.3.3(3) is found when ε_csm,max > ε_y."""

    MIDWAY = "midway"  # mid-distance between the elastic and plastic axes (printed approximation)
    EQUILIBRIUM = "equilibrium"  # cross-section equilibrium, ∫σ dA = 0 (Gere & Timoshenko)


EQUILIBRIUM_CITATION = (
    "Gere & Timoshenko, Mechanics of Materials, 2nd ed., Section 10.7, Formula (10-28): the "
    "neutral axis from the equilibrium of the section, with σ from the B.4 curve; the route "
    "EN 1993-1-4:2025, B.6.3.3(3) allows without giving a procedure"
)


def requires_max_strain(
    section_type: SectionType,
    axis: BendingAxis | None,
    symmetric_about_axis: bool | None = None,
) -> bool:
    """True where B.6.3.3 applies: bending about an axis that is not one of symmetry.

    `symmetric_about_axis` overrides the rule of the type table (None keeps it): a custom
    I-section with unequal flanges about its major axis is not symmetric about it, so False sends
    it through B.6.3.3. Detecting that from the geometry is a later step; this is its hook.
    """
    if symmetric_about_axis is not None:
        return not symmetric_about_axis
    return not about_axis_of_symmetry(section_type, axis)


@dataclass(frozen=True, slots=True)
class NeutralAxisInput:
    """The typed inputs of B.6.3.3, all in mm along the direction of bending.

    Positions are measured from the extreme tension fibre toward the extreme compression fibre,
    so `depth` is the distance between the two extreme fibres, and d_t = z, d_c = depth − z for an
    axis at z. The plastic axis is needed only for the "midway" method.
    """

    depth: float  # distance between the extreme tension and compression fibres
    elastic_axis: float  # z of the elastic neutral axis (through the centroid)
    method: DesignAxisMethod
    plastic_axis: float | None = None  # z of the plastic neutral axis (equal areas)

    def __post_init__(self) -> None:
        if not math.isfinite(self.depth) or self.depth <= 0:
            raise InvalidSectionError(
                "The depth of the section along the direction of bending (extreme tension fibre "
                f"to extreme compression fibre) must be a positive number, got {self.depth!r}."
            )
        self._inside("elastic neutral axis", self.elastic_axis)
        if self.plastic_axis is not None:
            self._inside("plastic neutral axis", self.plastic_axis)
        if self.method is DesignAxisMethod.MIDWAY and self.plastic_axis is None:
            raise InvalidSectionError(
                "The midway method of B.6.3.3(3) needs the position of the plastic neutral axis: "
                "give it, or choose the equilibrium method."
            )

    def _inside(self, name: str, z: float) -> None:
        if not math.isfinite(z) or not 0 < z < self.depth:
            raise InvalidSectionError(
                f"The {name} must lie inside the section: z = {z!r} mm from the extreme tension "
                f"fibre, between 0 and {self.depth:g} mm. Otherwise d_t = z or d_c = depth − z "
                "is zero or negative."
            )


def require_neutral_axis(
    section_type: SectionType,
    axis: BendingAxis | None,
    neutral_axis: NeutralAxisInput | None,
    symmetric_about_axis: bool | None = None,
) -> None:
    """B.6.3.3 needs the typed neutral-axis inputs; nothing is assumed."""
    if requires_max_strain(section_type, axis, symmetric_about_axis) and neutral_axis is None:
        where = f"{section_type.value}, {axis.value} axis" if axis else section_type.value
        raise MissingInputError(
            f"B.6.3.3: the {where} is not an axis of symmetry, so ε_csm,max and the fibre that "
            "yields first are needed. Please give the section depth along the bending direction, "
            "the position of the elastic neutral axis (from the extreme tension fibre), the "
            "design-axis method (midway or equilibrium) and, for the midway method, the position "
            "of the plastic neutral axis.",
            ("section depth", "elastic neutral axis", "design-axis method"),
        )


def interpolates(lambda_lt: float) -> bool:
    """True where B.6.3.1(2) applies: 0.2 < λ_LT <= 0.4, Formula B.18."""
    return LAMBDA_LT_DIRECT < lambda_lt <= LAMBDA_LT_LIMIT


def require_m_c_rd(lambda_lt: float, m_c_rd: float | None) -> None:
    """B.18 needs M_c,Rd of 8.2.4, which is outside Annex B and so an input."""
    if interpolates(lambda_lt) and m_c_rd is None:
        raise MissingInputError(
            f"Please give M_c,Rd, the bending resistance of 8.2.4: λ_LT = {lambda_lt:g} lies "
            f"between {LAMBDA_LT_DIRECT:g} and {LAMBDA_LT_LIMIT:g}, so B.6.3.1(2) interpolates "
            "between M_csm,c,Rd and M_c,Rd (Formula B.18).",
            ("M_c,Rd",),
        )


def moment_b18(m_csm_c_rd: float, m_c_rd: float, lambda_lt: float) -> float:
    """Formula (B.18): M_csm,int,Rd = M_c,Rd + (M_csm,c,Rd − M_c,Rd)(0.4 − λ_LT)/0.2, in N mm."""
    return m_c_rd + (m_csm_c_rd - m_c_rd) * (LAMBDA_LT_LIMIT - lambda_lt) / (
        LAMBDA_LT_LIMIT - LAMBDA_LT_DIRECT
    )


def table_b2_rows() -> tuple[BendingParameterRow, ...]:
    """Table B.2 as printed."""
    return bending_parameter_rows()


def _row_matches(
    row: BendingParameterRow,
    section_type: SectionType,
    axis: BendingAxis | None,
    h_over_b: float | None,
    legs_equal: bool | None,
) -> bool:
    if row.section_type != section_type.value:
        return False
    if row.axis != "any" and (axis is None or row.axis != axis.value):
        return False
    if row.legs is not None:
        if legs_equal is None:
            raise InvalidSectionError(
                "Table B.2 distinguishes equal and unequal angles: give both leg lengths."
            )
        if (row.legs == "equal") is not legs_equal:
            return False
    if row.ratio_min is not None or row.ratio_max is not None:
        if h_over_b is None:
            raise InvalidSectionError(
                "Table B.2 depends on the aspect ratio h/b for this section and axis: "
                "give the dimensions h and b."
            )
        if row.ratio_min is not None and h_over_b < row.ratio_min:
            return False
        if row.ratio_max is not None and h_over_b >= row.ratio_max:
            return False
    return True


def table_b2_row(
    section_type: SectionType,
    axis: BendingAxis | None,
    h_over_b: float | None = None,
    legs_equal: bool | None = None,
) -> BendingParameterRow:
    """The row of Table B.2 for a section type, axis and (where the table asks) h/b."""
    found = [
        row
        for row in table_b2_rows()
        if _row_matches(row, section_type, axis, h_over_b, legs_equal)
    ]
    if not found and axis is None:
        require_axis(section_type, axis)  # the rows of this shape depend on the axis
    if len(found) != 1:  # a table with overlapping or missing rows is a data error
        raise InvalidSectionError(
            f"Table B.2 has {len(found)} rows for {section_type.value}, {axis}, h/b {h_over_b}."
        )
    return found[0]


def moment_b19(strain_ratio: float, w_el: float, fy: float, gamma_m0: float) -> float:
    """Formula (B.19): M_csm,c,Rd = (ε_csm/ε_y) W_el f_y / γM0, in N mm."""
    return strain_ratio * w_el * fy / gamma_m0


def moment_b20(
    strain_ratio: float,
    w_el: float,
    w_pl: float,
    fy: float,
    e_sh_over_e: float,
    alpha: float,
    gamma_m0: float,
) -> float:
    """Formula (B.20), in N mm:

    M = (W_pl f_y / γM0) [1 + (E_sh/E)(W_el/W_pl)(r − 1) − (1 − W_el/W_pl) r^−α],  r = ε_csm/ε_y

    `e_sh_over_e` is E_sh / E; passing 0 gives the pure shape of the formula, whose limit for a
    large strain ratio is W_pl f_y / γM0.
    """
    shape = w_el / w_pl
    bracket = (
        1 + e_sh_over_e * shape * (strain_ratio - 1) - (1 - shape) / math.pow(strain_ratio, alpha)
    )
    return w_pl * fy / gamma_m0 * bracket


def formula_for(strain_ratio: float) -> BendingFormula:
    """B.19 for ε_csm/ε_y < 1.0, B.20 for ε_csm/ε_y >= 1.0."""
    return BendingFormula.B19 if strain_ratio < BRANCH_STRAIN_RATIO else BendingFormula.B20


def moment_at(
    model: CSMBilinearModel,
    strain_ratio: float,
    w_el: float,
    w_pl: float,
    alpha: float,
    gamma_m0: float,
) -> float:
    """M_csm,c,Rd at a strain ratio from B.19 or B.20 (the chart's curve and the result), N mm."""
    fy = model.material.fy
    if formula_for(strain_ratio) is BendingFormula.B19:
        return moment_b19(strain_ratio, w_el, fy, gamma_m0)
    return moment_b20(
        strain_ratio,
        w_el,
        w_pl,
        fy,
        model.strain_hardening_modulus / model.material.elastic_modulus,
        alpha,
        gamma_m0,
    )


@dataclass(frozen=True, slots=True)
class BendingInput:
    model: CSMBilinearModel
    deformation: DeformationResult  # B.5.1, for the same section in bending
    section_type: SectionType
    axis: BendingAxis | None  # None only for a circular hollow section
    w_el: float  # mm³, about the axis of bending: an input
    w_pl: float  # mm³
    gamma_m0: float
    lambda_lt: float  # λ_LT, an input (member design, outside Annex B)
    h_over_b: float | None = None  # the aspect ratio, where Table B.2 asks for it
    legs_equal: bool | None = None  # angles only
    # the section's width along the bending depth, for the neutral axis of the Stage's frames; the
    # resistance does not use it
    profile: WidthProfile | None = None
    # M_c,Rd of 8.2.4 in N mm: typed, or computed by the caller (then `m_c_rd_computed` says how);
    # used only by B.18 (0.2 < λ_LT <= 0.4)
    m_c_rd: float | None = None
    m_c_rd_computed: str | None = None
    # B.6.3.3: the typed neutral-axis inputs, needed for a shape about an axis that is not one of
    # symmetry (W_el is then the modulus relative to the fibre that yields first)
    neutral_axis: NeutralAxisInput | None = None
    # Overrides the type table's rule: None = the table (an I-section is symmetric about both its
    # axes), False = not symmetric about this axis (so B.6.3.3), True = symmetric (B.6.3.2)
    symmetric_about_axis: bool | None = None
    # where W_el came from when it was not typed (the section's own properties): only the B.6.3.3
    # W_el step uses it, to say so in place of "your input"
    w_el_from_section: str | None = None

    def __post_init__(self) -> None:
        for name, value in (("W_el", self.w_el), ("W_pl", self.w_pl), ("γM0", self.gamma_m0)):
            if not math.isfinite(value) or value <= 0:
                raise InvalidMaterialError(f"{name} must be a positive number, got {value!r}.")
        if self.m_c_rd is not None and (not math.isfinite(self.m_c_rd) or self.m_c_rd <= 0):
            raise InvalidSectionError(f"M_c,Rd must be a positive number, got {self.m_c_rd!r}.")
        if self.w_pl < self.w_el:
            raise InvalidSectionError(
                f"W_pl ({self.w_pl:g} mm³) is less than W_el ({self.w_el:g} mm³): the plastic "
                "modulus is never smaller than the elastic one. Check the two values."
            )


@dataclass(frozen=True, slots=True)
class MaxStrainResult:
    """What B.6.3.3 produced: strain ratios (ε/ε_y) and distances in mm from the tension fibre."""

    method: DesignAxisMethod  # the user's choice (used only if ε_csm,max > ε_y)
    depth: float  # extreme tension fibre to extreme compression fibre
    elastic_axis: float
    plastic_axis: float | None
    compression_ratio: float  # ε_csm / ε_y at the extreme compression fibre (B.5.1)
    elastic_tension_ratio: float  # ε_csm,t / ε_y with the elastic axis
    recalculated: bool  # ε_csm,max > ε_y at the elastic axis, so the design axis was found
    design_axis: float  # the axis behind max_ratio: the elastic axis unless recalculated
    tension_ratio: float  # ε_csm,t / ε_y with the design axis
    max_ratio: float  # ε_csm,max / ε_y: what B.19 and B.20 use


@dataclass(frozen=True, slots=True)
class BendingResult:
    strain_ratio: float  # ε_csm / ε_y, from B.5.1
    formula: BendingFormula
    alpha: float
    alpha_row: BendingParameterRow  # the row of Table B.2 that gave α
    elastic_moment: float  # W_el f_y / γM0, N mm (what B.19 gives at ε_csm/ε_y = 1)
    plastic_moment: float  # W_pl f_y / γM0, N mm (the factor in front of B.20)
    resistance: float  # M_csm,c,Rd, N mm
    above_elastic: float  # M_csm,c,Rd / M_el − 1, a fraction
    above_plastic: float  # M_csm,c,Rd / M_pl − 1, a fraction (negative on the B.19 branch)
    frames: StageFrames  # the section loaded from zero strain to ε_csm (the Section Stage slider)
    notes: tuple[str, ...]
    trace: CalcTrace
    # B.18, for 0.2 < λ_LT <= 0.4 only: M_c,Rd as typed and M_csm,int,Rd, both N mm
    m_c_rd: float | None = None
    m_c_rd_computed: str | None = None  # how M_c,Rd was computed (8.2.4); None when it was typed
    interpolated_resistance: float | None = None
    # B.6.3.3, for a shape about an axis that is not one of symmetry only
    max_strain: MaxStrainResult | None = None
    decision_path: tuple[DecisionStep, ...] = ()

    @property
    def design_strain_ratio(self) -> float:
        """The ratio B.19 or B.20 used: ε_csm,max/ε_y (B.6.3.3), else ε_csm/ε_y."""
        return self.strain_ratio if self.max_strain is None else self.max_strain.max_ratio

    @property
    def design_resistance(self) -> float:
        """The design CSM bending resistance: M_csm,int,Rd where B.18 applies, else M_csm,c,Rd."""
        if self.interpolated_resistance is not None:
            return self.interpolated_resistance
        return self.resistance


def _decision_path(
    data: BendingInput,
    formula: BendingFormula,
    ratio: float,
    alpha: float,
    max_strain: MaxStrainResult | None,
    m_csm_c_rd: float,
) -> tuple[DecisionStep, ...]:
    """The questions behind a bending result, from the branches the engine took. B.6.3.3 ran
    (`max_strain` is set) exactly where the bending axis is not an axis of symmetry."""
    symmetric = max_strain is None
    lam = data.lambda_lt
    axis = "" if data.axis is None else f" ({data.axis.value} axis)"
    steps = [decision_step(data.deformation)]
    if data.section_type is SectionType.CHS:
        steps.append(
            DecisionStep(
                "Is the bending axis an axis of symmetry of the section?",
                "Yes: a tube is symmetric about every axis, so B.6.3.2 applies",
                "B.6.3.2",
                code("B.6.3.2(1)"),
            )
        )
    else:
        decided = (
            "by the shape of the section"
            if data.symmetric_about_axis is None
            else "as you set it or as detected from the drawing"
        )
        steps.append(
            DecisionStep(
                f"Is the bending axis an axis of symmetry of the section?{axis}",
                (
                    f"Yes, {decided}: B.6.3.2"
                    if symmetric
                    else f"No, {decided}: one side reaches its limit first, so B.6.3.3 checks "
                    "the more strained fibre"
                ),
                "B.6.3.2" if symmetric else "B.6.3.3",
                code("B.6.3.2(1)" if symmetric else "B.6.3.3(1)"),
            )
        )
    if interpolates(lam):
        steps.append(
            DecisionStep(
                f"Is the beam braced against twisting? λ_LT = {lam:g}",
                "Partly: 0.2 < λ_LT ≤ 0.4, so the gain is reduced by interpolating towards the "
                "ordinary resistance M_c,Rd",
                "B.6.3.1(2), B.18",
                code("B.6.3.1(2), Formula (B.18)"),
            )
        )
    else:
        steps.append(
            DecisionStep(
                f"Is the beam braced against twisting? λ_LT = {lam:g}",
                "Yes: λ_LT ≤ 0.2, so the full CSM resistance applies (B.19 or B.20)",
                "B.6.3.1(1)",
                code("B.6.3.1(1)"),
            )
        )
    if max_strain is not None:
        governs = (
            "the tension fibre"
            if max_strain.tension_ratio > max_strain.compression_ratio
            else "the compression fibre"
        )
        steps.append(
            DecisionStep(
                "Which fibre reaches the larger strain? "
                f"compression ε_csm/ε_y = {max_strain.compression_ratio:.3g}, tension "
                f"ε_csm,t/ε_y = {max_strain.tension_ratio:.3g}",
                f"{governs.capitalize()}: ε_csm,max/ε_y = {max_strain.max_ratio:.3g} replaces "
                "ε_csm/ε_y in the formula",
                "B.6.3.3(1)",
                code("B.6.3.3(1)"),
            )
        )
        steps.append(
            DecisionStep(
                "Does the section go beyond yield at the elastic neutral axis? "
                f"ε_csm,max/ε_y = {max_strain.elastic_tension_ratio:.3g} "
                f"(compression side {max_strain.compression_ratio:.3g})",
                (
                    f"Yes: the design neutral axis is found again ({max_strain.method.value} "
                    "method) and ε_csm,t follows from it"
                    if max_strain.recalculated
                    else "No: the elastic neutral axis stands"
                ),
                "B.6.3.3(2), B.6.3.3(3)",
                code("B.6.3.3(2) and (3)"),
            )
        )
    stocky = formula is BendingFormula.B20
    steps.append(
        DecisionStep(
            f"Slender or stocky? {'ε_csm,max' if max_strain is not None else 'ε_csm'}/ε_y = "
            f"{ratio:.3g}",
            (
                "Stocky (1 or more): strain hardening and the plastic reserve count, with the "
                f"parameter α = {alpha:g} of Table B.2"
                if stocky
                else "Slender (below 1): it buckles before it yields, so the resistance stays "
                "below the elastic moment (W_pl and α are not used)"
            ),
            formula.value,
            code("B.6.3.2(1), Formulae (B.19) and (B.20)"),
        )
    )
    if interpolates(lam):
        steps.append(
            DecisionStep(
                "Is the CSM moment above the ordinary resistance? "
                f"M_csm,c,Rd = {m_csm_c_rd:.6g} N mm against M_c,Rd = {data.m_c_rd:.6g} N mm",
                "Yes: B.18 interpolates between them",
                "B.6.3.1(2), B.18",
                code("B.6.3.1(2)"),
            )
        )
    return tuple(steps)


def _aspect_text(row: BendingParameterRow) -> str:
    return "" if row.aspect_ratio in ("Any", "-") else f", {row.aspect_ratio}"


class CSMBending:
    """B.19, B.20 and Table B.2, built on a :class:`CSMBilinearModel` and a B.5.1 result."""

    def __init__(self, data: BendingInput) -> None:
        self._data = data

    def calculate(self) -> BendingResult:
        data, model = self._data, self._data.model
        check_scope(data.section_type, data.axis, data.lambda_lt)
        require_neutral_axis(
            data.section_type, data.axis, data.neutral_axis, data.symmetric_about_axis
        )
        require_m_c_rd(data.lambda_lt, data.m_c_rd)
        data.deformation.require_allowed()  # NotApplicableError beyond the B.5 slenderness limit
        ratio_csm = data.deformation.strain_ratio
        assert ratio_csm is not None  # guaranteed by require_allowed
        ratio = ratio_csm  # ε_csm/ε_y, or ε_csm,max/ε_y once B.6.3.3 has run

        fy, e = model.material.fy, model.material.elastic_modulus
        e_sh = model.strain_hardening_modulus
        dimless = units.DIMENSIONLESS
        moment_unit = r"\,\mathrm{N\,mm}"

        trace = CalcTrace(model.trace.steps)
        for earlier in data.deformation.trace:
            trace.add(earlier)

        def step(
            symbol: str,
            description: str,
            formula_text: str,
            substituted: str,
            value: float,
            unit: str,
            latex: str,
            source: Source,
            clause: str = _CLAUSE,
        ) -> None:
            trace.add(
                CalcStep(
                    symbol,
                    description,
                    clause,
                    formula_text,
                    substituted,
                    value,
                    unit,
                    latex,
                    source,
                )
            )

        b18 = interpolates(data.lambda_lt)
        if b18:
            step(
                "λ_LT",
                "relative slenderness for lateral-torsional buckling (your input): between 0.2 "
                "and 0.4, B.19 or B.20 give M_csm,c,Rd and Formula B.18 interpolates",
                "0.2 < λ_LT ≤ 0.4: B.19 or B.20, then B.18",
                f"{LAMBDA_LT_DIRECT:g} < {data.lambda_lt:g} ≤ {LAMBDA_LT_LIMIT:g}",
                data.lambda_lt,
                dimless,
                tex(
                    r"0.2 \lt \bar{\lambda}_{LT} = <l> \le 0.4 \;\Rightarrow\; "
                    r"\text{Formula B.19 or B.20, then B.18}",
                    l=data.lambda_lt,
                ),
                # typed (member design, outside Annex B); B.6.3.1(2) sets the 0.2 to 0.4 range
                user_input("Entered by the user (member design); B.6.3.1(2) for 0.2 < λ_LT ≤ 0.4"),
                clause=_GATE_CLAUSE,
            )
        else:
            step(
                "λ_LT",
                "relative slenderness for lateral-torsional buckling (your input): B.19 and B.20 "
                "apply for λ_LT ≤ 0.2",
                "λ_LT ≤ 0.2: B.19 or B.20",
                f"{data.lambda_lt:g} ≤ {LAMBDA_LT_DIRECT:g}",
                data.lambda_lt,
                dimless,
                tex(
                    r"\bar{\lambda}_{LT} = <l> \le 0.2 \;\Rightarrow\; "
                    r"\text{Formulas B.19 or B.20}",
                    l=data.lambda_lt,
                ),
                # the value is typed (member design, outside Annex B); B.6.3.1(1) is the 0.2 gate
                user_input("Entered by the user (member design); B.6.3.1(1) applies λ_LT ≤ 0.2"),
                clause=_GATE_CLAUSE,
            )

        max_strain = None
        if data.neutral_axis is not None and requires_max_strain(
            data.section_type, data.axis, data.symmetric_about_axis
        ):
            max_strain = self._max_strain(step, data.neutral_axis, ratio_csm)
            ratio = max_strain.max_ratio
        unsymmetric = max_strain is not None

        def step_max(
            symbol: str,
            description: str,
            formula_text: str,
            substituted: str,
            value: float,
            unit: str,
            latex: str,
            source: Source,
        ) -> None:
            """A step of B.19 or B.20: ε_csm is ε_csm,max in an unsymmetric section (B.6.3.3(1))."""

            def named(text: str) -> str:
                if not unsymmetric:
                    return text
                text = text.replace("ε_csm", "ε_csm,max")
                return text.replace(r"\varepsilon_{csm}", r"\varepsilon_{csm,max}")

            step(
                symbol,
                named(description),
                named(formula_text),
                substituted,
                value,
                unit,
                named(latex),
                Source(
                    source.kind,
                    f"{source.citation}; ε_csm,max in place of ε_csm, B.6.3.3(1)"
                    if unsymmetric
                    else source.citation,
                ),
            )

        row = table_b2_row(data.section_type, data.axis, data.h_over_b, data.legs_equal)
        axis_text = "any axis" if row.axis == "any" else f"{row.axis} axis"
        step(
            "α",
            f"CSM bending parameter, Table B.2: {row.section.lower()}, {axis_text}"
            + _aspect_text(row)
            + (" (used by Formula B.20 only)" if formula_for(ratio) is BendingFormula.B19 else ""),
            "Table B.2",
            f"{row.section}, {axis_text}{_aspect_text(row)}: α = {row.alpha:g}",
            row.alpha,
            dimless,
            tex(r"\alpha = <a> \quad \text{(Table B.2)}", a=row.alpha),
            code("B.6.3.2(1), Table B.2"),
        )

        elastic_moment = data.w_el * fy / data.gamma_m0
        plastic_moment = data.w_pl * fy / data.gamma_m0
        step(
            "M_el",
            "elastic moment W_el f_y / γM0: what Formula B.19 gives at ε_csm/ε_y = 1.0 "
            "(reference line on the chart)",
            "W_el f_y / γ_M0",
            f"{data.w_el:g} × {fy:g} / {data.gamma_m0:g}",
            elastic_moment,
            units.MOMENT,
            tex(
                r"M_{el} = \frac{W_{el}\,f_y}{\gamma_{M0}} = \frac{<w> \times <fy>}{<g>} = <v>"
                + moment_unit,
                w=data.w_el,
                fy=fy,
                g=data.gamma_m0,
                v=elastic_moment,
            ),
            code(
                "B.6.3.2(1), Formula (B.19) at ε_csm/ε_y = 1.0; the same value as 8.2.4(1) "
                "Formula (8.8) for Class 3 (W_el f_y / γ_M0)"
            ),
        )
        step(
            "M_pl",
            "plastic moment W_pl f_y / γM0: the factor in front of the bracket of Formula B.20 "
            "(reference line on the chart)",
            "W_pl f_y / γ_M0",
            f"{data.w_pl:g} × {fy:g} / {data.gamma_m0:g}",
            plastic_moment,
            units.MOMENT,
            tex(
                r"M_{pl} = \frac{W_{pl}\,f_y}{\gamma_{M0}} = \frac{<w> \times <fy>}{<g>} = <v>"
                + moment_unit,
                w=data.w_pl,
                fy=fy,
                g=data.gamma_m0,
                v=plastic_moment,
            ),
            code(
                "B.6.3.2(1), Formula (B.20), the factor W_pl f_y / γ_M0; the same value as "
                "8.2.4(1) Formula (8.8) for Class 1 or 2"
            ),
        )

        formula = formula_for(ratio)
        b19 = formula is BendingFormula.B19
        step_max(
            "ε_csm/ε_y vs 1",
            "which formula applies: B.19 below 1.0, B.20 from 1.0",
            "ε_csm/ε_y < 1.0: B.19;  ε_csm/ε_y ≥ 1.0: B.20",
            f"{ratio:.6g} {'<' if b19 else '≥'} 1.0, so {formula.value}",
            ratio,
            dimless,
            tex(
                r"\frac{\varepsilon_{csm}}{\varepsilon_y} = <r> "
                + (r"\lt" if b19 else r"\ge")
                + r" 1.0 \;\Rightarrow\; \text{Formula <f>}",
                r=ratio,
                f=formula.value,
            ),
            code("B.6.3.2(1), Formulae (B.19) and (B.20)"),
        )

        resistance = moment_at(model, ratio, data.w_el, data.w_pl, row.alpha, data.gamma_m0)
        if b19:
            step_max(
                "M_csm,c,Rd",
                "CSM design bending moment resistance (Formula B.19)",
                "(ε_csm / ε_y) W_el f_y / γ_M0",
                f"{ratio:.6g} × {data.w_el:g} × {fy:g} / {data.gamma_m0:g}",
                resistance,
                units.MOMENT,
                tex(
                    r"M_{csm,c,Rd} = \frac{\varepsilon_{csm}}{\varepsilon_y}"
                    r"\frac{W_{el}\,f_y}{\gamma_{M0}} = <r> \times "
                    r"\frac{<w> \times <fy>}{<g>} = <v>" + moment_unit,
                    r=ratio,
                    w=data.w_el,
                    fy=fy,
                    g=data.gamma_m0,
                    v=resistance,
                ),
                code("B.6.3.2(1), Formula (B.19)"),
            )
        else:
            e_sh_over_e = e_sh / e
            shape = data.w_el / data.w_pl
            step_max(
                "M_csm,c,Rd",
                "CSM design bending moment resistance (Formula B.20)",
                "(W_pl f_y / γ_M0) [1 + (E_sh/E)(W_el/W_pl)(ε_csm/ε_y − 1) "
                "− (1 − W_el/W_pl)(ε_csm/ε_y)^−α]",
                f"({data.w_pl:g} × {fy:g} / {data.gamma_m0:g}) "
                f"[1 + {e_sh_over_e:.6g} × {shape:.6g} × ({ratio:.6g} − 1) "
                f"− (1 − {shape:.6g}) / {ratio:.6g}^{row.alpha:g}]",
                resistance,
                units.MOMENT,
                tex(
                    r"M_{csm,c,Rd} = \frac{W_{pl}\,f_y}{\gamma_{M0}}\left[1 + "
                    r"\frac{E_{sh}}{E}\frac{W_{el}}{W_{pl}}"
                    r"\left(\frac{\varepsilon_{csm}}{\varepsilon_y} - 1\right) - "
                    r"\left(1 - \frac{W_{el}}{W_{pl}}\right)"
                    r"\left(\frac{\varepsilon_{csm}}{\varepsilon_y}\right)^{-\alpha}\right]"
                    r" = <pl> \left[1 + <sh> \times <wr> \times (<r> - 1) - "
                    r"(1 - <wr>) \times <r>^{-<a>}\right] = <v>" + moment_unit,
                    pl=plastic_moment,
                    sh=e_sh_over_e,
                    wr=shape,
                    r=ratio,
                    a=row.alpha,
                    v=resistance,
                ),
                code("B.6.3.2(1), Formula (B.20)"),
            )

        interpolated = None
        if b18:
            interpolated = self._b18(step, resistance)

        notes = [MEMBER_NOTE]
        if b18:
            notes.insert(
                0,
                f"λ_LT = {data.lambda_lt:g} lies between 0.2 and 0.4, so the design resistance is "
                "M_csm,int,Rd of Formula B.18, between M_csm,c,Rd (B.19 or B.20) and M_c,Rd of "
                "8.2.4. The Stage draws the cross-section at its strain limit, M_csm,c,Rd.",
            )
        if max_strain is not None:
            notes.insert(0, self._max_strain_note(max_strain))
        if b19:
            notes.insert(
                0,
                "ε_csm/ε_y is below 1.0, so Formula B.19 applies: the section buckles before it "
                "yields, W_pl and α are not used, and the resistance stays below W_el f_y / γM0.",
            )
        # The Stage slider runs over ε_csm at the compression fibre. For B.6.3.3 each frame's
        # resistance is read at the same ratio ε_csm,max/ε_csm as the limit, so the last frame is
        # the resistance (an illustration: the design axis moves with the strain).
        scale = ratio / ratio_csm
        frames = bending_frames(
            model,
            ratio_csm,
            lambda r: moment_at(model, r * scale, data.w_el, data.w_pl, row.alpha, data.gamma_m0),
            plastic_moment,
            data.profile,
        )
        if frames.fallback:
            notes.append(frames.fallback)
        decision_path = _decision_path(data, formula, ratio, row.alpha, max_strain, resistance)
        return BendingResult(
            strain_ratio=ratio_csm,
            formula=formula,
            alpha=row.alpha,
            alpha_row=row,
            elastic_moment=elastic_moment,
            plastic_moment=plastic_moment,
            resistance=resistance,
            above_elastic=resistance / elastic_moment - 1,
            above_plastic=resistance / plastic_moment - 1,
            frames=frames,
            notes=tuple(notes),
            trace=trace,
            m_c_rd=data.m_c_rd if b18 else None,
            m_c_rd_computed=data.m_c_rd_computed if b18 else None,
            interpolated_resistance=interpolated,
            max_strain=max_strain,
            decision_path=decision_path,
        )

    @staticmethod
    def _max_strain_note(m: MaxStrainResult) -> str:
        where = (
            f"the design neutral axis ({m.method.value}) at z = {m.design_axis:.4g} mm"
            if m.recalculated
            else "the elastic neutral axis"
        )
        return (
            f"B.6.3.3: ε_csm,max/ε_y = {m.max_ratio:.4g} (ε_csm/ε_y = {m.compression_ratio:.4g}, "
            f"outer-fibre tensile strain ε_csm,t/ε_y = {m.tension_ratio:.4g} from {where}); "
            "B.19 or B.20 use ε_csm,max with the W_el for the fibre that yields first (typed, or "
            "from the section properties as the working says). "
            "The Stage draws the strain at the compression fibre; its frames are read at the "
            "same ratio ε_csm,max/ε_csm as the limit."
        )

    def _max_strain(
        self, step: Callable[..., None], na: NeutralAxisInput, ratio_csm: float
    ) -> MaxStrainResult:
        """B.6.3.3(1) to (3): ε_csm,t, ε_csm,max and, if ε_csm,max > ε_y, the design axis."""
        data = self._data
        dimless, mm = units.DIMENSIONLESS, units.LENGTH
        clause = _MAX_CLAUSE
        linear = Source(
            SourceKind.DERIVED,
            "Linear strain distribution about the neutral axis (plane sections), the assumption "
            "of EN 1993-1-4:2025, B.6.3.3(3): ε_csm,t = ε_csm d_t / d_c",
        )
        typed = user_input("Entered by the user; position along the bending direction, B.6.3.3(3)")

        from_section = data.w_el_from_section
        step(
            "W_el",
            "elastic section modulus relative to the fibre that yields first ("
            + ("from the section properties" if from_section else "your input")
            + ", B.6.3.3(1))",
            "W_el relative to the fibre that yields first",
            f"{data.w_el:g}",
            data.w_el,
            "mm³",
            tex(r"W_{el} = <w>\,\mathrm{mm^3}", w=data.w_el),
            Source(SourceKind.DERIVED, from_section)
            if from_section
            else user_input(
                "Entered by the user: W_el relative to the fibre that yields first, B.6.3.3(1)"
            ),
            clause=clause,
        )
        step(
            "h_b",
            "distance between the extreme tension fibre and the extreme compression fibre, along "
            "the direction of bending (your input)",
            "h_b",
            f"{na.depth:g}",
            na.depth,
            mm,
            tex(r"h_b = <v>\,\mathrm{mm}", v=na.depth),
            typed,
            clause=clause,
        )

        def distances(z: float, label: str) -> tuple[float, float]:
            d_t, d_c = z, na.depth - z
            step(
                f"d_c (outer fibre) [{label}]",
                f"distance from the {label} neutral axis to the extreme compression fibre",
                "h_b − z",
                f"{na.depth:g} − {z:g}",
                d_c,
                mm,
                tex(r"d_c = h_b - z = <h> - <z> = <v>\,\mathrm{mm}", h=na.depth, z=z, v=d_c),
                linear,
                clause=clause,
            )
            step(
                f"d_t (outer fibre) [{label}]",
                f"distance from the {label} neutral axis to the extreme tension fibre",
                "z",
                f"{z:g}",
                d_t,
                mm,
                tex(r"d_t = z = <v>\,\mathrm{mm}", v=d_t),
                linear,
                clause=clause,
            )
            return d_c, d_t

        def tension_strain(z: float, label: str) -> float:
            d_c, d_t = distances(z, label)
            value = ratio_csm * d_t / d_c
            step(
                f"ε_csm,t (outer fibre) [{label}]",
                f"outer-fibre tensile strain as a multiple of ε_y, linear strain distribution "
                f"about the {label} neutral axis",
                "(ε_csm/ε_y) d_t / d_c",
                f"{ratio_csm:.6g} × {d_t:g} / {d_c:g}",
                value,
                dimless,
                tex(
                    r"\frac{\varepsilon_{csm,t}}{\varepsilon_y} = "
                    r"\frac{\varepsilon_{csm}}{\varepsilon_y}\frac{d_t}{d_c} = "
                    r"<r> \times \frac{<t>}{<c>} = <v>",
                    r=ratio_csm,
                    t=d_t,
                    c=d_c,
                    v=value,
                ),
                linear,
                clause=clause,
            )
            return value

        def maximum(tension: float, label: str) -> float:
            value = max(ratio_csm, tension)
            step(
                f"ε_csm,max [{label}]",
                f"maximum design strain of the cross-section, the larger of ε_csm and ε_csm,t "
                f"({label} neutral axis), as a multiple of ε_y",
                "max(ε_csm/ε_y, ε_csm,t/ε_y)",
                f"max({ratio_csm:.6g}, {tension:.6g})",
                value,
                dimless,
                tex(
                    r"\frac{\varepsilon_{csm,max}}{\varepsilon_y} = "
                    r"\max\left(<c>, <t>\right) = <v>",
                    c=ratio_csm,
                    t=tension,
                    v=value,
                ),
                code("B.6.3.3(2)"),
                clause=clause,
            )
            return value

        step(
            "z_el",
            "position of the elastic neutral axis, from the extreme tension fibre (your input)",
            "z_el",
            f"{na.elastic_axis:g}",
            na.elastic_axis,
            mm,
            tex(r"z_{el} = <v>\,\mathrm{mm}", v=na.elastic_axis),
            typed,
            clause=clause,
        )
        elastic_tension = tension_strain(na.elastic_axis, "elastic")
        elastic_max = maximum(elastic_tension, "elastic")

        recalculated = elastic_max > 1.0
        step(
            "ε_csm,max vs ε_y",
            "whether the design neutral axis must be recalculated: only if ε_csm,max > ε_y",
            "ε_csm,max ≤ ε_y: ε_csm,t is not recalculated",
            f"{elastic_max:.6g} {'>' if recalculated else '≤'} 1.0",
            elastic_max,
            dimless,
            tex(
                r"\frac{\varepsilon_{csm,max}}{\varepsilon_y} = <r> "
                + (r"\gt" if recalculated else r"\le")
                + r" 1.0 \;\Rightarrow\; \text{<t>}",
                r=elastic_max,
                t="design axis recalculated" if recalculated else "ε_csm,t kept",
            ),
            code("B.6.3.3(3)"),
            clause=clause,
        )
        if not recalculated:
            return MaxStrainResult(
                na.method,
                na.depth,
                na.elastic_axis,
                na.plastic_axis,
                ratio_csm,
                elastic_tension,
                False,
                na.elastic_axis,
                elastic_tension,
                elastic_max,
            )

        if na.method is DesignAxisMethod.MIDWAY:
            assert na.plastic_axis is not None  # NeutralAxisInput checked it
            step(
                "z_pl",
                "position of the plastic neutral axis, from the extreme tension fibre (your input)",
                "z_pl",
                f"{na.plastic_axis:g}",
                na.plastic_axis,
                mm,
                tex(r"z_{pl} = <v>\,\mathrm{mm}", v=na.plastic_axis),
                typed,
                clause=clause,
            )
            z_design = (na.elastic_axis + na.plastic_axis) / 2
            step(
                "z_d",
                "design neutral axis at the mid-distance between the elastic and plastic axes "
                "(the approximation of B.6.3.3(3))",
                "(z_el + z_pl) / 2",
                f"({na.elastic_axis:g} + {na.plastic_axis:g}) / 2",
                z_design,
                mm,
                tex(
                    r"z_d = \frac{z_{el} + z_{pl}}{2} = \frac{<e> + <p>}{2} = <v>\,\mathrm{mm}",
                    e=na.elastic_axis,
                    p=na.plastic_axis,
                    v=z_design,
                ),
                code("B.6.3.3(3)"),
                clause=clause,
            )
        else:
            z_design = self._equilibrium_axis(na, ratio_csm)
            step(
                "z_d",
                "design neutral axis from cross-section equilibrium ∫σ dA = 0, the extreme "
                "compression fibre at ε_csm and σ from the B.4 curve",
                "∫σ dA = 0",
                f"ε_csm/ε_y = {ratio_csm:.6g}, h_b = {na.depth:g}",
                z_design,
                mm,
                tex(r"\int \sigma\,dA = 0 \;\Rightarrow\; z_d = <v>\,\mathrm{mm}", v=z_design),
                Source(SourceKind.TEXTBOOK, EQUILIBRIUM_CITATION),
                clause=clause,
            )
        design_tension = tension_strain(z_design, "design")
        design_max = maximum(design_tension, "design")
        return MaxStrainResult(
            na.method,
            na.depth,
            na.elastic_axis,
            na.plastic_axis,
            ratio_csm,
            elastic_tension,
            True,
            z_design,
            design_tension,
            design_max,
        )

    def _equilibrium_axis(self, na: NeutralAxisInput, ratio_csm: float) -> float:
        """z of the axis with ∫σ dA = 0 from the extreme tension fibre, on the section outline."""
        data = self._data
        if data.section_type is SectionType.ANGLE:
            raise NotBuiltYetError(
                "B.6.3.3 by equilibrium for an angle is not built: its axes are the principal "
                "axes u-v, which are tilted to the legs, and the section outline here is not "
                "rotated to them. Choose the midway method and type the neutral-axis positions "
                "along the principal axis."
            )
        profile = data.profile
        if profile is None:
            raise InvalidSectionError(
                "The equilibrium method of B.6.3.3(3) needs the outline of the section: use a "
                "section template or a custom section. Or choose the midway method and type "
                "the plastic neutral axis."
            )
        extent = profile.high - profile.low
        if abs(na.depth - extent) > 0.005 * extent:
            raise InvalidSectionError(
                f"The section depth you gave ({na.depth:g} mm) is not the depth of the section "
                f"outline along the bending direction ({extent:.4g} mm): the equilibrium "
                "method works on the outline, so the two must agree."
            )
        return equilibrium_axis(model=data.model, profile=profile, ratio=ratio_csm) - profile.low

    def _b18(self, step: Callable[..., None], m_csm_c_rd: float) -> float:
        """B.6.3.1(2): M_c,Rd, the comparison with M_csm,c,Rd and Formula B.18, in N mm."""
        data = self._data
        m_c_rd = data.m_c_rd
        assert m_c_rd is not None  # require_m_c_rd ran first
        moment_unit = r"\,\mathrm{N\,mm}"
        if data.m_c_rd_computed is None:
            step(
                "M_c,Rd",
                "bending resistance of the cross-section from 8.2.4 (your input; outside Annex B)",
                "M_c,Rd (8.2.4)",
                f"{m_c_rd:g}",
                m_c_rd,
                units.MOMENT,
                tex(r"M_{c,Rd} = <v>" + moment_unit, v=m_c_rd),
                user_input(
                    "Entered by the user: the 8.2.4 resistance that B.6.3.1(2) compares with"
                ),
                clause=_GATE_CLAUSE,
            )
        else:
            step(
                "M_c,Rd",
                "bending resistance of the cross-section from 8.2.4, computed from the section "
                f"({data.m_c_rd_computed}); the working is above",
                "M_c,Rd (8.2.4, computed)",
                f"{m_c_rd:g}",
                m_c_rd,
                units.MOMENT,
                tex(r"M_{c,Rd} = <v>" + moment_unit, v=m_c_rd),
                Source(
                    SourceKind.DERIVED,
                    "Computed by 8.2.4, Formula (8.8), from the classification of 7.5 and the "
                    "effective widths of 8.2.2; every step above cites its clause",
                ),
                clause=_GATE_CLAUSE,
            )
        greater = m_csm_c_rd > m_c_rd
        step(
            "M_csm,c,Rd vs M_c,Rd",
            "B.18 is used only when M_csm,c,Rd is greater than M_c,Rd",
            "M_csm,c,Rd > M_c,Rd: Formula B.18",
            f"{m_csm_c_rd:.6g} {'>' if greater else '≤'} {m_c_rd:.6g}",
            m_csm_c_rd / m_c_rd,
            units.DIMENSIONLESS,
            tex(
                r"M_{csm,c,Rd} = <a> " + (r"\gt" if greater else r"\le") + r" M_{c,Rd} = <b>",
                a=m_csm_c_rd,
                b=m_c_rd,
            ),
            code("B.6.3.1(2)"),
            clause=_GATE_CLAUSE,
        )
        if not greater:
            raise NotApplicableError(
                f"B.6.3.1(2): M_csm,c,Rd = {m_csm_c_rd / 1e6:.4g} kN m is not greater than "
                f"M_c,Rd = {m_c_rd / 1e6:.4g} kN m, so Formula B.18 does not apply and the CSM "
                "gives no bending resistance here; use M_c,Rd of 8.2.4."
            )
        value = moment_b18(m_csm_c_rd, m_c_rd, data.lambda_lt)
        step(
            "M_csm,int,Rd",
            "interpolated CSM design bending moment resistance (Formula B.18)",
            "M_c,Rd + (M_csm,c,Rd − M_c,Rd)(0.4 − λ_LT) / 0.2",
            f"{m_c_rd:.6g} + ({m_csm_c_rd:.6g} − {m_c_rd:.6g}) × (0.4 − {data.lambda_lt:g}) / 0.2",
            value,
            units.MOMENT,
            tex(
                r"M_{csm,int,Rd} = M_{c,Rd} + \left(M_{csm,c,Rd} - M_{c,Rd}\right)"
                r"\frac{0.4 - \bar{\lambda}_{LT}}{0.2} = <c> + (<m> - <c>) \times "
                r"\frac{0.4 - <l>}{0.2} = <v>" + moment_unit,
                c=m_c_rd,
                m=m_csm_c_rd,
                l=data.lambda_lt,
                v=value,
            ),
            code("B.6.3.1(2), Formula (B.18)"),
            clause=_GATE_CLAUSE,
        )
        return value
