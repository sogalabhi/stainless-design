"""B.6.4: CSM combined bending and axial compression: B.6.4.1, rectangular hollow sections
(Formulae B.21 to B.24), B.6.4.2, I-sections (Formulae B.25 to B.27, with B.23 and B.24), and
B.6.4.3, circular hollow sections (Formulae B.28 and B.29). :func:`check_combined` dispatches on
the section type.

Units: N, mm, N/mm². Moments in N mm.

The inputs are the results the engine already has: N_csm,Rd (B.6.2, with the λ_p,cs of the
section in compression) and M_csm,y,Rd, M_csm,z,Rd (B.6.3, the *design* resistances, so B.18
and B.6.3.3 carry through), the area A and the dimensions the area shares need (plan.md section 8
item 3): for a rectangular hollow section the outer width b, outer depth h and wall thickness t;
for an I-section the flange width b and the flange thickness t_f (carried in `b` and `t`; `h` is
not used). N_Ed, M_y,Ed and M_z,Ed are the
design actions, typed, as magnitudes: N_Ed is compression, M_y,Ed and M_z,Ed are not negative.

B.6.4 is the one place where the tool shows "satisfied / not satisfied". It is the Annex B
criterion alone (not member buckling, 8.3) and the working says so.

Readings where the standard is not explicit (plan.md section 8):

- N_csm,c,Rd of B.24 is the same quantity as N_csm,Rd of B.15 and B.16 (item 1).
- The condition λ_p,cs <= 0.60 is read on the cross-section slenderness of the section in
  *compression*, the B.5 result behind N_csm,Rd, because B.6.4.1 names n_csm and N_csm,Rd and no
  bending slenderness. It decides between B.21 to B.23 and B.24 for both axes.
- n_csm >= 1: B.21 and B.22 then give a moment capacity of zero or less (item 9). The result is
  "not satisfied" with the reason, never a negative or zero capacity. B.24 is linear and needs no
  such rule.
- I-sections (B.6.4.2): the same readings of λ_p,cs and N_csm,c,Rd. B.25 prints "<" where B.21
  prints "≤": it is implemented as a cap at M_csm,y,Rd, which gives the same result (item 2).
  "a = (A − 2 b t_f) / A" is read with b the flange width and t_f the flange thickness, and
  assumes two equal flanges (item 3); the caller supplies both. B.26 and B.27 are one criterion
  split at n_csm = a. At n_csm = 1 B.27 gives zero capacity: not satisfied with the reason. In
  B.23 for an I-section α_csm,y = 2 and α_csm,z = 5 n_csm but not below 1 (B.6.4.2(2)).
- Circular hollow sections (B.6.4.3): λ_c,cs is the tube slenderness of B.5.2 (B.10, B.11) of the
  section in compression, the B.5 result behind N_csm,Rd, and N_csm,c,Rd of B.29 is N_csm,Rd. The
  boundary λ_c,cs = 0.27 belongs to B.28 ("≤ 0,27"). M_csm,c,Rd is the design bending resistance
  (B.18 carries through); a tube bends alike about every axis, so there is one resistance and no
  axis. The standard names one moment M_Ed. A tube has no preferred axis, so if M_y,Ed and M_z,Ed
  are given the resultant √(M_y,Ed² + M_z,Ed²) is used: this is NOT printed in Annex B; it follows
  from the rotational symmetry of the tube and the trace says so. B.28 gives zero or negative
  capacity at n_csm ≥ 1: not satisfied with the reason. B.29 is linear and needs no such rule.
"""

import math
from dataclasses import dataclass, replace
from enum import Enum

from stainless_csm.core import units
from stainless_csm.core.decision import DecisionStep
from stainless_csm.core.enums import SectionType
from stainless_csm.core.errors import InvalidSectionError, NotApplicableError
from stainless_csm.core.latex import tex
from stainless_csm.core.trace import (
    CalcStep,
    CalcTrace,
    Source,
    SourceKind,
    code,
    user_input,
)

_CLAUSE = "B.6.4.1"
_CLAUSE_I = "B.6.4.2"
_CLAUSE_C = "B.6.4.3"
CLAUSES = (_CLAUSE, _CLAUSE_I, _CLAUSE_C)

# B.6.4.1(1)-(3): the section slenderness that separates B.21 to B.23 from B.24.
LAMBDA_LIMIT = 0.60
# B.6.4.1(1): a_w and a_f are capped at 0.5.
A_CAP = 0.5
# B.23: α_csm = 1.66 / (1 − 1.13 n_csm²) up to n_csm = 0.8, then 6.
ALPHA_N_LIMIT = 0.8
ALPHA_NUMERATOR = 1.66
ALPHA_DENOMINATOR_COEFFICIENT = 1.13
ALPHA_UPPER = 6.0
# B.6.4.2(2): for an I-section α_csm,y = 2 and α_csm,z = 5 n_csm but α_csm,z >= 1.
ALPHA_Y_I = 2.0
ALPHA_Z_FACTOR_I = 5.0
ALPHA_Z_MIN_I = 1.0

# B.6.4.3(1), (2): the tube slenderness that separates B.28 from B.29, and the exponent of B.28.
LAMBDA_LIMIT_CHS = 0.27
CHS_EXPONENT = 1.7

SCOPE_NOTE = (
    "This is the Annex B criterion alone (B.6.4). Member buckling (8.3), lateral-torsional "
    "buckling and second-order effects are outside Annex B and are not checked."
)
LAMBDA_READING = (
    "The condition λ_p,cs ≤ 0.60 is read on the cross-section slenderness of the section in "
    "compression, the B.5 result behind N_csm,Rd (B.6.4.1 names no bending slenderness)."
)
CHS_LAMBDA_READING = (
    "λ_c,cs is the tube slenderness of B.5.2 (Formulae B.10 and B.11) of the section in "
    "compression, the B.5 result behind N_csm,Rd; N_csm,c,Rd of B.29 is N_csm,Rd."
)
RESULTANT_NOTE = (
    "M_Ed is the resultant √(M_y,Ed² + M_z,Ed²) of the two moments you gave. B.6.4.3 names one "
    "moment M_Ed and Annex B does not print this resultant: it follows from the rotational "
    "symmetry of the tube, which has no preferred axis."
)

OUTSIDE_B64 = (
    "B.6.4 covers the I-section, the rectangular hollow section and the circular hollow section "
    "(B.3(2)). A {shape} under bending and axial force is outside Annex B: use EN 1993-1-1, 8.2.9."
)


class CombinedFormula(Enum):
    """Which criterion of B.6.4.1 was checked."""

    AXIAL = "n_csm ≤ 1"  # no bending moment: only the axial force against N_csm,Rd
    B21 = "B.21"
    B22 = "B.22"
    B23 = "B.23"
    B24 = "B.24"
    B25 = "B.25"  # I-section, bending about y-y
    B26 = "B.26"  # I-section, bending about z-z, n_csm <= a
    B27 = "B.27"  # I-section, bending about z-z, n_csm > a
    B28 = "B.28"  # circular hollow section, λ_c,cs <= 0.27
    B29 = "B.29"  # circular hollow section, λ_c,cs > 0.27


def check_actions(n_ed: float, m_y_ed: float, m_z_ed: float) -> None:
    """The design actions: N_Ed is a compression (a tension is outside B.6.4); moments are
    magnitudes. Run before any component is calculated."""
    for name, value in (("N_Ed", n_ed), ("M_y,Ed", m_y_ed), ("M_z,Ed", m_z_ed)):
        if not math.isfinite(value):
            raise InvalidSectionError(f"{name} must be a number, got {value!r}.")
    if n_ed < 0:
        raise NotApplicableError(
            f"N_Ed = {n_ed:g} N is a tension. B.6.4 covers bending with axial "
            "compression only; give N_Ed as a positive compression force."
        )
    for name, value in (("M_y,Ed", m_y_ed), ("M_z,Ed", m_z_ed)):
        if value < 0:
            raise InvalidSectionError(
                f"{name} must be zero or more (the magnitude of the moment), got {value:g}."
            )


