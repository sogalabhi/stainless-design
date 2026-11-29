"""B.6.4: CSM combined bending and axial compression. Built so far: B.6.4.1, rectangular hollow
sections (Formulae B.21 to B.24). B.6.4.2 (I-sections) and B.6.4.3 (circular hollow sections)
slot in beside it: :func:`check_combined` dispatches on the section type.

Units: N, mm, N/mm². Moments in N mm.

The inputs are the results the engine already has: N_csm,Rd (B.6.2, with the λ_p,cs of the
section in compression) and M_csm,y,Rd, M_csm,z,Rd (B.6.3, the *design* resistances, so B.18
and B.6.3.3 carry through), the area A and the outer width b, outer depth h and wall
thickness t of the section (plan.md section 8 item 3). N_Ed, M_y,Ed and M_z,Ed are the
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
"""

import math
from dataclasses import dataclass
from enum import Enum

from stainless_csm.core import units
from stainless_csm.core.enums import SectionType
from stainless_csm.core.errors import (
    InvalidSectionError,
    NotApplicableError,
    NotBuiltYetError,
)
from stainless_csm.core.latex import tex
from stainless_csm.core.trace import CalcStep, CalcTrace, Source, code, user_input

_CLAUSE = "B.6.4.1"
CLAUSES = (_CLAUSE,)

# B.6.4.1(1)-(3): the section slenderness that separates B.21 to B.23 from B.24.
LAMBDA_LIMIT = 0.60
# B.6.4.1(1): a_w and a_f are capped at 0.5.
A_CAP = 0.5
# B.23: α_csm = 1.66 / (1 − 1.13 n_csm²) up to n_csm = 0.8, then 6.
ALPHA_N_LIMIT = 0.8
ALPHA_NUMERATOR = 1.66
ALPHA_DENOMINATOR_COEFFICIENT = 1.13
ALPHA_UPPER = 6.0

SCOPE_NOTE = (
    "This is the Annex B criterion alone (B.6.4.1). Member buckling (8.3), lateral-torsional "
    "buckling and second-order effects are outside Annex B and are not checked."
)
LAMBDA_READING = (
    "The condition λ_p,cs ≤ 0.60 is read on the cross-section slenderness of the section in "
    "compression, the B.5 result behind N_csm,Rd (B.6.4.1 names no bending slenderness)."
)
NOT_BUILT = "B.6.4.{n}: arrives next"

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
    b: float  # outer width, mm (parallel to the y-y axis)
    h: float  # outer depth, mm (parallel to the z-z axis)
    t: float  # wall thickness, mm

    def __post_init__(self) -> None:
        check_actions(self.n_ed, self.m_y_ed, self.m_z_ed)
        for name, value in (
            ("N_csm,Rd", self.n_rd),
            ("A", self.area),
            ("b", self.b),
            ("h", self.h),
            ("t", self.t),
        ):
            if not math.isfinite(value) or value <= 0:
                raise InvalidSectionError(f"{name} must be a positive number, got {value!r}.")
        if not math.isfinite(self.lambda_p_cs) or self.lambda_p_cs < 0:
            raise InvalidSectionError(f"λ_p,cs must be zero or more, got {self.lambda_p_cs!r}.")
        if 2 * self.t >= min(self.b, self.h):
            raise InvalidSectionError(
                f"The wall t = {self.t:g} mm is too thick: 2 t must be less than the smaller of "
                f"b = {self.b:g} mm and h = {self.h:g} mm."
            )
        for name, resistance, moment in (
            ("M_csm,y,Rd", self.m_y_rd, self.m_y_ed),
            ("M_csm,z,Rd", self.m_z_rd, self.m_z_ed),
        ):
            if moment > 0 and (
                resistance is None or not math.isfinite(resistance) or resistance <= 0
            ):
                raise InvalidSectionError(
                    f"{name} must be a positive number where its moment is not zero, "
                    f"got {resistance!r}."
                )


@dataclass(frozen=True, slots=True)
class InteractionCurves:
    """Points for the interaction charts (B.6.4.1), for the website. Computed from the formulas,
    not from the design point."""

    # (n_csm, M_N,csm,y,Rd / M_csm,y,Rd) from n_csm = 0 to 1, B.21 with the cap; None: no y moment
    y_curve: tuple[tuple[float, float], ...] | None
    z_curve: tuple[tuple[float, float], ...] | None  # the same for B.22
    # (n_csm, α_csm) from 0 to 1 (B.23)
    alpha_curve: tuple[tuple[float, float], ...]
    # the B.23 contour at this n_csm: (M_y / M_N,y, M_z / M_N,z), only for n_csm < 1
    contour: tuple[tuple[float, float], ...] | None


