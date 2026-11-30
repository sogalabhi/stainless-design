"""7.4.3.5: CSM strain limits for the plastic zone method (EN 1993-1-4:2025).

For doubly-symmetric I-sections and rectangular hollow sections the plastic zone method may be
used with CSM strain limits in place of cross-section checks (7.4.3.5(1)). As printed:

    (7.7)   F_d / F_Rd <= 1                     F_Rd = F_Rk / γ_M1
    (7.8)   ε_Ed / ε_csm <= 1,0
    (7.9)   ε_csm / ε_y = 0,25 / λ^3,6 + 0,002 / ε_y  <= Ω                  for λ_p,cs <= 0,68
            ε_csm / ε_y = (1 − 0,222 / λ^1,050) (1 / λ^1,050)
                          + 0,002 (σ / f_y)^n / ε_y                   for 0,68 < λ_p,cs <= 1,00
    (7.10)  ε_Ed / (ρ_csm ε_csm) <= 1
    (7.11)  ρ_csm = 1 for V_Ed <= 0,5 V_pl,Rd;  0,5 / (0,5 + ρ) for V_Ed > 0,5 V_pl,Rd
    (7.12)  ρ = (2 V_Ed / V_pl,Rd − 1)²

ε_csm is Formula (B.6) with the upper slenderness limit reduced to λ_p,cs <= 1,0 when a bi-linear
material model is used (7.4.3.3), and Formula (7.9) for the rounded two-stage Ramberg-Osgood model
(7.4.3.4). Ω is a project parameter (15 unless the National Annex differs); n is Table 9.1; σ is
the maximum compressive stress.

Readings of the text (also written into the notes of the result):
* Formula (7.9) prints only "<= Ω" as the cap, but the where-list names C₁ (Table B.1). The cap
  used is min{Ω ; C₁ε_u/ε_y} in both models, as in B.6; this is never above the printed cap.
* The criteria (7.7), (7.8), (7.10) are printed in the standard, so each is reported as satisfied
  or not satisfied. They are not a design verdict of this program.
* ε_Ed is typed by the user, already averaged over L_b,cs where they use 7.4.3.5(4)-(5); or the
  user types L_b,cs and the maximum strain of each element, and ε_Ed is the average over the
  elements wholly within L_b,cs, taken where it is greatest (see `average_strain`). L_b,cs is typed
  in both cases: the standard says "numerically or according to [10]", which is not in its text.
* 7.4.3.3(4) and 7.4.3.4(3): with methods M4 and M5 the modulus E = 191 000 N/mm² (fifth
  percentile) is required. The user's E is never replaced: a note and a warning say so.

Units: N, mm, N/mm². Strains are dimensionless.
"""

import itertools
import math
from dataclasses import dataclass
from enum import Enum

from stainless_csm.core import units
from stainless_csm.core.decision import DecisionStep
from stainless_csm.core.errors import InvalidMaterialError, InvalidSectionError, NotApplicableError
from stainless_csm.core.latex import tex
from stainless_csm.core.trace import CalcStep, CalcTrace, Source, code, user_input
from stainless_csm.csm.deformation_capacity import LIMITS, SectionFamily, raw_ratio, strain_cap
from stainless_csm.data.repository import strain_hardening_exponent_for
from stainless_csm.material_models.csm_bilinear import CSMBilinearModel

_CLAUSE = "7.4.3.5"
SWITCH = LIMITS[SectionFamily.FLAT_PLATES].switch  # 0,68
UPPER_LIMIT = 1.0  # 7.4.3.5(3): λ_p,cs <= 1,0 for the plastic zone method
TERM = 0.002  # the 0,002 of the Ramberg-Osgood proof strain in Formula (7.9)