def check_chs_moment(m_ed: float | None, m_y_ed: float, m_z_ed: float) -> None:
    """A circular hollow section takes one moment M_Ed or the pair M_y,Ed and M_z,Ed, never both."""
    if m_ed is None:
        return
    if not math.isfinite(m_ed):
        raise InvalidSectionError(f"M_Ed must be a number, got {m_ed!r}.")
    if m_ed < 0:
        raise InvalidSectionError(f"M_Ed must be zero or more (the magnitude), got {m_ed:g}.")
    if m_y_ed != 0 or m_z_ed != 0:
        raise InvalidSectionError(
            "Give either M_Ed or the pair M_y,Ed and M_z,Ed for a circular hollow section, not "
            "both: a tube has no preferred axis, and the pair is combined as their resultant."
        )


@dataclass(frozen=True, slots=True)
class CombinedInput:
    """The design actions and the resistances of the components (all N, mm, N mm)."""

    section_type: SectionType
    n_ed: float  # N, compression, >= 0
    m_y_ed: float  # N mm, >= 0
    m_z_ed: float  # N mm, >= 0
    n_rd: float  # N_csm,Rd (B.15 or B.16), also N_csm,c,Rd of B.24
    lambda_p_cs: float  # λ_p,cs of the section in compression (B.5.2)
    # M_csm,y,Rd and M_csm,z,Rd: the design resistances; needed only for an axis with a moment
    m_y_rd: float | None
    m_z_rd: float | None
    area: float  # A, mm²
    # RHS: outer width (parallel to y-y); I-section: flange width b (B.6.4.2), mm; unused for a CHS
    b: float = 0.0
    h: float | None = None  # RHS: outer depth (parallel to z-z), mm; unused otherwise
    t: float = 0.0  # RHS: wall thickness; I-section: flange thickness t_f, mm; unused for a CHS
    # Circular hollow section (B.6.4.3): M_csm,c,Rd (the design bending resistance, any axis) and
    # the single moment M_Ed. None: M_Ed is the resultant of m_y_ed and m_z_ed (rotational symmetry)
    m_rd: float | None = None
    m_ed: float | None = None  # N mm, >= 0

    def __post_init__(self) -> None:
        check_actions(self.n_ed, self.m_y_ed, self.m_z_ed)
        chs = self.section_type is SectionType.CHS
        checked = [("N_csm,Rd", self.n_rd), ("A", self.area)]
        if not chs:
            checked += [
                ("b", self.b),
                ("t_f" if self.section_type is SectionType.I_SECTION else "t", self.t),
            ]
        for name, value in checked:
            if not math.isfinite(value) or value <= 0:
                raise InvalidSectionError(f"{name} must be a positive number, got {value!r}.")
        if not math.isfinite(self.lambda_p_cs) or self.lambda_p_cs < 0:
            symbol = "λ_c,cs" if chs else "λ_p,cs"
            raise InvalidSectionError(f"{symbol} must be zero or more, got {self.lambda_p_cs!r}.")
        if chs:
            check_chs_moment(self.m_ed, self.m_y_ed, self.m_z_ed)
            if self.moment_ed > 0 and (
                self.m_rd is None or not math.isfinite(self.m_rd) or self.m_rd <= 0
            ):
                raise InvalidSectionError(
                    "M_csm,c,Rd must be a positive number where M_Ed is not zero, "
                    f"got {self.m_rd!r}."
                )
        elif self.section_type is SectionType.I_SECTION:
            if 2 * self.b * self.t > self.area:
                raise InvalidSectionError(
                    f"The two flanges 2 b t_f = 2 × {self.b:g} × {self.t:g} = "
                    f"{2 * self.b * self.t:g} mm² are larger than the area A = {self.area:g} mm²: "
                    "check b, t_f and A."
                )
        else:
            if self.h is None or not math.isfinite(self.h) or self.h <= 0:
                raise InvalidSectionError(f"h must be a positive number, got {self.h!r}.")
            if 2 * self.t >= min(self.b, self.h):
                raise InvalidSectionError(
                    f"The wall t = {self.t:g} mm is too thick: 2 t must be less than the "
                    f"smaller of b = {self.b:g} mm and h = {self.h:g} mm."
                )
        for name, resistance, moment in (
            ("M_csm,y,Rd", self.m_y_rd, 0.0 if chs else self.m_y_ed),
            ("M_csm,z,Rd", self.m_z_rd, 0.0 if chs else self.m_z_ed),
        ):
            if moment > 0 and (
                resistance is None or not math.isfinite(resistance) or resistance <= 0
            ):
                raise InvalidSectionError(
                    f"{name} must be a positive number where its moment is not zero, "
                    f"got {resistance!r}."
                )

    @property
    def moment_ed(self) -> float:
        """M_Ed of a circular hollow section: the typed value, or the resultant of M_y,Ed and
        M_z,Ed (rotational symmetry)."""
        if self.m_ed is not None:
            return self.m_ed
        return math.hypot(self.m_y_ed, self.m_z_ed)


@dataclass(frozen=True, slots=True)
class InteractionCurves:
    """Points for the interaction charts (B.6.4.1), for the website. Computed from the formulas,
    not from the design point."""

    # (n_csm, M_N,csm,y,Rd / M_csm,y,Rd) from n_csm = 0 to 1, B.21 with the cap; None: no y moment
    y_curve: tuple[tuple[float, float], ...] | None
    z_curve: tuple[tuple[float, float], ...] | None  # the same for B.22
    # (n_csm, α_csm) from 0 to 1 (B.23)
    # (for an I-section: α_csm,z, since α_csm,y is the constant 2)
    alpha_curve: tuple[tuple[float, float], ...]
    # the B.23 contour at this n_csm: (M_y / M_N,y, M_z / M_N,z), only for n_csm < 1
    contour: tuple[tuple[float, float], ...] | None
    # circular hollow section (B.6.4.3): (n_csm, M_N,csm,Rd / M_csm,c,Rd) of B.28, 1 − n^1.7 from
    # n_csm = 0 to 1; and the line of B.29, 1 − n_csm; None for the other sections
    chs_b28: tuple[tuple[float, float], ...] | None = None
    chs_b29: tuple[tuple[float, float], ...] | None = None


@dataclass(frozen=True, slots=True)
class CombinedResult:
    formula: CombinedFormula
    n_csm: float  # N_Ed / N_csm,Rd
    lambda_p_cs: float
    a_w: float | None  # B.21, capped at 0.5; None where unused
    a_f: float | None  # B.22, capped at 0.5; None where unused
    a: float | None  # I-section: a of B.25 to B.27, capped at 0.5; None otherwise
    m_n_y_rd: float | None  # M_N,csm,y,Rd, N mm
    m_n_z_rd: float | None  # M_N,csm,z,Rd, N mm
    alpha: float | None  # α_csm (B.23); I-section: α_csm,y = 2
    alpha_z: float | None  # α_csm,z (B.23): equal to `alpha` for an RHS, max(5 n_csm, 1) for an I
    # the criterion's left-hand side (must be <= 1): M_y,Ed / M_N,y (B.21), M_z,Ed / M_N,z (B.22),
    # the B.23 sum, the B.24 sum, or n_csm (axial only). None when n_csm >= 1 under B.21 to B.23
    criterion: float | None
    satisfied: bool
    reason: str | None  # why it is not satisfied where that is not just "the criterion is above 1"
    curves: InteractionCurves
    notes: tuple[str, ...]
    trace: CalcTrace
    m_ed: float | None = None  # circular hollow section: the M_Ed used (typed or the resultant)
    m_n_rd: float | None = None  # circular hollow section: M_N,csm,Rd of B.28, N mm
    decision_path: tuple[DecisionStep, ...] = ()


