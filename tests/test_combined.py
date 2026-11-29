"""B.6.4.1: combined bending and axial compression, rectangular hollow sections (B.21 to B.24).

Common hand values (an RHS, outer width b = 100 mm, outer depth h = 150 mm, wall t = 6 mm,
A = 2800 mm², typed):
    A − 2 b t = 2800 − 2 × 100 × 6 = 1600   a_w = 1600 / 2800 = 0.571429, capped: a_w = 0.5
    A − 2 h t = 2800 − 2 × 150 × 6 = 1000   a_f = 1000 / 2800 = 0.357143
Component resistances (typed, N and N mm): N_csm,Rd = 600 000 N, M_csm,y,Rd = 40e6,
M_csm,z,Rd = 25e6.
"""

import math
from dataclasses import replace

import pytest

from helpers import GAMMA_M0, NU, OMEGA, E, grade_material
from stainless_csm import services
from stainless_csm.core.enums import SectionType
from stainless_csm.core.errors import (
    InvalidSectionError,
    NotApplicableError,
    NotBuiltYetError,
)
from stainless_csm.csm.combined import (
    CLAUSES,
    CombinedFormula,
    CombinedInput,
    alpha_csm,
    biaxial_contour,
    check_combined,
    interaction_curve,
)
from stainless_csm.material_models.csm_bilinear import CSMBilinearModel
from stainless_csm.sections.properties import CustomLink, CustomNode
from stainless_csm.sections.templates import PlateRole

N_RD, M_Y_RD, M_Z_RD = 600_000.0, 40e6, 25e6
AREA, B, H, T = 2800.0, 100.0, 150.0, 6.0
A_F = 1000 / 2800


def combine(
    n_ed: float = 0.0,
    m_y_ed: float = 0.0,
    m_z_ed: float = 0.0,
    lam: float = 0.4,
    section_type: SectionType = SectionType.RHS,
    m_y_rd: float | None = M_Y_RD,
    m_z_rd: float | None = M_Z_RD,
    area: float = AREA,
):  # type: ignore[no-untyped-def]
    return check_combined(
        CombinedInput(section_type, n_ed, m_y_ed, m_z_ed, N_RD, lam, m_y_rd, m_z_rd, area, B, H, T)
    )


# --- B.21: uniaxial bending about y-y ------------------------------------------------------


def test_b21_reduces_the_moment_resistance_and_is_satisfied() -> None:
    # n = 240 000 / 600 000 = 0.4;  M_N,y = 40e6 (1 − 0.4) / (1 − 0.5 × 0.5) = 40e6 × 0.6 / 0.75
    #     = 32e6 (below M_csm,y,Rd, no cap);  M_y,Ed = 30e6: 30e6 / 32e6 = 0.9375 <= 1
    r = combine(240_000, 30e6)
    assert r.formula is CombinedFormula.B21
    assert r.n_csm == pytest.approx(0.4)
    assert r.a_w == 0.5 and r.a_f is None and r.m_n_z_rd is None and r.alpha is None
    assert r.m_n_y_rd == pytest.approx(32e6)
    assert r.criterion == pytest.approx(0.9375)
    assert r.satisfied and r.reason is None


def test_b21_not_satisfied_when_the_moment_is_too_large() -> None:
    # M_y,Ed = 35e6: 35e6 / 32e6 = 1.09375 > 1
    r = combine(240_000, 35e6)
    assert r.criterion == pytest.approx(1.09375)
    assert not r.satisfied


def test_b21_is_capped_at_the_bending_resistance() -> None:
    # n = 120 000 / 600 000 = 0.2;  uncapped 40e6 × 0.8 / 0.75 = 42.6667e6 > 40e6, so M_N,y = 40e6
    #     M_y,Ed = 39e6: 39e6 / 40e6 = 0.975
    r = combine(120_000, 39e6)
    assert r.m_n_y_rd == pytest.approx(40e6)
    assert r.criterion == pytest.approx(0.975)
    assert r.satisfied
    # exactly at the kink n = 0.5 a_w = 0.25 the two meet: 40e6 × 0.75 / 0.75 = 40e6
    assert combine(150_000, 1e6).m_n_y_rd == pytest.approx(40e6)


def test_zero_axial_force_is_pure_bending_b21() -> None:
    # n = 0: uncapped 40e6 / 0.75 = 53.33e6, capped at 40e6;  30e6 / 40e6 = 0.75
    r = combine(0.0, 30e6)
    assert r.n_csm == 0.0
    assert r.criterion == pytest.approx(0.75) and r.satisfied