SCOPE_SECTIONS = ("I-section", "rectangular hollow section")
PLASTIC_HINGE_NOTE = (
    "7.4.3.2(5): the CSM of Annex B shall not be used for the cross-section resistance when the "
    "plastic hinge method is used for the structural analysis. These strain limits are for the "
    "plastic zone method only."
)
BAND_NOTE = (
    "ε_csm is the strain limit of 7.4.3.5(3). ε_Ed is your value from the plastic zone analysis; "
    "7.4.3.5(4)-(5) allow it to be averaged over the elastic critical local buckling "
    "half-wavelength L_b,cs, with an element length of at most L_b,cs. Type the averaged value, "
    "or give L_b,cs and the maximum strain of each element and the program averages."
)
AVERAGE_NOTE = (
    "ε_Ed is the average of the element strains you gave, over the elements that lie wholly within "
    "a length L_b,cs (7.4.3.5(4), (5)), taken where that average is greatest along the member. "
    "L_b,cs is your input: the standard says it may be determined numerically or according to "
    "[10], which is not in the standard's text, so its source is outside this program."
)
E_FIFTH_PERCENTILE = (
    191_000.0  # 7.4.3.3(4), 7.4.3.4(3): N/mm², the characteristic (fifth percentile)
)
CAP_NOTE = (
    "Formula (7.9) prints the cap Ω only; its where-list also names C₁ (Table B.1). The cap used "
    "is min{Ω ; C₁ε_u/ε_y}, the same cap as Formula (B.6), which is never above the printed one."
)
CRITERIA_NOTE = (
    "Formulae (7.7), (7.8) and (7.10) are criteria printed in 7.4.3.5; satisfied or not satisfied "
    "reports that criterion of the standard, not a design verdict of this program."
)


class AnalysisMethod(Enum):
    """The method of EN 1993-1-1:2022, 7.2.2 the analysis follows (7.4.3.3(4), 7.4.3.4(3) name M4
    and M5; any other method takes E as in 5.1.5)."""

    M4 = "M4"
    M5 = "M5"
    OTHER = "other"


@dataclass(frozen=True, slots=True)
class StrainElement:
    """One element of the analysis along the member: from `start` to `end` (mm, along the member)
    with the maximum longitudinal compressive strain `strain` in it."""

    start: float
    end: float
    strain: float


@dataclass(frozen=True, slots=True)
class AveragedStrain:
    value: float  # ε_Ed: the greatest average over a length L_b,cs
    count: int  # elements averaged (wholly within the window)
    window_start: float  # the span of the elements averaged, where the average is greatest
    window_end: float
    peak: float  # the largest single element strain, for comparison


def average_strain(l_b_cs: float, elements: tuple[StrainElement, ...]) -> AveragedStrain:
    """7.4.3.5(4), (5): the average of the maximum strain over a length of member equal to L_b,cs,
    over the number of elements that lie wholly within L_b,cs; no element is longer than L_b,cs.

    The elements are taken in order along the member. Each run of neighbouring elements that fits
    wholly within L_b,cs and cannot take another neighbour without exceeding it is one window; its
    strains are averaged, and the greatest average over the windows is ε_Ed (the strain "at each
    cross-section" is checked, so the governing window governs). Runs that are not full (a window
    of L_b,cs that holds fewer elements than fit) are not averaged: they would only pick the peak.
    """
    if not math.isfinite(l_b_cs) or l_b_cs <= 0:
        raise InvalidSectionError(f"L_b,cs must be a positive number, got {l_b_cs!r}.")
    if not elements:
        raise InvalidSectionError("Give at least one element (start, end, strain) with L_b,cs.")
    tol = 1e-9 * l_b_cs
    for el in elements:
        if not all(math.isfinite(x) for x in (el.start, el.end, el.strain)):
            raise InvalidSectionError("Element positions and strains must be finite numbers.")
        if el.end <= el.start:
            raise InvalidSectionError(
                f"An element must end after it starts, got {el.start:g} to {el.end:g}."
            )
        if el.strain < 0:
            raise InvalidSectionError(
                f"An element strain must be zero or positive (compressive), got {el.strain!r}."
            )
        if el.end - el.start > l_b_cs + tol:
            raise InvalidSectionError(
                f"An element of length {el.end - el.start:g} is longer than L_b,cs = {l_b_cs:g}: "
                "7.4.3.5(5) requires a maximum element length equal to L_b,cs."
            )
    ordered = sorted(elements, key=lambda el: el.start)
    for before, after in itertools.pairwise(ordered):
        if after.start < before.end - tol:
            raise InvalidSectionError(
                f"Elements overlap: one ends at {before.end:g}, the next starts at {after.start:g}."
            )
    best: AveragedStrain | None = None
    peak = max(el.strain for el in ordered)
    for i, first in enumerate(ordered):
        j = i
        while j + 1 < len(ordered) and ordered[j + 1].end - first.start <= l_b_cs + tol:
            j += 1
        if i > 0 and ordered[j].end - ordered[i - 1].start <= l_b_cs + tol:
            continue  # a neighbour on the left still fits: this run is part of a larger window
        run = ordered[i : j + 1]
        mean = sum(el.strain for el in run) / len(run)
        if best is None or mean > best.value:
            best = AveragedStrain(mean, len(run), first.start, ordered[j].end, peak)
    assert best is not None  # the first element always starts a run
    return best