def alpha_csm(n_csm: float) -> float:
    """α_csm of B.23: 1.66 / (1 − 1.13 n_csm²) for n_csm <= 0.8, else 6."""
    if n_csm <= ALPHA_N_LIMIT:
        return ALPHA_NUMERATOR / (1 - ALPHA_DENOMINATOR_COEFFICIENT * n_csm**2)
    return ALPHA_UPPER


def moment_ratio(n_csm: float, a: float) -> float:
    """M_N,csm,Rd / M_csm,Rd of B.21 or B.22: (1 − n_csm) / (1 − 0.5 a), capped at 1.

    Needs 0 <= n_csm < 1 and 0 <= a <= 0.5 (so the denominator is at least 0.75).
    """
    return min((1 - n_csm) / (1 - 0.5 * a), 1.0)


def interaction_curve(a: float, points: int = 51) -> tuple[tuple[float, float], ...]:
    """(n_csm, M_N / M_csm) of B.21 or B.22 from n_csm = 0 to 1: flat at 1 up to the kink at
    n_csm = 0.5 a, then falling linearly to 0 at n_csm = 1. `a` is a_w or a_f (already capped)."""
    ns = {i / (points - 1) for i in range(points)} | {0.5 * a}
    return tuple((n, moment_ratio(n, a) if n < 1 else 0.0) for n in sorted(ns))


def biaxial_contour(
    n_csm: float,
    points: int = 41,
    alpha_y: float | None = None,
    alpha_z: float | None = None,
) -> tuple[tuple[float, float], ...]:
    """The B.23 limit at n_csm < 1: (M_y / M_N,y, M_z / M_N,z) where the two terms sum to 1,
    x from 0 to 1. The exponents default to α_csm of the RHS (both equal); an I-section passes
    α_csm,y and α_csm,z."""
    ay = alpha_csm(n_csm) if alpha_y is None else alpha_y
    az = ay if alpha_z is None else alpha_z
    out = []
    for i in range(points):
        x = i / (points - 1)
        out.append((x, max(1 - x**ay, 0.0) ** (1 / az)))
    return tuple(out)


def chs_moment_ratio(n_csm: float) -> float:
    """M_N,csm,Rd / M_csm,c,Rd of B.28: 1 − n_csm^1.7. Needs 0 <= n_csm <= 1."""
    return float(1 - n_csm**CHS_EXPONENT)


def chs_curves(points: int = 51) -> tuple[tuple[tuple[float, float], ...], ...]:
    """The B.28 curve and the B.29 line as (n_csm, M_N / M_csm,c,Rd) from n_csm = 0 to 1."""
    ns = [i / (points - 1) for i in range(points)]
    return (
        tuple((n, chs_moment_ratio(n)) for n in ns),
        tuple((n, 1 - n) for n in ns),
    )


def alpha_z_i_section(n_csm: float) -> float:
    """α_csm,z of B.23 for an I-section (B.6.4.2(2)): 5 n_csm but not less than 1."""
    return max(ALPHA_Z_FACTOR_I * n_csm, ALPHA_Z_MIN_I)


def i_z_moment_ratio(n_csm: float, a: float) -> float:
    """M_N,csm,z,Rd / M_csm,z,Rd of B.26 and B.27: 1 up to n_csm = a, then
    1 − ((n_csm − a) / (1 − a))², reaching 0 at n_csm = 1. Needs 0 <= n_csm <= 1, 0 <= a <= 0.5."""
    if n_csm <= a:
        return 1.0
    return 1 - ((n_csm - a) / (1 - a)) ** 2


def i_z_curve(a: float, points: int = 51) -> tuple[tuple[float, float], ...]:
    """(n_csm, M_N / M_csm) of B.26 and B.27 from n_csm = 0 to 1: flat at 1 up to n_csm = a, then
    the parabola of B.27 falling to 0 at n_csm = 1."""
    ns = {i / (points - 1) for i in range(points)} | {a}
    return tuple((n, i_z_moment_ratio(n, a)) for n in sorted(ns))


def _alpha_curve(points: int = 51) -> tuple[tuple[float, float], ...]:
    ns = {i / (points - 1) for i in range(points)} | {ALPHA_N_LIMIT}
    return tuple((n, alpha_csm(n)) for n in sorted(ns))


def _alpha_z_curve_i(points: int = 51) -> tuple[tuple[float, float], ...]:
    """(n_csm, α_csm,z) of an I-section from 0 to 1: 1 up to n_csm = 0.2, then 5 n_csm."""
    ns = {i / (points - 1) for i in range(points)} | {ALPHA_Z_MIN_I / ALPHA_Z_FACTOR_I}
    return tuple((n, alpha_z_i_section(n)) for n in sorted(ns))


def check_combined(data: CombinedInput) -> CombinedResult:
    """B.6.4 for the section type: B.6.4.1 for a rectangular hollow section, B.6.4.2 for an
    I-section, B.6.4.3 for a circular hollow section.

    Channels, T-sections and angles are outside B.6.4 and raise NotApplicableError.
    """
    require_supported(data.section_type)
    if data.section_type is SectionType.CHS:
        result = _circular(data)
    elif data.section_type is SectionType.I_SECTION:
        result = _i_section(data)
    else:
        result = _rectangular(data)
    return replace(result, decision_path=_decision_path(data, result))


_CLAUSE_OF = {
    SectionType.RHS: _CLAUSE,
    SectionType.I_SECTION: _CLAUSE_I,
    SectionType.CHS: _CLAUSE_C,
}
_ONE_AXIS = {
    CombinedFormula.B21: "One axis (y-y), B.21",
    CombinedFormula.B22: "One axis (z-z), B.22",
    CombinedFormula.B25: "One axis (y-y, the major axis), B.25",
    CombinedFormula.B26: "One axis (z-z, the minor axis), B.26",
    CombinedFormula.B27: "One axis (z-z, the minor axis), B.27",
}


