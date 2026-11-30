"""9.1 and 9.2: serviceability, the secant modulus for deflections (EN 1993-1-4:2025).

As printed:

    (9.1)  E_s,ser = (E_s,1 + E_s,2) / 2
           E_s,1 is the secant modulus for the stress σ_1 in the tension flange;
           E_s,2 is the secant modulus for the stress σ_2 in the compression flange.
    (9.2)  E_s,i = E / (1 + 0,002 (E / σ_i,Ed,ser) (σ_i,Ed,ser / f_y)^n)          i = 1 or 2
    Table 9.1: n = 14 ferritic, 7 austenitic, 8 duplex.

9.2(4): deflections should be estimated using the secant modulus E_s,ser for the stresses under
the load combination of the serviceability limit state. 9.2(8): the variation along the member may
be neglected and the minimum E_s,ser (for the largest σ_1 and σ_2 in the member) used throughout.
NOTE to 9.2: this is conservative where a stress σ_i,Ed,ser is above 0,65 f_y.

9.1(3) to (6): where visual distortion of the cross-section is unacceptable, the compressive stress
σ_com,Ed,ser at the serviceability load should be limited to the elastic critical local buckling
stress σ_cr,cs and the elastic critical distortional buckling stress σ_cr,dist of the full
cross-section. σ_cr,cs may be the most slender plate by Formula (B.9) (9.1(4)) or Formula (B.11)
for a circular hollow section (9.1(5)). σ_cr,dist is typed: for stiffeners 9.1(6) refers to
EN 1993-1-3:2024, 7.6.3, which is not in this standard.

What the standard does NOT give: a formula for the deflection itself. 9.2(4) says to use E_s,ser
where the deflection analysis would use E. The optional deflection below is therefore DERIVED: the
deflection you computed with E, multiplied by E / E_s,ser, which is exact where the deflection is
inversely proportional to the modulus (a member of uniform stiffness, as in all textbook
deflection formulae). The effective moment of inertia of 9.2(2) is yours: it is in the
deflection you type.

Units: N, mm, N/mm². A stress is typed as a magnitude (zero or more): tension for σ_1, compression
for σ_2. At σ_i = 0 Formula (9.2) tends to E (the term (σ/f_y)^n / σ goes to zero for n > 1), so
E_s,i = E is used.
"""

import math
from dataclasses import dataclass

from stainless_csm.core import units
from stainless_csm.core.decision import DecisionStep
from stainless_csm.core.errors import InvalidSectionError
from stainless_csm.core.latex import tex
from stainless_csm.core.trace import CalcStep, CalcTrace, Source, SourceKind, code, user_input
from stainless_csm.csm.plastic_zone import Criterion
from stainless_csm.data.repository import strain_hardening_exponent_for
from stainless_csm.materials.material import Material

_TERM = 0.002  # the 0,002 of Formula (9.2)
LIMIT_FRACTION = 0.65  # the NOTE to 9.2: conservative where σ_i,Ed,ser > 0,65 f_y

CONSERVATIVE_NOTE = (
    "NOTE to 9.2: the secant modulus gives a conservative deflection where a stress "
    "σ_i,Ed,ser is above 0,65 f_y; more accurate expressions for typical loadings are in [13] "
    "of the standard, which this program does not hold."
)
DEFLECTION_NOTE = (
    "9.2(4) says to estimate deflections with the secant modulus E_s,ser; it prints no formula "
    "for the deflection itself. The deflection shown is the one you typed (computed with E) "
    "multiplied by E / E_s,ser: this scaling is not printed in the standard, and is exact only "
    "where the deflection is inversely proportional to the modulus."
)
MINIMUM_NOTE = (
    "9.2(8): you may neglect the variation of E_s,ser along the member and use its minimum "
    "(for the largest σ_1,Ed,ser and σ_2,Ed,ser in the member) throughout. Type those largest "
    "stresses to follow it."
)
EFFECTIVE_NOTE = (
    "9.2(1) to (3): the effectiveness of the cross-section (the effective moment of inertia of "
    "EN 1993-1-3:2024, 9.1(2), based on E; shear lag by EN 1993-1-5:2024, 5.2.1) belongs in the "
    "deflection you type. Those clauses are not in EN 1993-1-4 and are not built here."
)
DISTORTION_NOTE = (
    "9.1(3): σ_cr,cs is by 9.1(4) the critical stress of the most slender plate (Formula B.9), "
    "which is conservative, or by 9.1(5) Formula (B.11) for a tube, or your numerical value. "
    "σ_cr,dist is your value (numerical, or for stiffeners EN 1993-1-3:2024, 7.6.3, which is "
    "outside this standard); without it the distortional limit is not checked."
)