class MaterialRoute(Enum):
    BILINEAR = "bilinear"  # 7.4.3.3, Formula (B.6) with the upper limit 1,0
    RAMBERG_OSGOOD = "ramberg_osgood"  # 7.4.3.4, Formula (7.9)


@dataclass(frozen=True, slots=True)
class Criterion:
    """One printed criterion: the quantity, its limit, and whether it is satisfied."""

    clause: str  # "7.7", "7.8" or "7.10"
    label: str
    ratio: float
    limit: float
    satisfied: bool


@dataclass(frozen=True, slots=True)
class PlasticZoneInput:
    model: CSMBilinearModel
    slenderness: float  # λ_p,cs, from B.5
    omega: float  # Ω
    route: MaterialRoute
    # ε_Ed, the maximum compressive strain: typed (averaged where wished), or None with l_b_cs
    # and elements, and the program averages (7.4.3.5(4), (5))
    eps_ed: float | None
    sigma: float | None = None  # σ, the maximum compressive stress (Ramberg-Osgood only), N/mm²
    v_ed: float | None = None  # V_Ed, N (both or neither with v_pl_rd)
    v_pl_rd: float | None = None  # V_pl,Rd, N
    f_d: float | None = None  # F_d (all of f_d, f_rk, gamma_m1 or none)
    f_rk: float | None = None  # F_Rk
    gamma_m1: float | None = None  # γ_M1
    l_b_cs: float | None = None  # L_b,cs, typed (its source is outside the standard's text)
    elements: tuple[StrainElement, ...] = ()
    analysis_method: AnalysisMethod | None = None  # M4 or M5 require E = 191 000 N/mm²

    def __post_init__(self) -> None:
        for name, value in (("λ_p,cs", self.slenderness), ("Ω", self.omega)):
            if not math.isfinite(value) or value <= 0:
                raise InvalidSectionError(f"{name} must be a positive number, got {value!r}.")
        averaging = self.l_b_cs is not None or bool(self.elements)
        if self.eps_ed is not None and averaging:
            raise InvalidSectionError(
                "Give ε_Ed, or L_b,cs with the element strains to average, not both."
            )
        if self.eps_ed is None and not averaging:
            raise InvalidSectionError("Give ε_Ed, or L_b,cs with the element strains to average.")
        if self.eps_ed is None and (self.l_b_cs is None or not self.elements):
            raise InvalidSectionError("Averaging needs both L_b,cs and the element strains.")
        if self.eps_ed is not None and (not math.isfinite(self.eps_ed) or self.eps_ed < 0):
            raise InvalidSectionError(f"ε_Ed must be zero or positive, got {self.eps_ed!r}.")
        if self.route is MaterialRoute.RAMBERG_OSGOOD and (
            self.sigma is None or not math.isfinite(self.sigma) or self.sigma <= 0
        ):
            raise InvalidMaterialError(
                "The Ramberg-Osgood route (7.4.3.4, Formula 7.9) needs σ, the maximum compressive "
                "stress, as a positive number."
            )
        if (self.v_ed is None) != (self.v_pl_rd is None):
            raise InvalidSectionError("Give V_Ed and V_pl,Rd together, or neither.")
        if self.v_ed is not None and self.v_pl_rd is not None:
            if not math.isfinite(self.v_ed) or self.v_ed < 0:
                raise InvalidSectionError(f"V_Ed must be zero or positive, got {self.v_ed!r}.")
            if not math.isfinite(self.v_pl_rd) or self.v_pl_rd <= 0:
                raise InvalidSectionError(f"V_pl,Rd must be positive, got {self.v_pl_rd!r}.")
        given = [x is not None for x in (self.f_d, self.f_rk, self.gamma_m1)]
        if any(given) and not all(given):
            raise InvalidSectionError("Give F_d, F_Rk and γ_M1 together, or none of them.")
        if (
            self.f_d is not None
            and self.f_rk is not None
            and self.gamma_m1 is not None
            and (self.f_d < 0 or self.f_rk <= 0 or self.gamma_m1 <= 0)
        ):
            raise InvalidSectionError("F_d must be >= 0; F_Rk and γ_M1 must be positive.")


