"""B.1 to B.3: where Annex B applies (B.2) and what its resistances replace (B.3).

B.2 applies Annex B to I-sections, channels, T-sections, angles and rectangular and circular hollow
sections that satisfy (a) the relative cross-section slenderness limits of B.5 and (b) the relative
member slenderness limits of 8.3.2.1(3) and 8.3.3.1(3). Each check here has a status:

- satisfied: the value is known and inside the limit;
- not satisfied: the value is known and outside it (Annex B does not apply, with the reason);
- not checked: a value the check needs has not been given. This is a status, not a refusal.

The member slenderness λ̄ of each buckling axis comes from member design (N_cr), outside Annex B, so
it is a typed input. The limit λ̄0 is Table 8.3 of the same standard (a lookup in
data/member_slenderness.json), by member type, axis and steel family. The member type is a typed
choice with no default.

Reading of a cross-reference: B.2 cites "8.3.3.1(3)" for lateral-torsional buckling, but the printed
clause is 8.3.3(3): "Lateral torsional buckling effects may be ignored and only cross sectional
checks apply when the relative slenderness λ̄_LT ≤ 0,4" (plan.md section 8). The checks name the
printed clause and say so.
"""

import math
from dataclasses import dataclass, field
from enum import Enum

from stainless_csm.core import units
from stainless_csm.core.enums import SectionType, StainlessFamily
from stainless_csm.core.errors import InvalidSectionError
from stainless_csm.core.trace import CalcStep, Source, code
from stainless_csm.csm.bending import LAMBDA_LT_LIMIT, BendingAxis
from stainless_csm.csm.deformation_capacity import LIMITS, DeformationResult, SectionFamily, Zone
from stainless_csm.data.repository import member_limit_rows
from stainless_csm.sections.detect import DetectedSection

LTB_CLAUSE = "8.3.3(3)"
LTB_CLAUSE_CITED = "8.3.3(3) (B.2 cites it as 8.3.3.1(3))"
MEMBER_CLAUSE = "8.3.2.1(3), Table 8.3"
GIVE_LAMBDA = "give λ̄ (member design, 8.3.2.1)"

ENHANCED_NOTE = (
    "B.3(3): the f_y and f_u you gave are the average enhanced values f_ya and f_ua of the "
    "cold-formed section (5.1.2.3), which Annex B allows in place of f_y and f_u. Annex B does "
    "not check that they were calculated as 5.1.2.3 requires."
)


def computed_note(fya: float, fua: float, extra: tuple[str, ...]) -> list[str]:
    """B.3(3) where f_y and f_u are f_ya and f_ua computed from 5.1.2.3 (working in the trace)."""
    return [
        f"B.3(3): f_y and f_u are replaced by the average enhanced values f_ya = {fya:.1f} N/mm² "
        f"and f_ua = {fua:.1f} N/mm², computed from 5.1.2.3 (Tables 5.3 and 5.4) for the "
        "cold-formed product you described; the working is at the head of the calculation.",
        *extra,
    ]


class ScopeStatus(Enum):
    SATISFIED = "satisfied"
    NOT_SATISFIED = "not satisfied"
    NOT_CHECKED = "not checked"


class MemberType(Enum):
    """The member types of Table 8.3 (the value is the machine key of the data file)."""

    HOT_ROLLED_WELDED_I = "hot_rolled_welded_i"
    COLD_FORMED_RHS = "cold_formed_rhs"
    COLD_FORMED_CHS = "cold_formed_chs"
    HOT_FINISHED_RHS = "hot_finished_rhs"
    HOT_FINISHED_CHS = "hot_finished_chs"
    WELDED_BOX = "welded_box"
    COLD_FORMED_LIPPED_CHANNEL_HAT = "cold_formed_lipped_channel_hat"
    OTHER_OPEN = "other_open"

    @property
    def label(self) -> str:
        return next(r.label for r in member_limit_rows() if r.member_type == self.value)


@dataclass(frozen=True, slots=True)
class ScopeCheck:
    name: str  # plain English: what is checked
    status: ScopeStatus
    reason: str  # why, with the numbers
    clause: str
    case: str | None = None  # the load case it belongs to ("tension", ...); None: the whole check
    step: CalcStep | None = None  # the working, where the check compares two numbers