def _decision_path(data: CombinedInput, result: CombinedResult) -> tuple[DecisionStep, ...]:
    """The questions behind a combined-loading result, from the branch the engine took."""
    chs = data.section_type is SectionType.CHS
    clause = _CLAUSE_OF[data.section_type]
    n_csm, lam = result.n_csm, result.lambda_p_cs
    symbol = "λ_c,cs" if chs else "λ_p,cs"
    steps = [
        DecisionStep(
            "Which combined-loading rule fits the shape?",
            f"The {data.section_type.value}: {clause}",
            clause,
            code(f"B.3(2), {clause}"),
        )
    ]
    moment = data.moment_ed > 0 if chs else (data.m_y_ed > 0 or data.m_z_ed > 0)
    if not moment:
        steps.append(
            DecisionStep(
                "Is there a bending moment as well as the axial force?",
                "No: only the axial force is compared with N_csm,Rd (pure compression is B.6.2)",
                "B.6.2, B.15 and B.16",
                code("B.6.2, Formulae (B.15) and (B.16)"),
            )
        )
        return tuple(steps)
    steps.append(
        DecisionStep(
            "Is there a bending moment as well as the axial force?",
            f"Yes: the interaction rule of {clause} applies",
            clause,
            code(f"{clause}(1)"),
        )
    )
    limit = LAMBDA_LIMIT_CHS if chs else LAMBDA_LIMIT
    stocky = lam <= limit
    if chs:
        steps.append(
            DecisionStep(
                f"Is the tube stocky? {symbol} = {lam:.3g} against {limit:g}",
                "Yes: B.28, the moment capacity falls as the axial force rises, as 1 − n_csm^1.7"
                if stocky
                else "No: B.29, the plain linear sum of the axial and moment ratios",
                "B.28" if stocky else "B.29",
                code(f"{clause}, Formulae (B.28) and (B.29)"),
            )
        )
    else:
        steps.append(
            DecisionStep(
                f"Is the section stocky enough for the interaction curves? {symbol} = {lam:.3g} "
                f"against {limit:g}",
                "Yes: the curves of "
                + (
                    "B.21 to B.23"
                    if data.section_type is SectionType.RHS
                    else "B.23 and B.25 to B.27"
                )
                if stocky
                else "No: the linear sum of B.24, each ratio added with no gain",
                "B.21 to B.23"
                if stocky and data.section_type is SectionType.RHS
                else ("B.23, B.25 to B.27" if stocky else "B.24"),
                code(
                    f"{clause}, Formulae (B.21) to (B.27)"
                    if stocky
                    else f"{clause}(3), Formula (B.24)"
                ),
            )
        )
    if not stocky and not chs:
        return tuple(steps)
    if chs and not stocky:
        return tuple(steps)
    reaches = n_csm >= 1
    steps.append(
        DecisionStep(
            f"Does the axial force alone reach N_csm,Rd? n_csm = {n_csm:.3g}",
            "Yes: no moment can be carried, so the criterion is not satisfied"
            if reaches
            else "No: some capacity is left for the moment",
            result.formula.value,
            code(f"{clause}(1)"),
        )
    )
    if reaches or chs:
        return tuple(steps)
    if result.formula is CombinedFormula.B23:
        steps.append(
            DecisionStep(
                "Bending about one axis or two?",
                "Two axes at once: the biaxial criterion B.23, with α_csm from n_csm",
                "B.23",
                code(f"{clause}, Formula (B.23)"),
            )
        )
        return tuple(steps)
    steps.append(
        DecisionStep(
            "Bending about one axis or two?",
            _ONE_AXIS[result.formula],
            result.formula.value,
            code(f"{clause}, Formula ({result.formula.value})"),
        )
    )
    if (
        data.section_type is SectionType.I_SECTION
        and result.a is not None
        and (result.formula in (CombinedFormula.B26, CombinedFormula.B27))
    ):
        low = result.formula is CombinedFormula.B26
        steps.append(
            DecisionStep(
                f"Is n_csm ≤ a? n_csm = {n_csm:.3g}, a = {result.a:.3g}",
                "Yes: B.26, the flange moment capacity is untouched by the axial force"
                if low
                else "No: B.27, the capacity falls as the axial force rises above a",
                result.formula.value,
                code(f"{clause}, Formulae (B.26) and (B.27)"),
            )
        )
    return tuple(steps)


def require_supported(section_type: SectionType) -> None:
    """The scope gate, before any component is calculated."""
    if section_type in (SectionType.RHS, SectionType.I_SECTION, SectionType.CHS):
        return
    raise NotApplicableError(OUTSIDE_B64.format(shape=section_type.value))