# --- B.22: uniaxial bending about z-z ------------------------------------------------------


def test_b22_uses_a_f() -> None:
    # n = 0.4;  1 − 0.5 a_f = 1 − 0.178571 = 0.821429;  M_N,z = 25e6 × 0.6 / 0.821429 = 18.2609e6
    #     M_z,Ed = 15e6: 15e6 / 18.2609e6 = 0.821429
    r = combine(240_000, 0.0, 15e6)
    assert r.formula is CombinedFormula.B22
    assert r.a_f == pytest.approx(A_F) and r.a_w is None and r.m_n_y_rd is None
    assert r.m_n_z_rd == pytest.approx(25e6 * 0.6 / (1 - 0.5 * A_F))
    assert r.m_n_z_rd == pytest.approx(18_260_869.565, rel=1e-9)
    assert r.criterion == pytest.approx(0.8214286, abs=1e-6)
    assert r.satisfied


# --- the caps of a_w and a_f ---------------------------------------------------------------


def test_a_w_and_a_f_are_capped_at_one_half_only_when_they_exceed_it() -> None:
    # A = 2800: a_w raw 0.571429 -> 0.5 (capped);  a_f raw 0.357143 (not capped)
    both = combine(240_000, 1e6, 1e6)
    assert both.a_w == 0.5
    assert both.a_f == pytest.approx(0.357143, abs=1e-6)
    # A = 2000: a_w = (2000 − 1200) / 2000 = 0.4 (below the cap, used as is); a_f = 200/2000 = 0.1
    small = combine(240_000, 1e6, 1e6, area=2000.0)
    assert small.a_w == pytest.approx(0.4) and small.a_f == pytest.approx(0.1)
    # M_N,y = 40e6 × 0.6 / (1 − 0.2) = 30e6
    assert small.m_n_y_rd == pytest.approx(30e6)
    # A = 6000: a_w = (6000 − 1200) / 6000 = 0.8 -> 0.5;  a_f = (6000 − 1800) / 6000 = 0.7 -> 0.5
    wide = combine(240_000, 1e6, 1e6, area=6000.0)
    assert wide.a_w == 0.5 and wide.a_f == 0.5


# --- B.23: biaxial bending -----------------------------------------------------------------


def test_b23_with_n_below_0_8() -> None:
    # n = 0.4;  M_N,y = 32e6, M_N,z = 18.26087e6 (hand values above)
    #   α = 1.66 / (1 − 1.13 × 0.4²) = 1.66 / 0.8192 = 2.026367
    #   M_y,Ed = 20e6: 20e6 / 32e6 = 0.625;  M_z,Ed = 10e6: 10e6 / 18.26087e6 = 0.547619
    #   0.625^2.026367 = 0.385814;  0.547619^2.026367 = 0.295163;  sum = 0.680977
    r = combine(240_000, 20e6, 10e6)
    assert r.formula is CombinedFormula.B23
    assert r.alpha == pytest.approx(2.0263671875)
    assert r.m_n_y_rd == pytest.approx(32e6) and r.m_n_z_rd == pytest.approx(18_260_869.565)
    assert r.criterion == pytest.approx(0.680977, abs=1e-6)
    assert r.satisfied
    assert r.curves.contour is not None


def test_b23_with_n_above_0_8_uses_alpha_6() -> None:
    # n = 540 000 / 600 000 = 0.9;  M_N,y = 40e6 × 0.1 / 0.75 = 5.33333e6
    #   M_N,z = 25e6 × 0.1 / 0.821429 = 3.043478e6;  α = 6
    #   3e6 / 5.33333e6 = 0.5625;  2e6 / 3.043478e6 = 0.657143
    #   0.5625^6 = 0.0316764;  0.657143^6 = 0.0805302;  sum = 0.112207
    r = combine(540_000, 3e6, 2e6)
    assert r.alpha == 6.0
    assert r.m_n_y_rd == pytest.approx(5_333_333.33, rel=1e-8)
    assert r.m_n_z_rd == pytest.approx(3_043_478.26, rel=1e-8)
    assert r.criterion == pytest.approx(0.112207, abs=1e-6)