@dataclass(frozen=True, slots=True)
class ScopeReport:
    checks: tuple[ScopeCheck, ...]
    notes: tuple[str, ...] = field(default=())

    @property
    def status(self) -> ScopeStatus:
        """Not satisfied if any check is; else not checked if any is; else satisfied."""
        statuses = {c.status for c in self.checks}
        if ScopeStatus.NOT_SATISFIED in statuses:
            return ScopeStatus.NOT_SATISFIED
        if ScopeStatus.NOT_CHECKED in statuses or not statuses:
            return ScopeStatus.NOT_CHECKED
        return ScopeStatus.SATISFIED


def _step(
    symbol: str,
    description: str,
    clause: str,
    formula: str,
    text: str,
    value: float,
    source: Source,
) -> CalcStep:
    return CalcStep(
        symbol, description, clause, formula, text, value, units.DIMENSIONLESS, source=source
    )


# --- B.2: the six sections -------------------------------------------------------------------


def check_section_type(
    chosen: SectionType | None,
    detected: DetectedSection | None,
    drawn: bool = False,
    case: str | None = None,
) -> ScopeCheck:
    """B.2: the section is one of the six shapes. `drawn` is true when a custom section was
    typed as nodes and links; `detected` is its detection (None when it could not be drawn)."""
    name, clause = "The section is one of the six shapes of Annex B", "B.2(1)"

    def make(status: ScopeStatus, reason: str) -> ScopeCheck:
        return ScopeCheck(name, status, reason, clause, case)

    if drawn and detected is None:
        return make(
            ScopeStatus.NOT_CHECKED,
            "The nodes and links could not be drawn, so the shape was not detected.",
        )
    if detected is not None and detected.shape is None:
        why = detected.reason or "it matches none of them"
        return make(
            ScopeStatus.NOT_SATISFIED,
            "Outside B.2: your nodes and links are not an I-section, channel, T-section, angle, "
            f"rectangular or circular hollow section. {why}",
        )
    if detected is not None and chosen is not None and detected.shape is not chosen:
        return make(
            ScopeStatus.NOT_SATISFIED,
            f"Outside B.2 as entered: the nodes and links draw a {detected.description}, but the "
            f"section type is {chosen.value}. Correct the one that is wrong.",
        )
    shape = chosen if chosen is not None else None if detected is None else detected.shape
    if shape is None:
        return make(ScopeStatus.NOT_CHECKED, "Give the section type.")
    where = " (detected from the drawing)" if chosen is None else ""
    return make(ScopeStatus.SATISFIED, f"A {shape.value} is one of the six shapes of B.2{where}.")


# --- B.2: the cross-section slenderness limit of B.5 -----------------------------------------


def check_cross_section(
    deformation: DeformationResult | None, case: str, reason_if_none: str | None = None
) -> ScopeCheck:
    """B.2: the relative cross-section slenderness is within the B.5 limit (1.60 for plates, 0.60
    for circular hollow sections)."""
    name, clause = "Cross-section slenderness is within the B.5 limit", "B.2(1), B.5.1"
    if deformation is None:
        return ScopeCheck(
            name,
            ScopeStatus.NOT_CHECKED,
            reason_if_none or "The section slenderness (B.5) has not been calculated.",
            clause,
            case,
        )
    limit = LIMITS[deformation.family].upper
    symbol = "λ_p,cs" if deformation.family is SectionFamily.FLAT_PLATES else "λ_c,cs"
    lam = deformation.slenderness
    ok = deformation.zone is not Zone.NOT_ALLOWED
    step = _step(
        f"{symbol} vs {limit:.2f}",
        "cross-section slenderness against the B.5 limit",
        "B.5.1",
        f"{symbol} ≤ {limit:g}",
        f"{lam:.6g} {'≤' if ok else '>'} {limit:g}",
        lam,
        code("B.2(1) and B.5.1(1)"),
    )
    reason = (
        f"{symbol} = {lam:.3g} is within the limit {limit:g}."
        if ok
        else f"{symbol} = {lam:.3g} is above the limit {limit:g}: the section is too slender for "
        "the CSM (use 8.2, Class 4 effective widths)."
    )
    return ScopeCheck(
        name, ScopeStatus.SATISFIED if ok else ScopeStatus.NOT_SATISFIED, reason, clause, case, step
    )


# --- B.2: the member limits of 8.3.2.1(3) and 8.3.3(3) ----------------------------------------