class _Run:
    """The parts of B.6.4.1 and B.6.4.2 that are the same: the input steps, the λ_p,cs and n_csm
    steps, the axial-only check, B.24 and the n_csm ≥ 1 rule. `clause` is the clause named in
    each step; `low` the criteria that apply up to λ_p,cs = 0.60; `pair` the two formulae that
    leave no moment capacity at n_csm ≥ 1."""

    def __init__(
        self,
        data: CombinedInput,
        clause: str,
        low: str,
        pair: str,
        alpha_curve: tuple[tuple[float, float], ...],
    ) -> None:
        self.data = data
        self.clause = clause
        self.low = low
        self.pair = pair
        self.alpha_curve = alpha_curve
        self.n_csm = data.n_ed / data.n_rd
        self.lam = data.lambda_p_cs
        self.slender = self.lam > LAMBDA_LIMIT
        self.has_y = data.m_y_ed > 0
        self.has_z = data.m_z_ed > 0
        self.trace = CalcTrace()
        self.notes = [SCOPE_NOTE.replace("(B.6.4)", f"({clause})"), LAMBDA_READING]
        self.curves_y: tuple[tuple[float, float], ...] | None = None
        self.curves_z: tuple[tuple[float, float], ...] | None = None
        self.a_w: float | None = None
        self.a_f: float | None = None
        self.a: float | None = None
        self.m_n_y: float | None = None
        self.m_n_z: float | None = None
        self.alpha: float | None = None
        self.alpha_z: float | None = None
        self.reason: str | None = None

    def step(
        self,
        symbol: str,
        description: str,
        formula: str,
        substituted: str,
        value: float,
        unit: str,
        latex: str,
        source: Source,
    ) -> None:
        self.trace.add(
            CalcStep(
                symbol, description, self.clause, formula, substituted, value, unit, latex, source
            )
        )

    def given(self, symbol: str, description: str, value: float, unit: str, latex: str) -> None:
        self.trace.add(
            CalcStep(
                symbol,
                description,
                "input",
                "input",
                f"{value:g}",
                value,
                unit,
                latex,
                user_input(),
            )
        )

    def preamble(self) -> None:
        data, n_csm, lam, slender = self.data, self.n_csm, self.lam, self.slender
        dimless = units.DIMENSIONLESS
        self.given(
            "N_Ed",
            "design axial compression force",
            data.n_ed,
            units.FORCE,
            tex(r"N_{Ed} = <v>\,\mathrm{N}", v=data.n_ed),
        )
        self.given(
            "M_y,Ed",
            "design bending moment about y-y",
            data.m_y_ed,
            units.MOMENT,
            tex(r"M_{y,Ed} = <v>\,\mathrm{N\,mm}", v=data.m_y_ed),
        )
        self.given(
            "M_z,Ed",
            "design bending moment about z-z",
            data.m_z_ed,
            units.MOMENT,
            tex(r"M_{z,Ed} = <v>\,\mathrm{N\,mm}", v=data.m_z_ed),
        )
        self.step(
            "λ_p,cs vs 0.60",
            f"which criterion applies: {self.low} up to 0.60, B.24 above it",
            f"λ_p,cs ≤ 0.60: {self.low};  λ_p,cs > 0.60: B.24",
            f"{lam:.6g} {'>' if slender else '≤'} 0.60, so "
            + ("B.24" if slender else f"{self.low}, as the moments require"),
            lam,
            dimless,
            tex(
                r"\bar\lambda_{p,cs} = <l> " + (r"\gt" if slender else r"\le") + r" 0.60"
                r"\;\Rightarrow\; \text{<f>}",
                l=lam,
                f="Formula B.24" if slender else f"Formulae {self.low}",
            ),
            code(f"{self.clause}(1) to (3)"),
        )
        self.step(
            "n_csm",
            "axial force over the CSM compression resistance (N_csm,c,Rd of B.24 is N_csm,Rd)",
            "N_Ed / N_csm,Rd",
            f"{data.n_ed:g} / {data.n_rd:.6g}",
            n_csm,
            dimless,
            tex(
                r"n_{csm} = \frac{N_{Ed}}{N_{csm,Rd}} = \frac{<n>}{<r>} = <v>",
                n=data.n_ed,
                r=data.n_rd,
                v=n_csm,
            ),
            code(f"{self.clause}(1), definition of n_csm"),
        )

    def finish(
        self,
        formula: CombinedFormula,
        criterion: float | None,
        satisfied: bool,
        contour: tuple[tuple[float, float], ...] | None = None,
    ) -> CombinedResult:
        return CombinedResult(
            formula=formula,
            n_csm=self.n_csm,
            lambda_p_cs=self.lam,
            a_w=self.a_w,
            a_f=self.a_f,
            a=self.a,
            m_n_y_rd=self.m_n_y,
            m_n_z_rd=self.m_n_z,
            alpha=self.alpha,
            alpha_z=self.alpha_z,
            criterion=criterion,
            satisfied=satisfied,
            reason=self.reason,
            curves=InteractionCurves(self.curves_y, self.curves_z, self.alpha_curve, contour),
            notes=tuple(self.notes),
            trace=self.trace,
        )

    def axial_only(self, zero: str = "Both moments are zero") -> CombinedResult:
        """No moment: only the axial force against N_csm,Rd."""
        n_csm, dimless = self.n_csm, units.DIMENSIONLESS
        self.notes.append(
            f"{zero}: only the axial force is compared with N_csm,Rd. Pure "
            "compression is B.6.2; B.6.4 needs a moment."
        )
        ok = n_csm <= 1
        self.reason = None if ok else "The axial force alone exceeds N_csm,Rd."
        self.step(
            "criterion (axial)",
            "axial force alone against N_csm,Rd (no moment: B.6.4 has no formula to apply)",
            "n_csm ≤ 1",
            f"{n_csm:.6g} {'≤' if ok else '>'} 1: " + ("satisfied" if ok else "not satisfied"),
            n_csm,
            dimless,
            tex(
                r"n_{csm} = <v> " + (r"\le" if ok else r"\gt") + r" 1 \;\Rightarrow\; \text{<s>}",
                v=n_csm,
                s="satisfied" if ok else "not satisfied",
            ),
            code("B.6.2, Formulae (B.15) and (B.16)"),
        )
        return self.finish(CombinedFormula.AXIAL, n_csm, ok)

    def shortcut(
        self, formula_at_n1: dict[tuple[bool, bool], CombinedFormula]
    ) -> CombinedResult | None:
        """The cases that need no section dimensions: no moment, B.24, and n_csm ≥ 1 under the
        low-slenderness criteria. None when the criteria of this section type must be worked."""
        data, n_csm, dimless = self.data, self.n_csm, units.DIMENSIONLESS
        has_y, has_z = self.has_y, self.has_z
        if not has_y and not has_z:
            return self.axial_only()

        if self.slender:
            # B.24: linear; each moment over its own resistance (zero moment: the term is zero)
            assert data.m_y_rd is not None or not has_y
            assert data.m_z_rd is not None or not has_z
            term_y = data.m_y_ed / data.m_y_rd if has_y and data.m_y_rd else 0.0
            term_z = data.m_z_ed / data.m_z_rd if has_z and data.m_z_rd else 0.0
            criterion = n_csm + term_y + term_z
            ok = criterion <= 1
            self.step(
                "criterion (B.24)",
                "linear interaction for λ_p,cs above 0.60 (Formula B.24)",
                "N_Ed / N_csm,c,Rd + M_y,Ed / M_csm,y,Rd + M_z,Ed / M_csm,z,Rd",
                f"{n_csm:.6g} + {term_y:.6g} + {term_z:.6g}"
                f" {'≤' if ok else '>'} 1: " + ("satisfied" if ok else "not satisfied"),
                criterion,
                dimless,
                tex(
                    r"\frac{N_{Ed}}{N_{csm,c,Rd}} + \frac{M_{y,Ed}}{M_{csm,y,Rd}}"
                    r" + \frac{M_{z,Ed}}{M_{csm,z,Rd}} = <n> + <y> + <z> = <c> "
                    + (r"\le" if ok else r"\gt")
                    + r" 1 \;\Rightarrow\; \text{<s>}",
                    n=n_csm,
                    y=term_y,
                    z=term_z,
                    c=criterion,
                    s="satisfied" if ok else "not satisfied",
                ),
                code(f"{self.clause}(3), Formula (B.24)"),
            )
            if not ok and n_csm >= 1:
                self.reason = "The axial force alone reaches N_csm,Rd (n_csm ≥ 1)."
            return self.finish(CombinedFormula.B24, criterion, ok)

        if n_csm >= 1:
            self.reason = (
                f"n_csm = {n_csm:.4g} is 1 or more: the axial force alone reaches N_csm,Rd, so "
                f"no bending moment can be carried. {self.pair} would give a moment capacity of "
                "zero or less, which is not shown."
            )
            formula = formula_at_n1[(has_y, has_z)]
            which = "B.23" if has_y and has_z else formula.value
            self.step(
                "criterion (n_csm ≥ 1)",
                f"the axial force alone reaches N_csm,Rd, so {which} cannot be met",
                "n_csm ≥ 1 leaves no moment capacity",
                f"{n_csm:.6g} ≥ 1: not satisfied",
                n_csm,
                dimless,
                tex(
                    r"n_{csm} = <v> \ge 1 \;\Rightarrow\; \text{not satisfied (<w>)}",
                    v=n_csm,
                    w=which,
                ),
                code(self._n1_source()),
            )
            return self.finish(formula, None, False)
        return None

    def _n1_source(self) -> str:
        if self.clause == _CLAUSE:
            return "B.6.4.1(1), Formulae (B.21) and (B.22): (1 − n_csm) is zero or less"
        return (
            "B.6.4.2(1), Formulae (B.25) and (B.27): (1 − n_csm) is zero or less, and B.27 "
            "gives zero capacity at n_csm = 1"
        )

    def criterion_b23(self, m_n_y: float, m_n_z: float, alpha_y: float, alpha_z: float) -> float:
        """The biaxial step, Formula B.23, with the exponent of each axis."""
        data, dimless = self.data, units.DIMENSIONLESS
        ty = data.m_y_ed / m_n_y
        tz = data.m_z_ed / m_n_z
        criterion = float(ty**alpha_y + tz**alpha_z)
        ok = criterion <= 1
        self.step(
            "criterion (B.23)",
            "biaxial bending with compression (Formula B.23)",
            "(M_y,Ed / M_N,csm,y,Rd)^α_y + (M_z,Ed / M_N,csm,z,Rd)^α_z",
            f"({data.m_y_ed:g} / {m_n_y:.6g})^{alpha_y:.6g} + ({data.m_z_ed:g} / {m_n_z:.6g})"
            f"^{alpha_z:.6g} = {ty:.6g}^{alpha_y:.6g} + {tz:.6g}^{alpha_z:.6g}"
            f" {'≤' if ok else '>'} 1: " + ("satisfied" if ok else "not satisfied"),
            criterion,
            dimless,
            tex(
                r"\left(\frac{M_{y,Ed}}{M_{N,csm,y,Rd}}\right)^{\alpha_{csm,y}}"
                r" + \left(\frac{M_{z,Ed}}{M_{N,csm,z,Rd}}\right)^{\alpha_{csm,z}}"
                r" = <y>^{<ay>} + <z>^{<az>} = <c> "
                + (r"\le" if ok else r"\gt")
                + r" 1 \;\Rightarrow\; \text{<s>}",
                y=ty,
                z=tz,
                ay=alpha_y,
                az=alpha_z,
                c=criterion,
                s="satisfied" if ok else "not satisfied",
            ),
            code(f"{self.clause}(2), Formula (B.23)"),
        )
        return criterion

    def criterion_uniaxial(self, formula: CombinedFormula, capacity: float, axis: str) -> float:
        moment = self.data.m_y_ed if axis == "y" else self.data.m_z_ed
        criterion = moment / capacity
        ok = criterion <= 1
        self.step(
            f"criterion ({formula.value})",
            f"bending about {axis}-{axis} with compression (Formula {formula.value})",
            f"M_{axis},Ed / M_N,csm,{axis},Rd",
            f"{moment:g} / {capacity:.6g} {'≤' if ok else '>'} 1: "
            + ("satisfied" if ok else "not satisfied"),
            criterion,
            units.DIMENSIONLESS,
            tex(
                r"\frac{M_{<s>,Ed}}{M_{N,csm,<s>,Rd}} = \frac{<m>}{<c>} = <v> "
                + (r"\le" if ok else r"\gt")
                + r" 1 \;\Rightarrow\; \text{<k>}",
                s=axis,
                m=moment,
                c=capacity,
                v=criterion,
                k="satisfied" if ok else "not satisfied",
            ),
            code(f"{self.clause}(1), Formula ({formula.value})"),
        )
        return criterion