@dataclass(frozen=True, slots=True)
class CombinedResult:
    formula: CombinedFormula
    n_csm: float  # N_Ed / N_csm,Rd
    lambda_p_cs: float
    a_w: float | None  # B.21, capped at 0.5; None where unused
    a_f: float | None  # B.22, capped at 0.5; None where unused
    m_n_y_rd: float | None  # M_N,csm,y,Rd, N mm
    m_n_z_rd: float | None  # M_N,csm,z,Rd, N mm
    alpha: float | None  # α_csm (B.23)
    # the criterion's left-hand side (must be <= 1): M_y,Ed / M_N,y (B.21), M_z,Ed / M_N,z (B.22),
    # the B.23 sum, the B.24 sum, or n_csm (axial only). None when n_csm >= 1 under B.21 to B.23
    criterion: float | None
    satisfied: bool
    reason: str | None  # why it is not satisfied where that is not just "the criterion is above 1"
    curves: InteractionCurves
    notes: tuple[str, ...]
    trace: CalcTrace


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


def biaxial_contour(n_csm: float, points: int = 41) -> tuple[tuple[float, float], ...]:
    """The B.23 limit at n_csm < 1: (M_y / M_N,y, M_z / M_N,z) where the two terms sum to 1,
    x from 0 to 1."""
    alpha = alpha_csm(n_csm)
    out = []
    for i in range(points):
        x = i / (points - 1)
        out.append((x, max(1 - x**alpha, 0.0) ** (1 / alpha)))
    return tuple(out)


def _alpha_curve(points: int = 51) -> tuple[tuple[float, float], ...]:
    ns = {i / (points - 1) for i in range(points)} | {ALPHA_N_LIMIT}
    return tuple((n, alpha_csm(n)) for n in sorted(ns))


def check_combined(data: CombinedInput) -> CombinedResult:
    """B.6.4 for the section type: B.6.4.1 for a rectangular hollow section.

    I-sections (B.6.4.2) and circular hollow sections (B.6.4.3) raise NotBuiltYetError; channels,
    T-sections and angles are outside B.6.4 and raise NotApplicableError.
    """
    require_supported(data.section_type)
    return _rectangular(data)


def require_supported(section_type: SectionType) -> None:
    """The scope gate, before any component is calculated."""
    if section_type is SectionType.RHS:
        return
    if section_type is SectionType.I_SECTION:
        raise NotBuiltYetError(NOT_BUILT.format(n=2))
    if section_type is SectionType.CHS:
        raise NotBuiltYetError(NOT_BUILT.format(n=3))
    raise NotApplicableError(OUTSIDE_B64.format(shape=section_type.value))