def test_b23_can_fail_where_each_axis_alone_passes() -> None:
    # n = 0.4, α = 2.026367;  M_y,Ed = 28e6 (0.875) and M_z,Ed = 16e6 (0.876190) each pass alone
    #   0.875^2.026367 = 0.762..., 0.876190^2.026367 = 0.7667...: sum above 1
    assert combine(240_000, 28e6, 0.0).satisfied
    assert combine(240_000, 0.0, 16e6).satisfied
    both = combine(240_000, 28e6, 16e6)
    assert both.formula is CombinedFormula.B23
    assert both.criterion == pytest.approx(
        0.875**2.0263671875 + (16e6 / 18_260_869.565) ** 2.0263671875
    )
    assert both.criterion > 1 and not both.satisfied


def test_alpha_csm_is_continuous_to_within_rounding_at_0_8() -> None:
    # 1.66 / (1 − 1.13 × 0.64) = 1.66 / 0.2768 = 5.99711 ~ 6
    assert alpha_csm(0.0) == pytest.approx(1.66)
    assert alpha_csm(0.5) == pytest.approx(1.66 / (1 - 1.13 * 0.25))
    assert alpha_csm(0.8) == pytest.approx(5.99711, abs=1e-5)
    assert alpha_csm(0.80001) == 6.0


# --- B.24: slender sections ----------------------------------------------------------------


def test_b24_is_linear_above_lambda_0_60() -> None:
    # λ_p,cs = 0.7 > 0.60;  n = 180 000 / 600 000 = 0.3;  10e6 / 40e6 = 0.25;  5e6 / 25e6 = 0.2
    #   sum = 0.3 + 0.25 + 0.2 = 0.75 <= 1
    r = combine(180_000, 10e6, 5e6, lam=0.7)
    assert r.formula is CombinedFormula.B24
    assert r.criterion == pytest.approx(0.75) and r.satisfied
    assert r.m_n_y_rd is None and r.alpha is None and r.a_w is None
    # n = 0.5: 0.5 + 20e6 / 40e6 (0.5) + 0.2 = 1.2 > 1
    worse = combine(300_000, 20e6, 5e6, lam=0.7)
    assert worse.criterion == pytest.approx(1.2) and not worse.satisfied


def test_b24_uses_only_the_axis_with_a_moment() -> None:
    # M_z,Ed = 0, so M_csm,z,Rd is not needed: 0.3 + 0.25 = 0.55
    r = combine(180_000, 10e6, 0.0, lam=0.7, m_z_rd=None)
    assert r.criterion == pytest.approx(0.55)


def test_the_limit_0_60_itself_is_b21_to_b23() -> None:
    assert combine(240_000, 30e6, lam=0.60).formula is CombinedFormula.B21
    assert combine(240_000, 30e6, lam=0.6000001).formula is CombinedFormula.B24


# --- n_csm of 1 or more --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("m_y", "m_z", "formula"),
    [
        (1e6, 0.0, CombinedFormula.B21),
        (0.0, 1e6, CombinedFormula.B22),
        (1e6, 1e6, CombinedFormula.B23),
    ],
)
def test_n_csm_of_one_or_more_is_not_satisfied_with_a_reason(
    m_y: float, m_z: float, formula: CombinedFormula
) -> None:
    # n = 660 000 / 600 000 = 1.1: (1 − n) = −0.1, a negative capacity, which is never shown
    r = combine(660_000, m_y, m_z)
    assert r.formula is formula
    assert not r.satisfied
    assert r.criterion is None and r.m_n_y_rd is None and r.m_n_z_rd is None
    assert r.reason is not None and "alone reaches" in r.reason
    assert all(step.value > 0 for step in r.trace if step.symbol.startswith("M_N"))
    assert r.curves.contour is None


def test_n_csm_exactly_one_with_a_moment_is_not_satisfied() -> None:
    # (1 − 1) = 0: the moment capacity would be zero
    r = combine(600_000, 1.0)
    assert not r.satisfied and r.criterion is None and r.m_n_y_rd is None


def test_axial_force_only_checks_n_csm_against_one() -> None:
    ok = combine(300_000)
    assert ok.formula is CombinedFormula.AXIAL
    assert ok.criterion == pytest.approx(0.5) and ok.satisfied
    assert any("B.6.2" in note for note in ok.notes)
    over = combine(660_000)
    assert not over.satisfied and over.criterion == pytest.approx(1.1) and over.reason
    assert combine(600_000).satisfied  # n_csm = 1 exactly, no moment