def _rectangular(data: CombinedInput) -> CombinedResult:
    assert data.h is not None
    run = _Run(data, _CLAUSE, "B.21 to B.23", "B.21 and B.22", _alpha_curve())
    run.preamble()
    early = run.shortcut(
        {
            (True, True): CombinedFormula.B23,
            (True, False): CombinedFormula.B21,
            (False, True): CombinedFormula.B22,
        }
    )
    if early is not None:
        return early
    n_csm, has_y, has_z = run.n_csm, run.has_y, run.has_z
    dimless = units.DIMENSIONLESS
    step = run.step

    # λ_p,cs <= 0.60: B.21, B.22 or B.23
    if has_y:
        assert data.m_y_rd is not None
        raw = (data.area - 2 * data.b * data.t) / data.area
        a_w = run.a_w = min(raw, A_CAP)
        step(
            "a_w",
            "web area share for bending about y-y (capped at 0.5)",
            "(A − 2 b t) / A, but a_w ≤ 0.5",
            f"({data.area:g} − 2 × {data.b:g} × {data.t:g}) / {data.area:g} = {raw:.6g}"
            + (", capped at 0.5" if raw > A_CAP else ""),
            a_w,
            dimless,
            tex(
                r"a_w = \frac{A - 2\,b\,t}{A} = \frac{<a> - 2 \times <b> \times <t>}{<a>} = <r>"
                r"\;\Rightarrow\; a_w = <v>",
                a=data.area,
                b=data.b,
                t=data.t,
                r=raw,
                v=a_w,
            ),
            code(f"{_CLAUSE}(1), definition of a_w"),
        )
        free = data.m_y_rd * (1 - n_csm) / (1 - 0.5 * a_w)
        m_n_y = run.m_n_y = min(free, data.m_y_rd)
        step(
            "M_N,csm,y,Rd",
            "CSM resistance about y-y reduced by the axial force (B.21, capped at M_csm,y,Rd)",
            "M_csm,y,Rd (1 − n_csm) / (1 − 0.5 a_w) ≤ M_csm,y,Rd",
            f"{data.m_y_rd:.6g} × (1 − {n_csm:.6g}) / (1 − 0.5 × {a_w:.6g}) = {free:.6g}"
            + (", capped at M_csm,y,Rd" if free > data.m_y_rd else ""),
            m_n_y,
            units.MOMENT,
            tex(
                r"M_{N,csm,y,Rd} = M_{csm,y,Rd}\frac{1 - n_{csm}}{1 - 0.5\,a_w}"
                r" = <m> \times \frac{1 - <n>}{1 - 0.5 \times <a>} = <f>"
                r"\;\Rightarrow\; <v>\,\mathrm{N\,mm}",
                m=data.m_y_rd,
                n=n_csm,
                a=a_w,
                f=free,
                v=m_n_y,
            ),
            code(f"{_CLAUSE}(1), Formula (B.21)"),
        )
        run.curves_y = interaction_curve(a_w)
    if has_z:
        assert data.m_z_rd is not None
        raw = (data.area - 2 * data.h * data.t) / data.area
        a_f = run.a_f = min(raw, A_CAP)
        step(
            "a_f",
            "flange area share for bending about z-z (capped at 0.5)",
            "(A − 2 h t) / A, but a_f ≤ 0.5",
            f"({data.area:g} − 2 × {data.h:g} × {data.t:g}) / {data.area:g} = {raw:.6g}"
            + (", capped at 0.5" if raw > A_CAP else ""),
            a_f,
            dimless,
            tex(
                r"a_f = \frac{A - 2\,h\,t}{A} = \frac{<a> - 2 \times <h> \times <t>}{<a>} = <r>"
                r"\;\Rightarrow\; a_f = <v>",
                a=data.area,
                h=data.h,
                t=data.t,
                r=raw,
                v=a_f,
            ),
            code(f"{_CLAUSE}(1), definition of a_f"),
        )
        free = data.m_z_rd * (1 - n_csm) / (1 - 0.5 * a_f)
        m_n_z = run.m_n_z = min(free, data.m_z_rd)
        step(
            "M_N,csm,z,Rd",
            "CSM resistance about z-z reduced by the axial force (B.22, capped at M_csm,z,Rd)",
            "M_csm,z,Rd (1 − n_csm) / (1 − 0.5 a_f) ≤ M_csm,z,Rd",
            f"{data.m_z_rd:.6g} × (1 − {n_csm:.6g}) / (1 − 0.5 × {a_f:.6g}) = {free:.6g}"
            + (", capped at M_csm,z,Rd" if free > data.m_z_rd else ""),
            m_n_z,
            units.MOMENT,
            tex(
                r"M_{N,csm,z,Rd} = M_{csm,z,Rd}\frac{1 - n_{csm}}{1 - 0.5\,a_f}"
                r" = <m> \times \frac{1 - <n>}{1 - 0.5 \times <a>} = <f>"
                r"\;\Rightarrow\; <v>\,\mathrm{N\,mm}",
                m=data.m_z_rd,
                n=n_csm,
                a=a_f,
                f=free,
                v=m_n_z,
            ),
            code(f"{_CLAUSE}(1), Formula (B.22)"),
        )
        run.curves_z = interaction_curve(a_f)

    if has_y and has_z:
        assert run.m_n_y is not None and run.m_n_z is not None
        alpha = run.alpha = run.alpha_z = alpha_csm(n_csm)
        upper = n_csm > ALPHA_N_LIMIT
        step(
            "α_csm",
            "exponent of the biaxial criterion (α_csm,y = α_csm,z)",
            "1.66 / (1 − 1.13 n_csm²) for n_csm ≤ 0.8;  6 for n_csm > 0.8",
            f"{n_csm:.6g} {'>' if upper else '≤'} 0.8, so "
            + ("6" if upper else f"1.66 / (1 − 1.13 × {n_csm:.6g}²) = {alpha:.6g}"),
            alpha,
            dimless,
            tex(
                r"\alpha_{csm} = "
                + (
                    r"6 \quad (n_{csm} = <n> \gt 0.8)"
                    if upper
                    else r"\frac{1.66}{1 - 1.13\,n_{csm}^2} = \frac{1.66}{1 - 1.13 \times <n>^2}"
                    r" = <v>"
                ),
                n=n_csm,
                v=alpha,
            ),
            code(f"{_CLAUSE}(2), Formula (B.23)"),
        )
        criterion = run.criterion_b23(run.m_n_y, run.m_n_z, alpha, alpha)
        return run.finish(CombinedFormula.B23, criterion, criterion <= 1, biaxial_contour(n_csm))

    formula = CombinedFormula.B21 if has_y else CombinedFormula.B22
    capacity = run.m_n_y if has_y else run.m_n_z
    assert capacity is not None
    criterion = run.criterion_uniaxial(formula, capacity, "y" if has_y else "z")
    return run.finish(formula, criterion, criterion <= 1)