def _rectangular(data: CombinedInput) -> CombinedResult:
    n_csm = data.n_ed / data.n_rd
    slender = data.lambda_p_cs > LAMBDA_LIMIT
    has_y, has_z = data.m_y_ed > 0, data.m_z_ed > 0
    dimless = units.DIMENSIONLESS
    trace = CalcTrace()
    notes = [SCOPE_NOTE, LAMBDA_READING]
    code_b641 = "B.6.4.1"

    def step(
        symbol: str,
        description: str,
        formula: str,
        substituted: str,
        value: float,
        unit: str,
        latex: str,
        source: Source,
    ) -> None:
        trace.add(
            CalcStep(symbol, description, _CLAUSE, formula, substituted, value, unit, latex, source)
        )

    def given(symbol: str, description: str, value: float, unit: str, latex: str) -> None:
        trace.add(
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

    given(
        "N_Ed",
        "design axial compression force",
        data.n_ed,
        units.FORCE,
        tex(r"N_{Ed} = <v>\,\mathrm{N}", v=data.n_ed),
    )
    given(
        "M_y,Ed",
        "design bending moment about y-y",
        data.m_y_ed,
        units.MOMENT,
        tex(r"M_{y,Ed} = <v>\,\mathrm{N\,mm}", v=data.m_y_ed),
    )
    given(
        "M_z,Ed",
        "design bending moment about z-z",
        data.m_z_ed,
        units.MOMENT,
        tex(r"M_{z,Ed} = <v>\,\mathrm{N\,mm}", v=data.m_z_ed),
    )

    lam = data.lambda_p_cs
    step(
        "λ_p,cs vs 0.60",
        "which criterion applies: B.21 to B.23 up to 0.60, B.24 above it",
        "λ_p,cs ≤ 0.60: B.21 to B.23;  λ_p,cs > 0.60: B.24",
        f"{lam:.6g} {'>' if slender else '≤'} 0.60, so "
        + ("B.24" if slender else "B.21 to B.23, as the moments require"),
        lam,
        dimless,
        tex(
            r"\bar\lambda_{p,cs} = <l> " + (r"\gt" if slender else r"\le") + r" 0.60"
            r"\;\Rightarrow\; \text{<f>}",
            l=lam,
            f="Formula B.24" if slender else "Formulae B.21 to B.23",
        ),
        code("B.6.4.1(1) to (3)"),
    )
    step(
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
        code("B.6.4.1(1), definition of n_csm"),
    )

    curves_y: tuple[tuple[float, float], ...] | None = None
    curves_z: tuple[tuple[float, float], ...] | None = None
    a_w = a_f = m_n_y = m_n_z = alpha = None
    criterion: float | None
    reason: str | None = None

    def finish(
        formula: CombinedFormula, criterion: float | None, satisfied: bool, contour: bool
    ) -> CombinedResult:
        shape = biaxial_contour(n_csm) if contour and n_csm < 1 else None
        return CombinedResult(
            formula=formula,
            n_csm=n_csm,
            lambda_p_cs=lam,
            a_w=a_w,
            a_f=a_f,
            m_n_y_rd=m_n_y,
            m_n_z_rd=m_n_z,
            alpha=alpha,
            criterion=criterion,
            satisfied=satisfied,
            reason=reason,
            curves=InteractionCurves(curves_y, curves_z, _alpha_curve(), shape),
            notes=tuple(notes),
            trace=trace,
        )

    if not has_y and not has_z:
        notes.append(
            "Both moments are zero: only the axial force is compared with N_csm,Rd. Pure "
            "compression is B.6.2; B.6.4 needs a moment."
        )
        criterion = n_csm
        ok = n_csm <= 1
        reason = None if ok else "The axial force alone exceeds N_csm,Rd."
        step(
            "criterion (axial)",
            "axial force alone against N_csm,Rd (no moment: B.6.4.1 has no formula to apply)",
            "n_csm ≤ 1",
            f"{n_csm:.6g} {'≤' if ok else '>'} 1: " + ("satisfied" if ok else "not satisfied"),
            criterion,
            dimless,
            tex(
                r"n_{csm} = <v> " + (r"\le" if ok else r"\gt") + r" 1 \;\Rightarrow\; \text{<s>}",
                v=n_csm,
                s="satisfied" if ok else "not satisfied",
            ),
            code("B.6.2, Formulae (B.15) and (B.16)"),
        )
        return finish(CombinedFormula.AXIAL, criterion, ok, False)

    if slender:
        # B.24: linear; each moment over its own resistance (zero moment: the term is zero)
        assert data.m_y_rd is not None or not has_y
        assert data.m_z_rd is not None or not has_z
        term_y = data.m_y_ed / data.m_y_rd if has_y and data.m_y_rd else 0.0
        term_z = data.m_z_ed / data.m_z_rd if has_z and data.m_z_rd else 0.0
        criterion = n_csm + term_y + term_z
        ok = criterion <= 1
        step(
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
            code(f"{code_b641}(3), Formula (B.24)"),
        )
        if not ok and n_csm >= 1:
            reason = "The axial force alone reaches N_csm,Rd (n_csm ≥ 1)."
        return finish(CombinedFormula.B24, criterion, ok, False)

    # λ_p,cs <= 0.60: B.21, B.22 or B.23
    if n_csm >= 1:
        reason = (
            f"n_csm = {n_csm:.4g} is 1 or more: the axial force alone reaches N_csm,Rd, so "
            "no bending moment can be carried. B.21 and B.22 would give a moment capacity of "
            "zero or less, which is not shown."
        )
        which = "B.23" if has_y and has_z else "B.21" if has_y else "B.22"
        step(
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
            code("B.6.4.1(1), Formulae (B.21) and (B.22): (1 − n_csm) is zero or less"),
        )
        formula = (
            CombinedFormula.B23
            if has_y and has_z
            else CombinedFormula.B21
            if has_y
            else CombinedFormula.B22
        )
        return finish(formula, None, False, False)

    if has_y:
        assert data.m_y_rd is not None
        a_w = min((data.area - 2 * data.b * data.t) / data.area, A_CAP)
        raw = (data.area - 2 * data.b * data.t) / data.area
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
            code(f"{code_b641}(1), definition of a_w"),
        )
        free = data.m_y_rd * (1 - n_csm) / (1 - 0.5 * a_w)
        m_n_y = min(free, data.m_y_rd)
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
            code(f"{code_b641}(1), Formula (B.21)"),
        )
        curves_y = interaction_curve(a_w)
    if has_z:
        assert data.m_z_rd is not None
        raw = (data.area - 2 * data.h * data.t) / data.area
        a_f = min(raw, A_CAP)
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
            code(f"{code_b641}(1), definition of a_f"),
        )
        free = data.m_z_rd * (1 - n_csm) / (1 - 0.5 * a_f)
        m_n_z = min(free, data.m_z_rd)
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
            code(f"{code_b641}(1), Formula (B.22)"),
        )
        curves_z = interaction_curve(a_f)

    if has_y and has_z:
        assert m_n_y is not None and m_n_z is not None
        alpha = alpha_csm(n_csm)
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
            code(f"{code_b641}(2), Formula (B.23)"),
        )
        ty = data.m_y_ed / m_n_y
        tz = data.m_z_ed / m_n_z
        criterion = ty**alpha + tz**alpha
        ok = criterion <= 1
        step(
            "criterion (B.23)",
            "biaxial bending with compression (Formula B.23)",
            "(M_y,Ed / M_N,csm,y,Rd)^α + (M_z,Ed / M_N,csm,z,Rd)^α",
            f"({data.m_y_ed:g} / {m_n_y:.6g})^{alpha:.6g} + ({data.m_z_ed:g} / {m_n_z:.6g})"
            f"^{alpha:.6g} = {ty:.6g}^{alpha:.6g} + {tz:.6g}^{alpha:.6g}"
            f" {'≤' if ok else '>'} 1: " + ("satisfied" if ok else "not satisfied"),
            criterion,
            dimless,
            tex(
                r"\left(\frac{M_{y,Ed}}{M_{N,csm,y,Rd}}\right)^{\alpha_{csm}}"
                r" + \left(\frac{M_{z,Ed}}{M_{N,csm,z,Rd}}\right)^{\alpha_{csm}}"
                r" = <y>^{<a>} + <z>^{<a>} = <c> "
                + (r"\le" if ok else r"\gt")
                + r" 1 \;\Rightarrow\; \text{<s>}",
                y=ty,
                z=tz,
                a=alpha,
                c=criterion,
                s="satisfied" if ok else "not satisfied",
            ),
            code(f"{code_b641}(2), Formula (B.23)"),
        )
        return finish(CombinedFormula.B23, criterion, ok, True)

    formula = CombinedFormula.B21 if has_y else CombinedFormula.B22
    moment = data.m_y_ed if has_y else data.m_z_ed
    capacity = m_n_y if has_y else m_n_z
    assert capacity is not None
    criterion = moment / capacity
    ok = criterion <= 1
    sym = "y" if has_y else "z"
    step(
        f"criterion ({formula.value})",
        f"bending about {sym}-{sym} with compression (Formula {formula.value})",
        f"M_{sym},Ed / M_N,csm,{sym},Rd",
        f"{moment:g} / {capacity:.6g} {'≤' if ok else '>'} 1: "
        + ("satisfied" if ok else "not satisfied"),
        criterion,
        dimless,
        tex(
            r"\frac{M_{<s>,Ed}}{M_{N,csm,<s>,Rd}} = \frac{<m>}{<c>} = <v> "
            + (r"\le" if ok else r"\gt")
            + r" 1 \;\Rightarrow\; \text{<k>}",
            s=sym,
            m=moment,
            c=capacity,
            v=criterion,
            k="satisfied" if ok else "not satisfied",
        ),
        code(f"{code_b641}(1), Formula ({formula.value})"),
    )
    return finish(formula, criterion, ok, False)