def test_b24_at_n_one_or_more_fails_by_the_sum() -> None:
    r = combine(660_000, 1e6, lam=0.7)
    assert r.formula is CombinedFormula.B24
    assert r.criterion == pytest.approx(1.1 + 1e6 / 40e6) and not r.satisfied
    assert r.reason is not None


# --- refusals and scope --------------------------------------------------------------------


def test_tension_is_refused() -> None:
    with pytest.raises(NotApplicableError, match=r"tension"):
        combine(-1.0, 1e6)


def test_bad_actions_and_resistances_are_invalid_input() -> None:
    with pytest.raises(InvalidSectionError):
        combine(1.0, -1e6)
    with pytest.raises(InvalidSectionError):
        combine(1.0, 1e6, m_y_rd=None)
    with pytest.raises(InvalidSectionError):
        combine(1.0, float("nan"))
    with pytest.raises(InvalidSectionError):
        check_combined(
            CombinedInput(SectionType.RHS, 1.0, 1e6, 0.0, N_RD, 0.4, M_Y_RD, None, AREA, B, H, 60.0)
        )


@pytest.mark.parametrize(
    ("shape", "number"), [(SectionType.I_SECTION, "2"), (SectionType.CHS, "3")]
)
def test_i_section_and_chs_arrive_next(shape: SectionType, number: str) -> None:
    with pytest.raises(NotBuiltYetError, match=rf"B\.6\.4\.{number}: arrives next"):
        combine(100_000, 1e6, section_type=shape)


@pytest.mark.parametrize("shape", [SectionType.CHANNEL, SectionType.T_SECTION, SectionType.ANGLE])
def test_channel_t_section_and_angle_are_outside_b64(shape: SectionType) -> None:
    with pytest.raises(NotApplicableError, match=r"EN 1993-1-1, 8\.2\.9") as error:
        combine(100_000, 1e6, section_type=shape)
    assert not isinstance(error.value, NotBuiltYetError)


# --- the trace -----------------------------------------------------------------------------


def test_the_trace_names_a_source_and_a_clause_for_every_step() -> None:
    r = combine(240_000, 20e6, 10e6)
    symbols = [s.symbol for s in r.trace]
    assert symbols == [
        "N_Ed", "M_y,Ed", "M_z,Ed", "λ_p,cs vs 0.60", "n_csm", "a_w", "M_N,csm,y,Rd",
        "a_f", "M_N,csm,z,Rd", "α_csm", "criterion (B.23)",
    ]  # fmt: skip
    for step in r.trace:
        assert step.source is not None and step.latex
        assert step.clause in (*CLAUSES, "input")
    by = {s.symbol: s for s in r.trace}
    assert "B.23" in by["criterion (B.23)"].source.citation  # type: ignore[union-attr]
    assert "capped" in by["a_w"].substituted
    assert "satisfied" in by["criterion (B.23)"].substituted
    assert r.notes[0].startswith("This is the Annex B criterion alone")
    assert any("read on the cross-section slenderness" in n for n in r.notes)


# --- interaction curves --------------------------------------------------------------------


def test_the_interaction_curve_is_flat_to_the_kink_then_falls_to_zero() -> None:
    curve = interaction_curve(0.5)
    assert curve[0] == (0.0, 1.0) and curve[-1] == (1.0, 0.0)
    by_n = dict(curve)
    assert by_n[0.25] == pytest.approx(1.0)  # kink at n = 0.5 a = 0.25
    assert by_n[0.5] == pytest.approx(0.5 / 0.75)  # (1 − 0.5) / (1 − 0.25)
    assert all(m <= 1.0 for _, m in curve)
    assert [n for n, _ in curve] == sorted(n for n, _ in curve)


def test_the_result_carries_the_curves_for_the_axes_with_a_moment() -> None:
    r = combine(240_000, 20e6, 10e6)
    assert r.curves.y_curve is not None and r.curves.z_curve is not None
    assert dict(r.curves.y_curve)[0.5] == pytest.approx(0.5 / 0.75)
    assert dict(r.curves.alpha_curve)[0.0] == pytest.approx(1.66)
    assert dict(r.curves.alpha_curve)[0.9] == 6.0
    assert combine(240_000, 20e6).curves.z_curve is None


