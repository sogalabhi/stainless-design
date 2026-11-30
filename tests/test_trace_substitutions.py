"""The printed substitution of a working line must give the line's value when it is evaluated.

A line of working reads `symbol = formula = substituted = value`. Two kinds of line used to print
a wrong substitution while the value was right: the plate buckling stress sigma_cr,p (and the
other lines of slenderness.py) printed their own result in place of the numbers, and the
base-curve line printed "lambda = 0.483877" in place of "0.25 / 0.483877^3.6". This test
evaluates the printed substitution of every line that has one, over the traces of
test_sources.all_traces(), and checks the repaired lines against hand calculations.
"""

import math
import re
import warnings

import pytest

from helpers import NU, OMEGA, grade_material
from stainless_csm.core.trace import CalcStep
from stainless_csm.csm.deformation_capacity import CSMDeformationCapacity, SectionFamily
from stainless_csm.csm.slenderness import PlateElement, chs_slenderness, plates_slenderness
from stainless_csm.material_models.csm_bilinear import CSMBilinearModel
from test_sources import STEPS, TRACES


def evaluate(text: str) -> float:
    """Evaluate a printed substitution such as 'min{3.4 ; 15}' or '0.25 / 0.48^3.6'."""
    s = text.replace("×", "*").replace("−", "-").replace("^", "**")
    s = s.replace("π", "pi").replace("√", "sqrt")
    s = re.sub(r"min\{([^}]*)\}", lambda m: "min(" + m.group(1).replace(";", ",") + ")", s)
    names = {"sqrt": math.sqrt, "pi": math.pi, "min": lambda *a: min(a)}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        return float(eval(s, {"__builtins__": {}}, names))


def is_numeric_substitution(step: CalcStep) -> bool:
    try:
        evaluate(step.substituted)
    except Exception:
        return False
    return True


def test_every_numeric_substitution_gives_the_value_of_its_step() -> None:
    checked = 0
    for name, step in STEPS:
        if step.formula in ("input", "given") or not is_numeric_substitution(step):
            continue
        assert evaluate(step.substituted) == pytest.approx(step.value, rel=2e-4), (
            name,
            step.symbol,
            step.substituted,
        )
        checked += 1
    assert checked > 300


@pytest.mark.parametrize(
    "symbol", ["σ_cr,p [web]", "λ_p [web]", "σ_cr,cs", "λ_p,cs", "(ε_csm/ε_y) base curve"]
)
def test_the_repaired_lines_show_their_numbers_not_their_result(symbol: str) -> None:
    step = TRACES["compression B.16"].get(symbol)
    assert step.substituted != f"{step.value:.6g}"
    assert not step.substituted.startswith("λ =")
    assert evaluate(step.substituted) == pytest.approx(step.value, rel=2e-4)


def test_hand_calculation_of_the_web_lines() -> None:
    """A 100 x 5 mm internal web, k = 4, f_y 210, E 200 000, nu 0.3:
    sigma_cr,p = 4 pi^2 200000 x 25 / (12 x 0.91 x 10000) = 197 392 088 / 109 200 = 1807.62
    lambda_p   = sqrt(210 / 1807.62) = 0.340844"""
    steps = plates_slenderness([PlateElement("web", 100.0, 5.0, 4.0)], grade_material(), NU).trace
    sigma = steps.get("σ_cr,p [web]")
    assert sigma.substituted == "4 × π^2 × 200000 × 5^2 / (12 × (1 − 0.3^2) × 100^2)"
    assert evaluate(sigma.substituted) == pytest.approx(1807.62, rel=1e-5)
    lam = steps.get("λ_p [web]")
    assert lam.substituted == "√(210 / 1807.62)"
    assert evaluate(lam.substituted) == pytest.approx(0.340844, rel=1e-5)
    assert steps.get("σ_cr,cs").substituted == "min{1807.62}"
    assert steps.get("λ_p,cs").substituted == "√(210 / 1807.62)"


def test_cs_takes_the_smallest_of_several_plates() -> None:
    """Flange 100 x 5, k 0.43 and web 100 x 5, k 4: sigma_cr,p = 1807.62 x 0.43 / 4 = 194.319 and
    1807.62; the governing one is the flange."""
    plate_list = [PlateElement("web", 100.0, 5.0, 4.0), PlateElement("flange", 100.0, 5.0, 0.43)]
    steps = plates_slenderness(plate_list, grade_material(), NU).trace
    sigma_cs = steps.get("σ_cr,cs")
    assert sigma_cs.substituted == "min{1807.62 ; 194.319}"
    assert evaluate(sigma_cs.substituted) == pytest.approx(194.319, rel=1e-5)


def test_chs_lines_substitute_their_numbers() -> None:
    """CHS d 100, t 3: 200000 / sqrt(3 x 0.91) x 2 x 3 / 100 = 200000 / 1.652271 x 0.06 = 7262.7."""
    steps = chs_slenderness(100.0, 3.0, grade_material(), NU).trace
    sigma = steps.get("σ_cr,c")
    assert sigma.substituted == "200000 / √(3 × (1 − 0.3^2)) × 2 × 3 / 100"
    assert evaluate(sigma.substituted) == pytest.approx(7262.73, rel=1e-5)
    assert evaluate(steps.get("λ_c,cs").substituted) == pytest.approx(0.170043, rel=1e-5)


@pytest.mark.parametrize(
    ("family", "lam", "text", "expected"),
    [
        # B.6 stocky: 0.25 / 0.5^3.6 = 0.25 / 0.0824692 = 3.03140
        (SectionFamily.FLAT_PLATES, 0.5, "0.25 / 0.5^3.6", 3.03140),
        # B.6 slender at lambda 1: (1 - 0.222) / 1 = 0.778
        (SectionFamily.FLAT_PLATES, 1.0, "(1 − 0.222 / 1^1.05) / 1^1.05", 0.778),
        # B.7 stocky: 0.2^4.5 = 7.1548e-4; 4.44e-3 / 7.1548e-4 = 6.2051
        (SectionFamily.CIRCULAR_HOLLOW, 0.2, "4.44e-3 / 0.2^4.5", 6.2051),
        # B.7 slender at lambda 0.5: 0.5^0.342 = 0.788938; (1 - 0.224 / 0.788938) / 0.788938
        (
            SectionFamily.CIRCULAR_HOLLOW,
            0.5,
            "(1 − 0.224 / 0.5^0.342) / 0.5^0.342",
            (1 - 0.224 / 0.788938) / 0.788938,
        ),
    ],
)
def test_every_branch_of_the_base_curve_substitutes_its_own_formula(
    family: SectionFamily, lam: float, text: str, expected: float
) -> None:
    model = CSMBilinearModel(grade_material())
    result = CSMDeformationCapacity(model, family, lam, OMEGA).calculate()
    step = result.trace.get("(ε_csm/ε_y) base curve")
    assert step.substituted == text
    assert step.value == pytest.approx(expected, rel=1e-4)
    assert evaluate(step.substituted) == pytest.approx(step.value, rel=1e-12)