def _i_section(data: CombinedInput) -> CombinedResult:
    """B.6.4.2: B.25 (y-y), B.26 or B.27 (z-z) and B.23 with the I-section exponents, or B.24."""
    run = _Run(data, _CLAUSE_I, "B.25 to B.27 and B.23", "B.25 and B.27", _alpha_z_curve_i())
    run.preamble()
    early = run.shortcut(
        {
            (True, True): CombinedFormula.B23,
            (True, False): CombinedFormula.B25,
            (False, True): CombinedFormula.B27,  # n_csm >= 1 > a
        }
    )
    if early is not None:
        return early
    n_csm, has_y, has_z = run.n_csm, run.has_y, run.has_z
    dimless = units.DIMENSIONLESS
    step = run.step
    code_i = _CLAUSE_I

    raw = (data.area - 2 * data.b * data.t) / data.area
    a = run.a = min(raw, A_CAP)
    step(
        "a",
        "area share outside the two flanges, I-section (capped at 0.5)",
        "(A − 2 b t_f) / A, but a ≤ 0.5",
        f"({data.area:g} − 2 × {data.b:g} × {data.t:g}) / {data.area:g} = {raw:.6g}"
        + (", capped at 0.5" if raw > A_CAP else ""),
        a,
        dimless,
        tex(
            r"a = \frac{A - 2\,b\,t_f}{A} = \frac{<a> - 2 \times <b> \times <t>}{<a>} = <r>"
            r"\;\Rightarrow\; a = <v>",
            a=data.area,
            b=data.b,
            t=data.t,
            r=raw,
            v=a,
        ),
        code(f"{code_i}(1), definition of a (b the flange width, t_f the flange thickness)"),
    )
    if has_y:
        assert data.m_y_rd is not None
        free = data.m_y_rd * (1 - n_csm) / (1 - 0.5 * a)
        m_n_y = run.m_n_y = min(free, data.m_y_rd)
        step(
            "M_N,csm,y,Rd",
            "CSM resistance about y-y reduced by the axial force (B.25, capped at M_csm,y,Rd: "
            "the standard prints < where B.21 prints ≤, the result is the same)",
            "M_csm,y,Rd (1 − n_csm) / (1 − 0.5 a) ≤ M_csm,y,Rd",
            f"{data.m_y_rd:.6g} × (1 − {n_csm:.6g}) / (1 − 0.5 × {a:.6g}) = {free:.6g}"
            + (", capped at M_csm,y,Rd" if free > data.m_y_rd else ""),
            m_n_y,
            units.MOMENT,
            tex(
                r"M_{N,csm,y,Rd} = M_{csm,y,Rd}\frac{1 - n_{csm}}{1 - 0.5\,a}"
                r" = <m> \times \frac{1 - <n>}{1 - 0.5 \times <a>} = <f>"
                r"\;\Rightarrow\; <v>\,\mathrm{N\,mm}",
                m=data.m_y_rd,
                n=n_csm,
                a=a,
                f=free,
                v=m_n_y,
            ),
            code(f"{code_i}(1), Formula (B.25)"),
        )
        run.curves_y = interaction_curve(a)
    z_formula = CombinedFormula.B26 if n_csm <= a else CombinedFormula.B27
    if has_z:
        assert data.m_z_rd is not None
        if n_csm <= a:
            m_n_z = run.m_n_z = data.m_z_rd
            step(
                "M_N,csm,z,Rd",
                "CSM resistance about z-z with the axial force: not reduced while n_csm ≤ a (B.26)",
                "M_csm,z,Rd  for n_csm ≤ a",
                f"{n_csm:.6g} ≤ {a:.6g}, so M_N,csm,z,Rd = M_csm,z,Rd = {data.m_z_rd:.6g}",
                m_n_z,
                units.MOMENT,
                tex(
                    r"n_{csm} = <n> \le a = <a> \;\Rightarrow\; M_{N,csm,z,Rd} = M_{csm,z,Rd}"
                    r" = <v>\,\mathrm{N\,mm}",
                    n=n_csm,
                    a=a,
                    v=m_n_z,
                ),
                code(f"{code_i}(1), Formula (B.26)"),
            )
        else:
            frac = ((n_csm - a) / (1 - a)) ** 2
            m_n_z = run.m_n_z = data.m_z_rd * (1 - frac)
            step(
                "M_N,csm,z,Rd",
                "CSM resistance about z-z reduced by the axial force for n_csm > a (B.27)",
                "M_csm,z,Rd [1 − ((n_csm − a) / (1 − a))²]  for n_csm > a",
                f"{data.m_z_rd:.6g} × [1 − (({n_csm:.6g} − {a:.6g}) / (1 − {a:.6g}))²]"
                f" = {data.m_z_rd:.6g} × (1 − {frac:.6g}) = {m_n_z:.6g}",
                m_n_z,
                units.MOMENT,
                tex(
                    r"M_{N,csm,z,Rd} = M_{csm,z,Rd}\left[1 - \left(\frac{n_{csm} - a}{1 - a}"
                    r"\right)^2\right] = <m> \times (1 - <f>) = <v>\,\mathrm{N\,mm}",
                    m=data.m_z_rd,
                    f=frac,
                    v=m_n_z,
                ),
                code(f"{code_i}(1), Formula (B.27)"),
            )
        run.curves_z = i_z_curve(a)

    if has_y and has_z:
        assert run.m_n_y is not None and run.m_n_z is not None
        alpha_y = run.alpha = ALPHA_Y_I
        alpha_z = run.alpha_z = alpha_z_i_section(n_csm)
        floor = ALPHA_Z_FACTOR_I * n_csm < ALPHA_Z_MIN_I
        step(
            "α_csm,y",
            "exponent of the first term of the biaxial criterion, I-section",
            "α_csm,y = 2",
            "2",
            alpha_y,
            dimless,
            tex(r"\alpha_{csm,y} = 2"),
            code(f"{code_i}(2), Formula (B.23)"),
        )
        step(
            "α_csm,z",
            "exponent of the second term of the biaxial criterion, I-section (not below 1)",
            "5 n_csm, but α_csm,z ≥ 1",
            f"5 × {n_csm:.6g} = {ALPHA_Z_FACTOR_I * n_csm:.6g}"
            + (", below 1, so 1" if floor else ""),
            alpha_z,
            dimless,
            tex(
                r"\alpha_{csm,z} = 5\,n_{csm} = 5 \times <n> = <r>"
                + (r"\lt 1 \;\Rightarrow\; \alpha_{csm,z} = 1" if floor else ""),
                n=n_csm,
                r=ALPHA_Z_FACTOR_I * n_csm,
            ),
            code(f"{code_i}(2), Formula (B.23)"),
        )
        criterion = run.criterion_b23(run.m_n_y, run.m_n_z, alpha_y, alpha_z)
        return run.finish(
            CombinedFormula.B23,
            criterion,
            criterion <= 1,
            biaxial_contour(n_csm, alpha_y=alpha_y, alpha_z=alpha_z),
        )

    formula = CombinedFormula.B25 if has_y else z_formula
    capacity = run.m_n_y if has_y else run.m_n_z
    assert capacity is not None
    criterion = run.criterion_uniaxial(formula, capacity, "y" if has_y else "z")
    return run.finish(formula, criterion, criterion <= 1)