def test_the_b23_contour_ends_on_the_axes() -> None:
    # n = 0: α = 1.66;  at x = 0.5: (1 − 0.5^1.66)^(1/1.66) = 0.795185
    contour = dict(biaxial_contour(0.0, points=11))
    assert contour[0.0] == pytest.approx(1.0) and contour[1.0] == pytest.approx(0.0)
    assert contour[0.5] == pytest.approx(0.795185, abs=1e-6)
    # a design point on the contour has criterion 1
    x = 0.5
    assert x**1.66 + contour[0.5] ** 1.66 == pytest.approx(1.0)


# --- the service: a real RHS 150 x 100 x 6, compression and both bending axes ---------------

FY, FU = 210.0, 500.0  # 1.4307, Table 5.1
EPS_Y = FY / E
EPS_U = 1.0 * (1 - FY / FU)  # C3 = 1.0, austenitic: 0.58
E_SH = (FU - FY) / (0.16 * EPS_U - EPS_Y)  # C2 = 0.16: 290 / 0.09165 = 3164.2 N/mm²
K_PLATE = math.pi**2 * E / (12 * (1 - NU**2))  # σ_cr,p = k_σ K (t/c)²


def sigma_cr(k: float, c: float) -> float:
    return k * K_PLATE * (T / c) ** 2


def lam_cs(k_web: float, k_flange: float) -> float:
    """B.8/B.9 with the most slender plate: c_w = h − 3t = 132, c_f = b − 3t = 82."""
    return math.sqrt(FY / min(sigma_cr(k_web, H - 3 * T), sigma_cr(k_flange, B - 3 * T)))


def strain_ratio(lam: float) -> float:
    """B.6 for λ <= 0.68: 0.25 / λ^3.6, capped by min(Ω, C1 ε_u / ε_y) with C1 = 0.1, ε_u = 0.58."""
    return min(0.25 / lam**3.6, OMEGA, 0.10 * EPS_U / EPS_Y)


def rhs_geometry(k_web: float, k_flange: float) -> services.GeometryForm:
    return services.GeometryForm(
        services.GeometryKind.TEMPLATE,
        shape=SectionType.RHS,
        h=H,
        b=B,
        t=T,
        r_o=12.0,
        k_sigma={PlateRole.WEB: k_web, PlateRole.FLANGE: k_flange},
    )


W_EL_Y, W_PL_Y = 150e3, 190e3  # typed (mm³)
W_EL_Z, W_PL_Z = 100e3, 120e3


def combined_form(
    n_ed: float, m_y_ed: float, m_z_ed: float, **changes: object
) -> services.CombinedForm:
    fields: dict[str, object] = {
        "section_type": SectionType.RHS,
        "compression": services.DeformationForm(rhs_geometry(4.0, 4.0), OMEGA, NU),
        "area": AREA,
        "gamma_m0": GAMMA_M0,
        "n_ed": n_ed,
        "m_y_ed": m_y_ed,
        "m_z_ed": m_z_ed,
        "bending_y": services.CombinedAxisForm(rhs_geometry(23.9, 4.0), W_EL_Y, W_PL_Y, 0.1),
        "bending_z": services.CombinedAxisForm(rhs_geometry(4.0, 4.0), W_EL_Z, W_PL_Z, 0.1),
    }
    fields.update(changes)
    return services.CombinedForm(**fields)  # type: ignore[arg-type]