@dataclass(frozen=True, slots=True)
class PlasticZoneResult:
    route: MaterialRoute
    slenderness: float
    upper_limit: float  # 1,0
    zone: str  # "stocky" (λ <= 0,68) or "slender"
    cap: float
    capped: bool
    strain_ratio: float  # ε_csm / ε_y
    strain: float  # ε_csm
    n: float | None  # Table 9.1, Ramberg-Osgood only
    strain_check: Criterion  # (7.8)
    shear_check: Criterion | None  # (7.10); None = not checked
    rho: float | None  # (7.12); None when V_Ed <= 0,5 V_pl,Rd or not checked
    rho_csm: float | None  # (7.11); None = not checked
    resistance_check: Criterion | None  # (7.7); None = not checked
    f_rd: float | None
    notes: tuple[str, ...]
    trace: CalcTrace
    decision_path: tuple[DecisionStep, ...]
    eps_ed: float = 0.0  # ε_Ed as used (typed, or averaged)
    averaged: AveragedStrain | None = None  # set when ε_Ed was averaged over L_b,cs
    warnings: tuple[str, ...] = ()  # 7.4.3.3(4), 7.4.3.4(3): E differs from 191 000 for M4, M5


class CSMPlasticZone:
    def __init__(self, data: PlasticZoneInput) -> None:
        self._d = data

    def calculate(self) -> PlasticZoneResult:
        d, model = self._d, self._d.model
        lam, omega = d.slenderness, d.omega
        eps_y, fy = model.yield_strain, model.material.fy
        if lam > UPPER_LIMIT:
            raise NotApplicableError(
                f"The cross-section is too slender for the CSM strain limits of 7.4.3.5: "
                f"relative slenderness {lam:.3f} is above the limit {UPPER_LIMIT:g} "
                "(7.4.3.5(3)). Use the cross-section resistance of 8.2 with Class 4 effective "
                "widths."
            )
        bilinear = d.route is MaterialRoute.BILINEAR
        stocky = lam <= SWITCH
        cap, _ = strain_cap(model, omega)
        trace = CalcTrace(model.trace.steps)
        dimless = units.DIMENSIONLESS

        def step(
            symbol: str,
            description: str,
            clause: str,
            formula: str,
            substituted: str,
            value: float,
            unit: str,
            latex: str,
            source: Source,
        ) -> None:
            trace.add(
                CalcStep(
                    symbol, description, clause, formula, substituted, value, unit, latex, source
                )
            )

        step(
            "λ_p,cs,max",
            f"upper slenderness limit of the plastic zone method; λ_p,cs = {lam:.4g} is within it",
            _CLAUSE,
            "1,0",
            f"{lam:.6g} <= {UPPER_LIMIT:g}",
            UPPER_LIMIT,
            dimless,
            tex(r"\bar\lambda_{p,cs} = <v> \le <u>", v=lam, u=UPPER_LIMIT),
            code("7.4.3.5(3), upper slenderness limit reduced to 1,0"),
        )
        step(
            "min(Ω, C₁ε_u/ε_y)",
            "cap on the strain ratio, the smaller of the project parameter Ω and the material "
            "ductility limit",
            _CLAUSE,
            "min{Ω ; C₁ε_u / ε_y}",
            f"min{{{omega:g} ; {model.strain_limit_ratio_c1:.6g}}}",
            cap,
            dimless,
            tex(
                r"\min\left\{\Omega;\ \frac{C_1\varepsilon_u}{\varepsilon_y}\right\} = "
                r"\min\{<om>;\ <c1>\} = <v>",
                om=omega,
                c1=model.strain_limit_ratio_c1,
                v=cap,
            ),
            code("7.4.3.5(3), Formulae (B.6) and (7.9); Ω (typed), 15 unless the National Annex"),
        )

        n: float | None = None
        sigma = d.sigma
        if bilinear:
            raw = raw_ratio(SectionFamily.FLAT_PLATES, lam)
            ratio = min(raw, cap) if stocky else raw
            formula_label = "B.6"
        else:
            assert sigma is not None
            n = strain_hardening_exponent_for(model.material.family)
            step(
                "n",
                f"strain hardening exponent for {model.material.family.value} steel (Table 9.1)",
                _CLAUSE,
                "Table 9.1",
                f"{n:g}",
                n,
                dimless,
                tex(r"n = <v>", v=n),
                code("Table 9.1, with 7.4.3.5(3)"),
            )
            step(
                "σ",
                "maximum compressive stress (typed)",
                _CLAUSE,
                "input",
                f"{sigma:g}",
                sigma,
                units.STRESS,
                tex(r"\sigma = <v>\,\mathrm{N/mm^2}", v=sigma),
                user_input(),
            )
            extra = TERM / eps_y if stocky else TERM * (sigma / fy) ** n / eps_y
            base = (
                0.25 / lam**3.6 if stocky else raw_ratio(SectionFamily.FLAT_PLATES, lam)
            )  # the B.6 part
            raw = base + extra
            ratio = min(raw, cap) if stocky else raw
            formula_label = "7.9"
        capped = stocky and raw > cap

        if bilinear:
            sub = (
                f"min{{{raw:.6g} ; {cap:.6g}}}"
                if stocky
                else f"(1 − 0,222/{lam:.6g}^1,05) / {lam:.6g}^1,05"
            )
            formula = "min{0,25 / λ^3,6 ; cap}" if stocky else "(1 − 0,222 / λ^1,05) (1 / λ^1,05)"
            ltx = (
                r"\frac{\varepsilon_{csm}}{\varepsilon_y} = \min\left\{\frac{0{,}25}"
                r"{\bar\lambda_{p,cs}^{3{,}6}};\ \text{cap}\right\} = <v>"
                if stocky
                else r"\frac{\varepsilon_{csm}}{\varepsilon_y} = "
                r"\left(1-\frac{0{,}222}{\bar\lambda_{p,cs}^{1{,}05}}\right)"
                r"\frac{1}{\bar\lambda_{p,cs}^{1{,}05}} = <v>"
            )
            src = code("7.4.3.3 and 7.4.3.5(3), Formula (B.6) with the upper limit 1,0")
        else:
            assert n is not None and sigma is not None
            if stocky:
                formula = "min{0,25 / λ^3,6 + 0,002 / ε_y ; cap}"
                sub = f"min{{0,25/{lam:.6g}^3,6 + 0,002/{eps_y:.6g} = {raw:.6g} ; {cap:.6g}}}"
                ltx = (
                    r"\frac{\varepsilon_{csm}}{\varepsilon_y} = \min\left\{\frac{0{,}25}"
                    r"{\bar\lambda_{p,cs}^{3{,}6}} + \frac{0{,}002}{\varepsilon_y};\ "
                    r"\text{cap}\right\} = <v>"
                )
            else:
                formula = "(1 − 0,222/λ^1,05)(1/λ^1,05) + 0,002 (σ/f_y)^n / ε_y"
                sub = f"{base:.6g} + 0,002 × ({sigma:g}/{fy:g})^{n:g} / {eps_y:.6g} = {raw:.6g}"
                ltx = (
                    r"\frac{\varepsilon_{csm}}{\varepsilon_y} = "
                    r"\left(1-\frac{0{,}222}{\bar\lambda_{p,cs}^{1{,}05}}\right)"
                    r"\frac{1}{\bar\lambda_{p,cs}^{1{,}05}} + "
                    r"\frac{0{,}002(\sigma/f_y)^n}{\varepsilon_y} = <v>"
                )
            src = code("7.4.3.4 and 7.4.3.5(3), Formula (7.9)")
        step(
            "ε_csm/ε_y",
            f"CSM strain limit ratio (Formula {formula_label}, "
            + ("capped" if capped else "not capped")
            + ")",
            _CLAUSE,
            formula,
            sub,
            ratio,
            dimless,
            tex(ltx, v=ratio),
            src,
        )
        eps_csm = ratio * eps_y
        step(
            "ε_csm",
            "CSM strain limit",
            _CLAUSE,
            "(ε_csm / ε_y) × ε_y",
            f"{ratio:.6g} × {eps_y:.6g}",
            eps_csm,
            dimless,
            tex(
                r"\varepsilon_{csm} = \frac{\varepsilon_{csm}}{\varepsilon_y}\varepsilon_y = "
                r"<r> \times <ey> = <v>",
                r=ratio,
                ey=eps_y,
                v=eps_csm,
            ),
            code("7.4.3.5(3)"),
        )

        averaged: AveragedStrain | None = None
        if d.eps_ed is not None:
            eps_ed = d.eps_ed
        else:
            assert d.l_b_cs is not None
            averaged = average_strain(d.l_b_cs, d.elements)
            eps_ed = averaged.value
            step(
                "L_b,cs",
                "elastic critical local buckling half-wavelength (typed; its source is outside "
                "the standard's text)",
                "7.4.3.5(4)",
                "input",
                f"{d.l_b_cs:g}",
                d.l_b_cs,
                units.LENGTH,
                tex(r"L_{b,cs} = <v>\,\mathrm{mm}", v=d.l_b_cs),
                user_input("Entered by the user; 7.4.3.5(4): numerically or according to [10]"),
            )
            step(
                "ε_Ed",
                f"maximum compressive strain averaged over L_b,cs: {averaged.count} element(s) "
                f"wholly within the window {averaged.window_start:g} to {averaged.window_end:g} "
                f"mm, where the average is greatest (largest single element {averaged.peak:.6g})",
                "7.4.3.5(4)",
                "mean of the element strains within L_b,cs",
                f"mean of {averaged.count} element strain(s) = {averaged.value:.6g}",
                eps_ed,
                dimless,
                tex(
                    r"\varepsilon_{Ed} = \frac{1}{n}\sum \varepsilon_i = <v>",
                    v=eps_ed,
                ),
                code("7.4.3.5(4), (5); element strains and L_b,cs typed"),
            )

        r78 = eps_ed / eps_csm
        strain_check = Criterion("7.8", "ε_Ed / ε_csm", r78, 1.0, r78 <= 1.0)
        step(
            "ε_Ed/ε_csm",
            "strain criterion: " + ("satisfied" if strain_check.satisfied else "not satisfied"),
            _CLAUSE,
            "ε_Ed / ε_csm ≤ 1,0",
            f"{eps_ed:.6g} / {eps_csm:.6g}",
            r78,
            dimless,
            tex(
                r"\frac{\varepsilon_{Ed}}{\varepsilon_{csm}} = \frac{<e>}{<c>} = <v> \le 1{,}0",
                e=eps_ed,
                c=eps_csm,
                v=r78,
            ),
            code("7.4.3.5(3), Formula (7.8); ε_Ed typed"),
        )

        shear_check: Criterion | None = None
        rho: float | None = None
        rho_csm: float | None = None
        above_half = False
        if d.v_ed is not None and d.v_pl_rd is not None:
            v_ratio = d.v_ed / d.v_pl_rd
            above_half = d.v_ed > 0.5 * d.v_pl_rd
            if above_half:
                rho = (2 * v_ratio - 1) ** 2
                rho_csm = 0.5 / (0.5 + rho)
                step(
                    "ρ",
                    "shear reduction parameter",
                    _CLAUSE,
                    "(2 V_Ed / V_pl,Rd − 1)²",
                    f"(2 × {v_ratio:.6g} − 1)²",
                    rho,
                    dimless,
                    tex(
                        r"\rho = \left(\frac{2V_{Ed}}{V_{pl,Rd}} - 1\right)^2 = "
                        r"(2 \times <r> - 1)^2 = <v>",
                        r=v_ratio,
                        v=rho,
                    ),
                    code("7.4.3.5(6), Formula (7.12)"),
                )
            else:
                rho_csm = 1.0
            step(
                "ρ_csm",
                "reduction of the strain limit for shear"
                + (" (V_Ed above 0,5 V_pl,Rd)" if above_half else " (V_Ed <= 0,5 V_pl,Rd)"),
                _CLAUSE,
                "0,5 / (0,5 + ρ)" if above_half else "1",
                f"0,5 / (0,5 + {rho:.6g})" if above_half and rho is not None else "1",
                rho_csm,
                dimless,
                tex(
                    r"\rho_{csm} = \frac{0{,}5}{0{,}5 + \rho} = <v>"
                    if above_half
                    else r"\rho_{csm} = 1",
                    v=rho_csm,
                ),
                code("7.4.3.5(6), Formula (7.11)"),
            )
            r710 = eps_ed / (rho_csm * eps_csm)
            shear_check = Criterion("7.10", "ε_Ed / (ρ_csm ε_csm)", r710, 1.0, r710 <= 1.0)
            step(
                "ε_Ed/(ρ_csm ε_csm)",
                "bending-shear criterion: "
                + ("satisfied" if shear_check.satisfied else "not satisfied"),
                _CLAUSE,
                "ε_Ed / (ρ_csm ε_csm) ≤ 1",
                f"{eps_ed:.6g} / ({rho_csm:.6g} × {eps_csm:.6g})",
                r710,
                dimless,
                tex(
                    r"\frac{\varepsilon_{Ed}}{\rho_{csm}\varepsilon_{csm}} = "
                    r"\frac{<e>}{<p> \times <c>} = <v> \le 1",
                    e=eps_ed,
                    p=rho_csm,
                    c=eps_csm,
                    v=r710,
                ),
                code("7.4.3.5(6), Formula (7.10); V_Ed and V_pl,Rd typed"),
            )

        resistance_check: Criterion | None = None
        f_rd: float | None = None
        if d.f_d is not None and d.f_rk is not None and d.gamma_m1 is not None:
            f_rd = d.f_rk / d.gamma_m1
            r77 = d.f_d / f_rd
            resistance_check = Criterion("7.7", "F_d / F_Rd", r77, 1.0, r77 <= 1.0)
            step(
                "F_Rd",
                "design resistance of the structure",
                _CLAUSE,
                "F_Rk / γ_M1",
                f"{d.f_rk:g} / {d.gamma_m1:g}",
                f_rd,
                units.FORCE,
                tex(
                    r"F_{Rd} = \frac{F_{Rk}}{\gamma_{M1}} = \frac{<f>}{<g>} = <v>\,\mathrm{N}",
                    f=d.f_rk,
                    g=d.gamma_m1,
                    v=f_rd,
                ),
                code("7.4.3.5(2); F_Rk and γ_M1 typed"),
            )
            step(
                "F_d/F_Rd",
                "structure criterion: "
                + ("satisfied" if resistance_check.satisfied else "not satisfied"),
                _CLAUSE,
                "F_d / F_Rd ≤ 1",
                f"{d.f_d:g} / {f_rd:.6g}",
                r77,
                dimless,
                tex(
                    r"\frac{F_d}{F_{Rd}} = \frac{<a>}{<b>} = <v> \le 1",
                    a=d.f_d,
                    b=f_rd,
                    v=r77,
                ),
                code("7.4.3.5(2), Formula (7.7)"),
            )

        notes = [PLASTIC_HINGE_NOTE, AVERAGE_NOTE if averaged is not None else BAND_NOTE]
        notes.append(CRITERIA_NOTE)
        warnings: list[str] = []
        e_used = model.material.elastic_modulus
        clause_e = "7.4.3.3(4)" if bilinear else "7.4.3.4(3)"
        quote = (
            f"{clause_e}: with methods M4 and M5 the modulus of elasticity should be taken as the "
            "characteristic (fifth percentile) value E = 191 000 N/mm²; for other methods as "
            "given in 5.1.5."
        )
        if d.analysis_method in (AnalysisMethod.M4, AnalysisMethod.M5):
            method = d.analysis_method.value
            if e_used == E_FIFTH_PERCENTILE:
                notes.append(
                    f"{quote} Your method is {method} and your E is {e_used:g} N/mm²: as required."
                )
            else:
                warnings.append(
                    f"{quote} Your method is {method} but your E is {e_used:g} N/mm², not "
                    f"191 000: ε_y = f_y / E and every result here use your E. "
                    f"Nothing was replaced; give E = 191 000 N/mm²."
                )
        elif d.analysis_method is AnalysisMethod.OTHER:
            notes.append(f"{quote} Your method is another one: E is as in 5.1.5 (your input).")
        else:
            notes.append(
                f"{quote} The method of your analysis was not given: if it is M4 or M5, "
                f"E must be 191 000 N/mm² (yours is {e_used:g})."
            )
        if not bilinear:
            notes.append(CAP_NOTE)
        if shear_check is None:
            notes.append("Formula (7.10) was not checked: V_Ed and V_pl,Rd were not given.")
        elif d.v_ed is not None and d.v_pl_rd is not None and d.v_ed > d.v_pl_rd:
            notes.append("V_Ed is above V_pl,Rd: the shear resistance is exceeded.")
        if resistance_check is None:
            notes.append("Formula (7.7) was not checked: F_d, F_Rk and γ_M1 were not given.")
        notes.append(
            "The structure's resistance F_Rk is taken at the peak load factor of the analysis "
            "or where the CSM strain limit is first reached, whichever is lesser (7.4.3.5(2)): "
            "find that load factor in your analysis."
        )

        route_answer = (
            "Bilinear model (7.4.3.3): Formula (B.6) with the upper limit reduced to 1,0"
            if bilinear
            else f"Ramberg-Osgood model (7.4.3.4): Formula (7.9) with n = {n:g} (Table 9.1)"
        )
        path = [
            DecisionStep(
                "Is the section a doubly-symmetric I-section or a rectangular hollow section?",
                "Yes: the CSM strain limits apply",
                "7.4.3.5(1)",
                code("7.4.3.5(1)"),
            ),
            DecisionStep(
                "Which material model does the plastic zone analysis use?",
                route_answer,
                "7.4.3.3, 7.4.3.4",
                user_input("Your choice of material model in the analysis"),
            ),
            DecisionStep(
                f"Is the slenderness within 1,0? (λ_p,cs = {lam:.3f})",
                "Yes: the strain limit applies",
                "7.4.3.5(3)",
                code("7.4.3.5(3)"),
            ),
            DecisionStep(
                f"Is the slenderness above 0,68? (λ_p,cs = {lam:.3f})",
                (
                    f"No: stocky branch, capped at {cap:.4g}"
                    + (" (the cap governs)" if capped else " (the cap does not govern)")
                    if stocky
                    else "Yes: slender branch, no cap"
                ),
                formula_label,
                code("7.4.3.5(3), Formula (" + formula_label + ")"),
            ),
        ]
        if d.analysis_method is not None:
            m4_m5 = d.analysis_method in (AnalysisMethod.M4, AnalysisMethod.M5)
            path.append(
                DecisionStep(
                    "Does the analysis follow method M4 or M5 (EN 1993-1-1:2022, 7.2.2)?",
                    (
                        f"Yes ({d.analysis_method.value}): E = 191 000 N/mm² is required; yours is "
                        f"{e_used:g}"
                        if m4_m5
                        else "No: E is as given in 5.1.5"
                    ),
                    "7.4.3.3(4), 7.4.3.4(3)",
                    user_input("Your choice of analysis method"),
                )
            )
        if shear_check is None:
            path.append(
                DecisionStep(
                    "Is bending with shear checked (V_Ed and V_pl,Rd given)?",
                    "No: Formula (7.10) is not checked",
                    "7.4.3.5(6)",
                    code("7.4.3.5(6)"),
                )
            )
        else:
            path.append(
                DecisionStep(
                    "Is V_Ed above 0,5 V_pl,Rd?",
                    (
                        f"Yes: ρ_csm = 0,5/(0,5 + ρ) = {rho_csm:.4g}"
                        if above_half and rho_csm is not None
                        else "No: ρ_csm = 1"
                    ),
                    "7.4.3.5(6), 7.11",
                    code("7.4.3.5(6), Formula (7.11)"),
                )
            )
        return PlasticZoneResult(
            route=d.route,
            slenderness=lam,
            upper_limit=UPPER_LIMIT,
            zone="stocky" if stocky else "slender",
            cap=cap,
            capped=capped,
            strain_ratio=ratio,
            strain=eps_csm,
            n=n,
            strain_check=strain_check,
            shear_check=shear_check,
            rho=rho,
            rho_csm=rho_csm,
            resistance_check=resistance_check,
            f_rd=f_rd,
            notes=tuple(notes),
            trace=trace,
            decision_path=tuple(path),
            eps_ed=eps_ed,
            averaged=averaged,
            warnings=tuple(warnings),
        )