def _circular(data: CombinedInput) -> CombinedResult:
    """B.6.4.3: B.28 for λ_c,cs <= 0.27, B.29 above it."""
    run = _Run(data, _CLAUSE_C, "B.28", "B.28", ())
    run.notes = [SCOPE_NOTE.replace("(B.6.4)", f"({_CLAUSE_C})"), CHS_LAMBDA_READING]
    n_csm, lam, dimless = run.n_csm, run.lam, units.DIMENSIONLESS
    low = lam <= LAMBDA_LIMIT_CHS
    step = run.step
    run.given(
        "N_Ed",
        "design axial compression force",
        data.n_ed,
        units.FORCE,
        tex(r"N_{Ed} = <v>\,\mathrm{N}", v=data.n_ed),
    )
    m_ed = data.moment_ed
    if data.m_ed is not None:
        run.given(
            "M_Ed",
            "design bending moment (a tube bends alike about every axis)",
            m_ed,
            units.MOMENT,
            tex(r"M_{Ed} = <v>\,\mathrm{N\,mm}", v=m_ed),
        )
    else:
        run.given(
            "M_y,Ed",
            "design bending moment about y-y",
            data.m_y_ed,
            units.MOMENT,
            tex(r"M_{y,Ed} = <v>\,\mathrm{N\,mm}", v=data.m_y_ed),
        )
        run.given(
            "M_z,Ed",
            "design bending moment about z-z",
            data.m_z_ed,
            units.MOMENT,
            tex(r"M_{z,Ed} = <v>\,\mathrm{N\,mm}", v=data.m_z_ed),
        )
        step(
            "M_Ed",
            "design moment of the tube: the resultant of M_y,Ed and M_z,Ed (derived: not printed "
            "in Annex B, which names one moment M_Ed; a tube has no preferred axis)",
            "√(M_y,Ed² + M_z,Ed²)",
            f"√({data.m_y_ed:g}² + {data.m_z_ed:g}²) = {m_ed:.6g}",
            m_ed,
            units.MOMENT,
            tex(
                r"M_{Ed} = \sqrt{M_{y,Ed}^2 + M_{z,Ed}^2} = \sqrt{<y>^2 + <z>^2}"
                r" = <v>\,\mathrm{N\,mm}",
                y=data.m_y_ed,
                z=data.m_z_ed,
                v=m_ed,
            ),
            Source(
                SourceKind.DERIVED,
                "Resultant of the two moments, from the rotational symmetry of the tube (a "
                "circular hollow section has no preferred axis); not printed in "
                "EN 1993-1-4:2025, Annex B. B.6.4.3 names one moment M_Ed",
            ),
        )
        run.notes.append(RESULTANT_NOTE)
    step(
        "λ_c,cs vs 0.27",
        "which criterion applies: B.28 up to 0.27, B.29 above it (the boundary belongs to B.28)",
        "λ_c,cs ≤ 0.27: B.28;  λ_c,cs > 0.27: B.29",
        f"{lam:.6g} {'≤' if low else '>'} 0.27, so " + ("B.28" if low else "B.29"),
        lam,
        dimless,
        tex(
            r"\bar\lambda_{c,cs} = <l> " + (r"\le" if low else r"\gt") + r" 0.27"
            r"\;\Rightarrow\; \text{<f>}",
            l=lam,
            f="Formula B.28" if low else "Formula B.29",
        ),
        code(f"{_CLAUSE_C}(1) and (2)"),
    )
    step(
        "n_csm",
        "axial force over the CSM compression resistance (N_csm,c,Rd of B.29 is N_csm,Rd)",
        "N_Ed / N_csm,Rd",
        f"{data.n_ed:g} / {data.n_rd:.6g}",
        n_csm,
        dimless,
        tex(
            r"n_{csm} = \frac{N_{Ed}}{N_{csm,Rd}} = \frac{<n>}{<r>} = <v>",
            n=data.n_ed,
            r=data.n_rd,
            v=n_csm,
        ),
        code(f"{_CLAUSE_C}(1), definition of n_csm"),
    )
    curve_b28, line_b29 = chs_curves()

    def done(result: CombinedResult, m_n: float | None = None) -> CombinedResult:
        curves = replace(result.curves, chs_b28=curve_b28, chs_b29=line_b29)
        return replace(result, curves=curves, m_ed=m_ed, m_n_rd=m_n)

    if m_ed == 0:
        return done(run.axial_only("M_Ed is zero"))
    assert data.m_rd is not None

    if not low:
        term_m = m_ed / data.m_rd
        criterion = n_csm + term_m
        ok = criterion <= 1
        step(
            "criterion (B.29)",
            "linear interaction for λ_c,cs above 0.27 (Formula B.29)",
            "N_Ed / N_csm,c,Rd + M_Ed / M_csm,c,Rd",
            f"{n_csm:.6g} + {term_m:.6g} {'≤' if ok else '>'} 1: "
            + ("satisfied" if ok else "not satisfied"),
            criterion,
            dimless,
            tex(
                r"\frac{N_{Ed}}{N_{csm,c,Rd}} + \frac{M_{Ed}}{M_{csm,c,Rd}} = <n> + <m> = <c> "
                + (r"\le" if ok else r"\gt")
                + r" 1 \;\Rightarrow\; \text{<s>}",
                n=n_csm,
                m=term_m,
                c=criterion,
                s="satisfied" if ok else "not satisfied",
            ),
            code(f"{_CLAUSE_C}(2), Formula (B.29)"),
        )
        if not ok and n_csm >= 1:
            run.reason = "The axial force alone reaches N_csm,Rd (n_csm ≥ 1)."
        return done(run.finish(CombinedFormula.B29, criterion, ok))

    if n_csm >= 1:
        run.reason = (
            f"n_csm = {n_csm:.4g} is 1 or more: the axial force alone reaches N_csm,Rd, so no "
            "bending moment can be carried. B.28 would give a moment capacity of zero or less, "
            "which is not shown."
        )
        step(
            "criterion (n_csm ≥ 1)",
            "the axial force alone reaches N_csm,Rd, so B.28 cannot be met",
            "n_csm ≥ 1 leaves no moment capacity",
            f"{n_csm:.6g} ≥ 1: not satisfied",
            n_csm,
            dimless,
            tex(r"n_{csm} = <v> \ge 1 \;\Rightarrow\; \text{not satisfied (B.28)}", v=n_csm),
            code(f"{_CLAUSE_C}(1), Formula (B.28): 1 − n_csm^1.7 is zero or less"),
        )
        return done(run.finish(CombinedFormula.B28, None, False))

    power = float(n_csm**CHS_EXPONENT)
    m_n = data.m_rd * (1 - power)
    step(
        "M_N,csm,Rd",
        "CSM moment resistance of the tube reduced by the axial force (B.28)",
        "M_csm,c,Rd (1 − n_csm^1.7)",
        f"{data.m_rd:.6g} × (1 − {n_csm:.6g}^1.7) = {data.m_rd:.6g} × (1 − {power:.6g})"
        f" = {m_n:.6g}",
        m_n,
        units.MOMENT,
        tex(
            r"M_{N,csm,Rd} = M_{csm,c,Rd}\left(1 - n_{csm}^{1.7}\right)"
            r" = <m> \times (1 - <p>) = <v>\,\mathrm{N\,mm}",
            m=data.m_rd,
            p=power,
            v=m_n,
        ),
        code(f"{_CLAUSE_C}(1), Formula (B.28)"),
    )
    criterion = m_ed / m_n
    ok = criterion <= 1
    step(
        "criterion (B.28)",
        "bending of the tube with compression for λ_c,cs up to 0.27 (Formula B.28)",
        "M_Ed / M_N,csm,Rd",
        f"{m_ed:.6g} / {m_n:.6g} {'≤' if ok else '>'} 1: "
        + ("satisfied" if ok else "not satisfied"),
        criterion,
        dimless,
        tex(
            r"\frac{M_{Ed}}{M_{N,csm,Rd}} = \frac{<m>}{<c>} = <v> "
            + (r"\le" if ok else r"\gt")
            + r" 1 \;\Rightarrow\; \text{<s>}",
            m=m_ed,
            c=m_n,
            v=criterion,
            s="satisfied" if ok else "not satisfied",
        ),
        code(f"{_CLAUSE_C}(1), Formula (B.28)"),
    )
    return done(run.finish(CombinedFormula.B28, criterion, ok), m_n)