def test_service_rhs_150_100_6_through_compression_and_both_bending_axes() -> None:
    model = CSMBilinearModel(grade_material("1.4307"))
    outcome = services.run_combined(model, combined_form(300_000, 10e6, 5e6))
    r = outcome.result

    # compression, k_σ = 4 on both plates: λ_p,cs from the web (c = 132), B.6, B.16 with B.17
    lam_c = lam_cs(4.0, 4.0)
    ratio_c = strain_ratio(lam_c)
    f_csm = FY + E_SH * EPS_Y * (ratio_c - 1)
    n_rd = AREA * f_csm / GAMMA_M0
    assert lam_c == pytest.approx(0.3749, abs=1e-4)
    assert r.lambda_p_cs == pytest.approx(lam_c)
    assert outcome.compression.result.resistance == pytest.approx(n_rd)

    # bending about y-y with k_σ web 23.9 (flange 4.0 governs): B.20, α = 2 (Table B.2, RHS)
    ratio_y = strain_ratio(lam_cs(23.9, 4.0))
    shape_y = W_EL_Y / W_PL_Y
    m_y_rd = (
        W_PL_Y
        * FY
        / GAMMA_M0
        * (1 + E_SH / E * shape_y * (ratio_y - 1) - (1 - shape_y) / ratio_y**2)
    )
    ratio_z = ratio_c  # k_σ = 4.0 on both plates, as in compression
    shape_z = W_EL_Z / W_PL_Z
    m_z_rd = (
        W_PL_Z
        * FY
        / GAMMA_M0
        * (1 + E_SH / E * shape_z * (ratio_z - 1) - (1 - shape_z) / ratio_z**2)
    )
    assert outcome.bending_y is not None and outcome.bending_z is not None
    assert outcome.bending_y.result.design_resistance == pytest.approx(m_y_rd)
    assert outcome.bending_z.result.design_resistance == pytest.approx(m_z_rd)
    assert r.lambda_p_cs <= 0.60

    # B.21, B.22, B.23 by hand
    n = 300_000 / n_rd
    a_w = min((AREA - 2 * B * T) / AREA, 0.5)
    a_f = min((AREA - 2 * H * T) / AREA, 0.5)
    mn_y = min(m_y_rd * (1 - n) / (1 - 0.5 * a_w), m_y_rd)
    mn_z = min(m_z_rd * (1 - n) / (1 - 0.5 * a_f), m_z_rd)
    alpha = 1.66 / (1 - 1.13 * n**2)
    crit = (10e6 / mn_y) ** alpha + (5e6 / mn_z) ** alpha
    assert (a_w, round(a_f, 6)) == (0.5, 0.357143)
    assert r.formula is CombinedFormula.B23
    assert r.n_csm == pytest.approx(n)
    assert r.m_n_y_rd == pytest.approx(mn_y) and r.m_n_z_rd == pytest.approx(mn_z)
    assert r.alpha == pytest.approx(alpha)
    assert r.criterion == pytest.approx(crit)
    assert r.satisfied is (crit <= 1)

    # a number to hold on to (hand arithmetic above, rounded): n_csm ~ 0.50, N_csm,Rd ~ 598 287 N
    assert n_rd == pytest.approx(598_287, rel=1e-4)
    assert (outcome.dimensions["b"], outcome.dimensions["h"], outcome.dimensions["t"]) == (
        B,
        H,
        T,
    )
    assert outcome.dimensions_source == "from the section template"


def test_service_trace_holds_every_component_with_tagged_symbols() -> None:
    model = CSMBilinearModel(grade_material("1.4307"))
    outcome = services.run_combined(model, combined_form(300_000, 10e6, 5e6))
    symbols = [s.symbol for s in outcome.trace]
    assert len(symbols) == len(set(symbols))
    assert "N_csm,Rd [compression]" in symbols
    assert "M_csm,c,Rd [bending y-y]" in symbols and "M_csm,c,Rd [bending z-z]" in symbols
    assert symbols.index("N_csm,Rd [compression]") < symbols.index("N_Ed")
    assert symbols[-1] == "criterion (B.23)"
    assert symbols.count("f_y") <= 1  # the B.4 steps appear once


def test_service_asks_for_an_axis_only_where_it_has_a_moment() -> None:
    model = CSMBilinearModel(grade_material("1.4307"))
    only_y = combined_form(240_000, 10e6, 0.0, bending_z=None)
    outcome = services.run_combined(model, only_y)
    assert outcome.bending_z is None and outcome.result.formula is CombinedFormula.B21
    with pytest.raises(InvalidSectionError, match=r"M_z,Ed is not zero"):
        services.run_combined(model, combined_form(240_000, 10e6, 5e6, bending_z=None))
    # no moment at all: no bending inputs needed
    pure = services.run_combined(
        model, combined_form(240_000, 0.0, 0.0, bending_y=None, bending_z=None)
    )
    assert pure.result.formula is CombinedFormula.AXIAL


def test_service_refuses_what_the_engine_refuses() -> None:
    model = CSMBilinearModel(grade_material("1.4307"))
    with pytest.raises(NotApplicableError, match="tension"):
        services.run_combined(model, combined_form(-5e4, 1e6, 0.0))
    with pytest.raises(NotBuiltYetError):
        services.run_combined(model, combined_form(5e4, 1e6, 0.0, section_type=SectionType.CHS))
    with pytest.raises(NotApplicableError, match=r"8\.2\.9"):
        services.run_combined(model, combined_form(5e4, 1e6, 0.0, section_type=SectionType.ANGLE))
    # λ_LT above 0.4 in a component: B.6.3.1 does not apply
    bad = services.CombinedAxisForm(rhs_geometry(4.0, 4.0), W_EL_Y, W_PL_Y, 0.5)
    with pytest.raises(NotApplicableError, match=r"B\.6\.3\.1"):
        services.run_combined(model, combined_form(5e4, 1e6, 0.0, bending_y=bad))