def check_lateral_torsional(lambda_lt: float | None, case: str | None = None) -> ScopeCheck:
    """λ̄_LT ≤ 0.4: lateral-torsional buckling may be ignored (8.3.3(3))."""
    name = "Lateral-torsional buckling may be ignored (λ̄_LT ≤ 0.4)"
    if lambda_lt is None:
        return ScopeCheck(
            name,
            ScopeStatus.NOT_CHECKED,
            "No bending resistance has been calculated, so there is no λ̄_LT: give it with the "
            "bending inputs.",
            LTB_CLAUSE_CITED,
            case,
        )
    if not math.isfinite(lambda_lt) or lambda_lt < 0:
        raise InvalidSectionError(f"λ_LT must be zero or more, got {lambda_lt!r}.")
    ok = lambda_lt <= LAMBDA_LT_LIMIT
    step = _step(
        "λ_LT vs 0.4",
        "lateral-torsional slenderness against the limit below which buckling is ignored; B.2 "
        "cites this as 8.3.3.1(3), the printed clause is 8.3.3(3)",
        LTB_CLAUSE,
        "λ̄_LT ≤ 0.4",
        f"{lambda_lt:.6g} {'≤' if ok else '>'} {LAMBDA_LT_LIMIT:g}",
        lambda_lt,
        code("8.3.3(3), cited in B.2 as 8.3.3.1(3)"),
    )
    reason = (
        f"λ̄_LT = {lambda_lt:g} is not above {LAMBDA_LT_LIMIT:g}."
        if ok
        else f"λ̄_LT = {lambda_lt:g} is above {LAMBDA_LT_LIMIT:g}: lateral-torsional buckling "
        "cannot be ignored, so B.6.3 does not apply (use 8.3.3 and 8.2.4)."
    )
    return ScopeCheck(
        name,
        ScopeStatus.SATISFIED if ok else ScopeStatus.NOT_SATISFIED,
        reason,
        LTB_CLAUSE_CITED,
        case,
        step,
    )


def limit_slenderness(member_type: MemberType, axis: BendingAxis, family: StainlessFamily) -> float:
    """λ̄0 of Table 8.3 for the member type, buckling axis and steel family."""
    rows = [r for r in member_limit_rows() if r.member_type == member_type.value]
    for row in rows:
        if row.axis in (axis.value, "any"):
            return row.lambda_0[family.value]
    raise InvalidSectionError(f"Table 8.3 has no row for {member_type.label}, {axis.value} axis.")


def check_member(
    member_type: MemberType | None,
    family: StainlessFamily,
    lambda_major: float | None,
    lambda_minor: float | None,
) -> tuple[ScopeCheck, ...]:
    """The flexural-buckling limit of 8.3.2.1(3), one check per buckling axis."""
    checks = []
    for axis, lam in ((BendingAxis.MAJOR, lambda_major), (BendingAxis.MINOR, lambda_minor)):
        name = f"Flexural buckling may be ignored (λ̄ ≤ λ̄0), {axis.value} axis"
        if lam is not None and (not math.isfinite(lam) or lam < 0):
            raise InvalidSectionError(f"λ̄ must be zero or more, got {lam!r}.")
        if member_type is None:
            checks.append(
                ScopeCheck(
                    name,
                    ScopeStatus.NOT_CHECKED,
                    "Give the member type (Table 8.3): it sets λ̄0.",
                    MEMBER_CLAUSE,
                )
            )
            continue
        if lam is None:
            checks.append(
                ScopeCheck(
                    name, ScopeStatus.NOT_CHECKED, f"Not checked: {GIVE_LAMBDA}.", MEMBER_CLAUSE
                )
            )
            continue
        lam0 = limit_slenderness(member_type, axis, family)
        ok = lam <= lam0
        where = f"{member_type.label}, {family.value} steel"
        step = _step(
            f"λ̄ vs λ̄0 [{axis.value}]",
            f"member slenderness about the {axis.value} axis against λ̄0 of Table 8.3 "
            f"({where}); λ̄ is typed (member design)",
            "8.3.2.1(3)",
            "λ̄ ≤ λ̄0",
            f"{lam:.6g} {'≤' if ok else '>'} {lam0:g}",
            lam,
            code("8.3.2.1(3), Table 8.3, as cited by B.2"),
        )
        reason = (
            f"λ̄ = {lam:g} is not above λ̄0 = {lam0:g} ({where})."
            if ok
            else f"λ̄ = {lam:g} is above λ̄0 = {lam0:g} ({where}): flexural buckling cannot be "
            "ignored, so Annex B alone does not cover the member (use 8.3.2)."
        )
        checks.append(
            ScopeCheck(
                name,
                ScopeStatus.SATISFIED if ok else ScopeStatus.NOT_SATISFIED,
                reason,
                MEMBER_CLAUSE,
                None,
                step,
            )
        )
    return tuple(checks)