@dataclass(frozen=True, slots=True)
class DeflectionInput:
    material: Material
    sigma_1: float  # σ_1,Ed,ser, tension flange stress magnitude, N/mm²
    sigma_2: float  # σ_2,Ed,ser, compression flange stress magnitude, N/mm²
    deflection_e: float | None = None  # a deflection computed with E, mm (any length unit)
    sigma_com: float | None = None  # σ_com,Ed,ser, N/mm², for the 9.1(3) check
    sigma_cr_cs: float | None = None  # σ_cr,cs, N/mm² (from B.9, B.11 or typed)
    sigma_cr_cs_label: str = ""  # where σ_cr,cs comes from
    sigma_cr_dist: float | None = None  # σ_cr,dist, N/mm², typed

    def __post_init__(self) -> None:
        for name, value in (("σ_1,Ed,ser", self.sigma_1), ("σ_2,Ed,ser", self.sigma_2)):
            if not math.isfinite(value) or value < 0:
                raise InvalidSectionError(
                    f"{name} must be zero or positive (type the magnitude), got {value!r}."
                )
        if self.deflection_e is not None and (
            not math.isfinite(self.deflection_e) or self.deflection_e < 0
        ):
            raise InvalidSectionError(
                f"The deflection computed with E must be zero or positive, got "
                f"{self.deflection_e!r}."
            )
        if self.sigma_com is not None:
            if not math.isfinite(self.sigma_com) or self.sigma_com < 0:
                raise InvalidSectionError(
                    f"σ_com,Ed,ser must be zero or positive, got {self.sigma_com!r}."
                )
            if (
                self.sigma_cr_cs is None
                or not math.isfinite(self.sigma_cr_cs)
                or (self.sigma_cr_cs <= 0)
            ):
                raise InvalidSectionError(
                    "The visual distortion check (9.1(3)) needs σ_cr,cs as a positive number."
                )
        if self.sigma_cr_dist is not None and (
            self.sigma_com is None
            or not math.isfinite(self.sigma_cr_dist)
            or self.sigma_cr_dist <= 0
        ):
            raise InvalidSectionError(
                "σ_cr,dist must be a positive number and goes with σ_com,Ed,ser."
            )


@dataclass(frozen=True, slots=True)
class DeflectionResult:
    n: float  # Table 9.1
    e_s_1: float  # Formula (9.2) for σ_1
    e_s_2: float  # Formula (9.2) for σ_2
    e_s_ser: float  # Formula (9.1)
    ratio: float  # E_s,ser / E
    deflection: float | None  # deflection_e × E / E_s,ser
    local_check: Criterion | None  # σ_com,Ed,ser / σ_cr,cs <= 1 (9.1(3))
    distortional_check: Criterion | None  # σ_com,Ed,ser / σ_cr,dist <= 1 (9.1(3))
    notes: tuple[str, ...]
    trace: CalcTrace
    decision_path: tuple[DecisionStep, ...]


def secant_modulus(sigma: float, fy: float, e: float, n: float) -> float:
    """Formula (9.2): E_s = E / (1 + 0,002 (E / σ) (σ / f_y)^n). At σ = 0 the limit E."""
    if sigma == 0:
        return e
    return float(e / (1 + _TERM * (e / sigma) * (sigma / fy) ** n))