def test_service_slender_section_goes_to_b24() -> None:
    # a thin wall: t = 2 mm on 150 x 100: c_w = 144, c_f = 94, k_σ = 4: λ_p,cs ~ 1.2, above 0.60
    thin = services.GeometryForm(
        services.GeometryKind.TEMPLATE,
        shape=SectionType.RHS,
        h=150,
        b=100,
        t=2,
        r_o=0.0,
        k_sigma={PlateRole.WEB: 4.0, PlateRole.FLANGE: 4.0},
    )
    axis = services.CombinedAxisForm(thin, 40e3, 45e3, 0.1)
    form = combined_form(
        20_000,
        1e6,
        0.0,
        compression=services.DeformationForm(thin, OMEGA, NU),
        area=950.0,
        bending_y=axis,
        bending_z=None,
    )
    outcome = services.run_combined(CSMBilinearModel(grade_material("1.4307")), form)
    r = outcome.result
    # most slender plate: c_w = 150 − 3 × 2 = 144; σ_cr = 4 K (2 / 144)², λ = √(210 / σ_cr) = 1.22
    lam = math.sqrt(FY / (4 * K_PLATE * (2 / 144) ** 2))
    assert r.lambda_p_cs == pytest.approx(lam) and lam > 0.60
    assert r.formula is CombinedFormula.B24
    n = 20_000 / outcome.compression.result.resistance
    m_rd = outcome.bending_y.result.design_resistance  # type: ignore[union-attr]
    assert r.criterion == pytest.approx(n + 1e6 / m_rd)


def test_service_custom_rhs_takes_b_h_t_from_the_detection_and_a_typed_value_wins() -> None:
    # an RHS drawn as nodes and links (centre-lines 94 x 144 so the outer size is 100 x 150)
    nodes = tuple(
        CustomNode(i, x, y)
        for i, (x, y) in enumerate([(0, 0), (94, 0), (94, 144), (0, 144)], start=1)
    )
    links = tuple(CustomLink(a, b, 6.0) for a, b in [(1, 2), (2, 3), (3, 4), (4, 1)])
    plates = (services.PlateForm("web", 132, 6, 4.0), services.PlateForm("flange", 82, 6, 4.0))
    geometry = services.GeometryForm(services.GeometryKind.PLATES, plates=plates)
    axis = services.CombinedAxisForm(geometry, W_EL_Y, W_PL_Y, 0.1)
    form = combined_form(
        240_000,
        1e6,
        0.0,
        compression=services.DeformationForm(geometry, OMEGA, NU),
        bending_y=axis,
        bending_z=None,
        custom_nodes=nodes,
        custom_links=links,
    )
    model = CSMBilinearModel(grade_material("1.4307"))
    outcome = services.run_combined(model, form)
    assert outcome.dimensions_source == "detected from your nodes and links"
    assert outcome.dimensions["t"] == 6.0
    assert (outcome.dimensions["b"], outcome.dimensions["h"]) == (
        pytest.approx(100.0),
        pytest.approx(150.0),
    )
    typed = services.run_combined(model, replace(form, rhs_t=5.0))
    assert typed.dimensions["t"] == 5.0
    assert any("Your value is used" in n for n in typed.notes)


def test_service_without_any_source_of_b_h_t_asks_for_them() -> None:
    plates = (services.PlateForm("web", 132, 6, 4.0),)
    geometry = services.GeometryForm(services.GeometryKind.PLATES, plates=plates)
    form = combined_form(
        240_000, 1e6, 0.0, compression=services.DeformationForm(geometry, OMEGA, NU),
        bending_y=services.CombinedAxisForm(geometry, W_EL_Y, W_PL_Y, 0.1), bending_z=None,
    )  # fmt: skip
    with pytest.raises(InvalidSectionError, match=r"please give b, h, t"):
        services.run_combined(CSMBilinearModel(grade_material("1.4307")), form)
    typed = services.run_combined(
        CSMBilinearModel(grade_material("1.4307")),
        replace(form, rhs_b=B, rhs_h=H, rhs_t=T),
    )
    assert typed.dimensions_source == "typed by you"
