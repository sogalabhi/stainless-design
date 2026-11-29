"""Validation against published worked examples.

SCI Publication P413, Design Manual for Structural Stainless Steel, 4th edition (2017), Design
Example 15: "Cross-section design in bending using the continuous strength method (CSM)". Cold-
rolled SHS 80x80x4, grade 1.4301, with the enhanced average yield strength of Design Example 14
(B.3(3) allows f_ya): f_y = 326, f_u = 540, E = 200 000 N/mm², ν = 0.3, flat width b̄ = 79.7 −
2(3.75 + 4.40) = 63.40 mm, t = 3.75 mm, k_σ = 4.0 (Table 5.3 of the manual), W_el = 25 967 mm³,
W_pl = 30 860 mm³, γM0 = 1.1, α = 2.0.

The manual's results: σ_cr,p = 2530 N/mm², λ_p = 0.36, ε_csm/ε_y = 9.9, E_sh = 3429 N/mm², M_csm,Rd
= 10.31 kN m.

The manual rounds as it goes (λ_p to 0.36, ε_u to 0.40, ε_y to 0.0016). The engine keeps full
precision, so it gives ε_csm/ε_y = 9.99, E_sh = 3464 and 10.33 kN m. Putting the manual's own
rounded values into B.20 returns its 10.31 exactly, which shows the formulas agree and the gap is
rounding only:
  (30860 × 326 / 1.1) × [1 + (3429/200000)(25967/30860)(9.9 − 1) − (1 − 25967/30860) / 9.9²]
  = 9 145 891 × 1.126779 = 10 305 380 N mm = 10.31 kN m.
The SCI manual follows the 2015 amendment (CSM in its Annex D, cap min(15, C1 ε_u/ε_y)); with Ω =
15 the 2025 Annex B gives the same numbers here.
"""

import pytest

from stainless_csm import services
from stainless_csm.core.enums import SectionType, StainlessFamily
from stainless_csm.csm.bending import BendingAxis, moment_b20
from stainless_csm.material_models.csm_bilinear import CSMBilinearModel

FY, FU, E = 326.0, 540.0, 200_000.0
B_BAR, T = 79.7 - 2 * (3.75 + 4.40), 3.75
W_EL, W_PL, GAMMA = 25_967.0, 30_860.0, 1.1


def _sci_example_15() -> services.BendingOutcome:
    model = CSMBilinearModel(
        services.build_material(
            services.MaterialForm(
                designation=None,
                elastic_modulus=E,
                family=StainlessFamily.AUSTENITIC,
                fy=FY,
                fu=FU,
                enhanced=True,
            )
        )
    )
    geometry = services.GeometryForm(
        kind=services.GeometryKind.PLATES,
        plates=(services.PlateForm(label="flange", width=B_BAR, thickness=T, k_sigma=4.0),),
    )
    return services.run_bending(
        model,
        services.BendingForm(
            deformation=services.DeformationForm(geometry=geometry, omega=15.0, poisson_ratio=0.3),
            section_type=SectionType.RHS,
            axis=BendingAxis.MAJOR,
            w_el=W_EL,
            w_pl=W_PL,
            gamma_m0=GAMMA,
            lambda_lt=0.0,
        ),
    )


def test_sci_example_15_steps_match_the_manual() -> None:
    outcome = _sci_example_15()
    slenderness = outcome.deformation.slenderness
    assert slenderness.sigma_cr_cs == pytest.approx(2530, abs=1)  # printed 2530
    assert slenderness.slenderness == pytest.approx(0.36, abs=0.005)  # printed 0.36
    assert outcome.result.strain_ratio == pytest.approx(9.9, rel=0.01)  # printed 9.9 (rounded λ)
    assert outcome.result.alpha == 2.0


def test_sci_example_15_resistance_matches_within_rounding() -> None:
    m = _sci_example_15().result.resistance
    assert m / 1e6 == pytest.approx(10.31, rel=0.005)  # printed 10.31 kN m; engine 10.33


def test_b20_with_the_manuals_rounded_values_gives_its_printed_result() -> None:
    m = moment_b20(9.9, W_EL, W_PL, FY, 3429.0 / E, 2.0, GAMMA)
    assert m / 1e6 == pytest.approx(10.31, abs=0.005)