class CSMDeflection:
    """9.2 Formulae (9.1) and (9.2), the derived deflection, and the 9.1(3) stress limits."""

    def __init__(self, data: DeflectionInput) -> None:
        self._d = data

    def calculate(self) -> DeflectionResult:
        d = self._d
        material = d.material
        e, fy = material.elastic_modulus, material.fy
        n = strain_hardening_exponent_for(material.family)
        trace = CalcTrace()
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
            "n",
            f"strain hardening exponent for {material.family.value} steel (Table 9.1)",
            "9.2(7)",
            "Table 9.1",
            f"{n:g}",
            n,
            dimless,
            tex(r"n = <v>", v=n),
            code("9.2(7), Table 9.1"),
        )
        for symbol, label, sigma in (
            ("σ_1,Ed,ser", "tension flange stress at serviceability (typed)", d.sigma_1),
            ("σ_2,Ed,ser", "compression flange stress at serviceability (typed)", d.sigma_2),
        ):
            step(
                symbol,
                label,
                "9.2(5)",
                "input",
                f"{sigma:g}",
                sigma,
                units.STRESS,
                tex(r"\sigma = <v>\,\mathrm{N/mm^2}", v=sigma),
                user_input(),
            )

        moduli: list[float] = []
        for i, sigma in ((1, d.sigma_1), (2, d.sigma_2)):
            e_s = secant_modulus(sigma, fy, e, n)
            moduli.append(e_s)
            if sigma == 0:
                formula = "E (the limit of Formula (9.2) as σ tends to 0)"
                substituted = f"{e:g}"
                latex = tex(r"E_{s,<i>} = E = <v>\,\mathrm{N/mm^2}", i=str(i), v=e_s)
            else:
                formula = "E / (1 + 0,002 (E / σ) (σ / f_y)^n)"
                substituted = (
                    f"{e:g} / (1 + 0,002 × ({e:g} / {sigma:g}) × ({sigma:g} / {fy:g})^{n:g})"
                )
                latex = tex(
                    r"E_{s,<i>} = \frac{E}{1 + 0{,}002\,\dfrac{E}{\sigma_<i>}"
                    r"\left(\dfrac{\sigma_<i>}{f_y}\right)^{n}} = <v>\,\mathrm{N/mm^2}",
                    i=str(i),
                    v=e_s,
                )
            step(
                f"E_s,{i}",
                "secant modulus for the "
                + ("tension" if i == 1 else "compression")
                + " flange stress",
                "9.2(6)",
                formula,
                substituted,
                e_s,
                units.STRESS,
                latex,
                code("9.2(6), Formula (9.2)"),
            )
        e_s_ser = (moduli[0] + moduli[1]) / 2
        step(
            "E_s,ser",
            "secant modulus for deflections",
            "9.2(5)",
            "(E_s,1 + E_s,2) / 2",
            f"({moduli[0]:.6g} + {moduli[1]:.6g}) / 2",
            e_s_ser,
            units.STRESS,
            tex(
                r"E_{s,ser} = \frac{E_{s,1} + E_{s,2}}{2} = \frac{<a> + <b>}{2} = "
                r"<v>\,\mathrm{N/mm^2}",
                a=moduli[0],
                b=moduli[1],
                v=e_s_ser,
            ),
            code("9.2(5), Formula (9.1)"),
        )
        ratio = e_s_ser / e
        step(
            "E_s,ser/E",
            "secant modulus as a fraction of E",
            "9.2(5)",
            "E_s,ser / E",
            f"{e_s_ser:.6g} / {e:g}",
            ratio,
            dimless,
            tex(r"\frac{E_{s,ser}}{E} = \frac{<a>}{<b>} = <v>", a=e_s_ser, b=e, v=ratio),
            Source(SourceKind.DERIVED, "E_s,ser / E, from Formula (9.1) of EN 1993-1-4:2025"),
        )

        deflection: float | None = None
        if d.deflection_e is not None:
            deflection = d.deflection_e * e / e_s_ser
            step(
                "δ_Es",
                "deflection with the secant modulus: your deflection with E, scaled by E / E_s,ser",
                "9.2(4)",
                "δ_E × E / E_s,ser",
                f"{d.deflection_e:g} × {e:g} / {e_s_ser:.6g}",
                deflection,
                "mm",
                tex(
                    r"\delta = \delta_E \frac{E}{E_{s,ser}} = <d> \times \frac{<e>}{<s>} = <v>",
                    d=d.deflection_e,
                    e=e,
                    s=e_s_ser,
                    v=deflection,
                ),
                Source(
                    SourceKind.DERIVED,
                    "Derived from 9.2(4) of EN 1993-1-4:2025 (use E_s,ser in place of E) and your "
                    "deflection with E; the scaling is not printed in the standard",
                ),
            )

        local_check: Criterion | None = None
        distortional_check: Criterion | None = None
        if d.sigma_com is not None and d.sigma_cr_cs is not None:
            step(
                "σ_com,Ed,ser",
                "compressive stress in the cross-section at serviceability (typed)",
                "9.1(3)",
                "input",
                f"{d.sigma_com:g}",
                d.sigma_com,
                units.STRESS,
                tex(r"\sigma_{com,Ed,ser} = <v>\,\mathrm{N/mm^2}", v=d.sigma_com),
                user_input(),
            )
            r_local = d.sigma_com / d.sigma_cr_cs
            local_check = Criterion(
                "9.1(3)", "σ_com,Ed,ser / σ_cr,cs", r_local, 1.0, r_local <= 1.0
            )
            step(
                "σ_com,Ed,ser/σ_cr,cs",
                "visual distortion, local buckling: "
                + ("not exceeded" if local_check.satisfied else "exceeded")
                + f" (σ_cr,cs from {d.sigma_cr_cs_label})",
                "9.1(3)",
                "σ_com,Ed,ser / σ_cr,cs ≤ 1",
                f"{d.sigma_com:g} / {d.sigma_cr_cs:.6g}",
                r_local,
                dimless,
                tex(
                    r"\frac{\sigma_{com,Ed,ser}}{\sigma_{cr,cs}} = \frac{<a>}{<b>} = <v> \le 1",
                    a=d.sigma_com,
                    b=d.sigma_cr_cs,
                    v=r_local,
                ),
                code("9.1(3) to (5)"),
            )
            if d.sigma_cr_dist is not None:
                r_dist = d.sigma_com / d.sigma_cr_dist
                distortional_check = Criterion(
                    "9.1(3)", "σ_com,Ed,ser / σ_cr,dist", r_dist, 1.0, r_dist <= 1.0
                )
                step(
                    "σ_com,Ed,ser/σ_cr,dist",
                    "visual distortion, distortional buckling: "
                    + ("not exceeded" if distortional_check.satisfied else "exceeded")
                    + " (σ_cr,dist typed)",
                    "9.1(3)",
                    "σ_com,Ed,ser / σ_cr,dist ≤ 1",
                    f"{d.sigma_com:g} / {d.sigma_cr_dist:g}",
                    r_dist,
                    dimless,
                    tex(
                        r"\frac{\sigma_{com,Ed,ser}}{\sigma_{cr,dist}} = \frac{<a>}{<b>} = "
                        r"<v> \le 1",
                        a=d.sigma_com,
                        b=d.sigma_cr_dist,
                        v=r_dist,
                    ),
                    code("9.1(3), σ_cr,dist typed"),
                )

        notes = [MINIMUM_NOTE, EFFECTIVE_NOTE]
        high = [
            name
            for name, sigma in (("σ_1,Ed,ser", d.sigma_1), ("σ_2,Ed,ser", d.sigma_2))
            if sigma > LIMIT_FRACTION * fy
        ]
        if high:
            notes.insert(
                0,
                f"{' and '.join(high)} above 0,65 f_y = {LIMIT_FRACTION * fy:.6g} N/mm². "
                + CONSERVATIVE_NOTE,
            )
        if deflection is not None:
            notes.append(DEFLECTION_NOTE)
        if d.sigma_com is not None:
            notes.append(DISTORTION_NOTE)
            if d.sigma_cr_dist is None:
                notes.append("σ_cr,dist was not given: the distortional limit was not checked.")
        path = [
            DecisionStep(
                "How is the strain hardening exponent n found?",
                f"Table 9.1 for {material.family.value} steel: n = {n:g}",
                "9.2(7)",
                code("9.2(7), Table 9.1"),
            ),
            DecisionStep(
                "Which modulus gives the deflection?",
                f"The secant modulus E_s,ser = {e_s_ser:.6g} N/mm², "
                f"{ratio:.4g} of E, for your two stresses",
                "9.2(4), 9.2(5)",
                code("9.2(4), Formula (9.1)"),
            ),
        ]
        if d.sigma_com is None:
            path.append(
                DecisionStep(
                    "Is the visual distortion of the section checked (σ_com,Ed,ser given)?",
                    "No: 9.1(3) is not checked",
                    "9.1(3)",
                    code("9.1(3)"),
                )
            )
        else:
            path.append(
                DecisionStep(
                    "Is σ_com,Ed,ser within the elastic critical stresses?",
                    "Yes: the limits of 9.1(3) hold"
                    if local_check is not None
                    and local_check.satisfied
                    and (distortional_check is None or distortional_check.satisfied)
                    else "No: a limit of 9.1(3) is exceeded",
                    "9.1(3)",
                    code("9.1(3)"),
                )
            )
        return DeflectionResult(
            n=n,
            e_s_1=moduli[0],
            e_s_2=moduli[1],
            e_s_ser=e_s_ser,
            ratio=ratio,
            deflection=deflection,
            local_check=local_check,
            distortional_check=distortional_check,
            notes=tuple(notes),
            trace=trace,
            decision_path=tuple(path),
        )
