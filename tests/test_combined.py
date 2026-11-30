"""B.6.4.1 to B.6.4.3: combined bending and axial compression, rectangular hollow sections
(B.21 to B.24), I-sections (B.25 to B.27, with B.23 and B.24) and circular hollow sections
(B.28, B.29).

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
from stainless_csm.core.errors import InvalidSectionError, NotApplicableError, NotBuiltYetError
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
from stainless_csm.sections.templates import Fabrication, PlateRole

N_RD, M_Y_RD, M_Z_RD = 600_000.0, 40e6, 25e6
AREA, B, H, T = 2800.0, 100.0, 150.0, 6.0
A_F = 1000 / 2800
# I-section (B.6.4.2): flange width b = 100 mm, flange thickness t_f = 10 mm, A = 2800 mm² (typed):
#     A − 2 b t_f = 2800 − 2 × 100 × 10 = 800   a = 800 / 2800 = 0.285714   1 − 0.5 a = 0.857143
AREA_I, B_I, T_F_I = 2800.0, 100.0, 10.0
A_I = 800 / 2800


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


def combine_chs(
    n_ed: float = 0.0,
    m_y_ed: float = 0.0,
    m_z_ed: float = 0.0,
    lam: float = 0.2,
    m_rd: float | None = M_Y_RD,
    m_ed: float | None = None,
    n_rd: float = N_RD,
):  # type: ignore[no-untyped-def]
    return check_combined(
        CombinedInput(
            SectionType.CHS,
            n_ed,
            m_y_ed,
            m_z_ed,
            n_rd,
            lam,
            None,
            None,
            AREA,
            m_rd=m_rd,
            m_ed=m_ed,
        )
    )


def combine_i(
    n_ed: float = 0.0,
    m_y_ed: float = 0.0,
    m_z_ed: float = 0.0,
    lam: float = 0.4,
    m_y_rd: float | None = M_Y_RD,
    m_z_rd: float | None = M_Z_RD,
    area: float = AREA_I,
    b: float = B_I,
    t_f: float = T_F_I,
):  # type: ignore[no-untyped-def]
    return check_combined(
        CombinedInput(
            SectionType.I_SECTION,
            n_ed,
            m_y_ed,
            m_z_ed,
            N_RD,
            lam,
            m_y_rd,
            m_z_rd,
            area,
            b,
            None,
            t_f,
        )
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


def test_b23_pure_biaxial_bending_of_an_rhs_with_n_equal_to_zero() -> None:
    # N_Ed = 0 is outside the wording "in combination with compression" of B.6.4.1(2); the engine
    # evaluates B.23 at n_csm = 0 (audit, biaxial note). n = 0:
    #   M_N,y = 40e6 × 1 / (1 − 0.5 × 0.5) = 53.3333e6, capped at M_csm,y,Rd = 40e6 (B.21)
    #   M_N,z = 25e6 × 1 / (1 − 0.5 × 0.357143) = 30.4348e6, capped at M_csm,z,Rd = 25e6 (B.22)
    #   α = 1.66 / (1 − 1.13 × 0²) = 1.66
    #   M_y,Ed = 20e6: 20e6 / 40e6 = 0.5;  M_z,Ed = 10e6: 10e6 / 25e6 = 0.4
    #   0.5^1.66 = 0.316439;  0.4^1.66 = 0.218484;  sum = 0.534923 <= 1
    r = combine(0.0, 20e6, 10e6)
    assert r.formula is CombinedFormula.B23
    assert r.n_csm == 0.0
    assert r.alpha == pytest.approx(1.66)
    assert r.m_n_y_rd == pytest.approx(40e6) and r.m_n_z_rd == pytest.approx(25e6)
    assert r.criterion == pytest.approx(0.534923, abs=1e-6)
    assert r.satisfied and r.reason is None
    assert r.curves.contour is not None
    # larger moments: 0.75^1.66 = 0.620089;  0.8^1.66 = 0.690656;  sum 1.310745 > 1: not satisfied
    # (each axis alone passes: 30e6 / 40e6 = 0.75 and 20e6 / 25e6 = 0.8)
    assert combine(0.0, 30e6, 0.0).satisfied and combine(0.0, 0.0, 20e6).satisfied
    both = combine(0.0, 30e6, 20e6)
    assert both.criterion == pytest.approx(1.310745, abs=1e-6)
    assert not both.satisfied


def test_b23_pure_biaxial_bending_of_an_i_section_with_n_equal_to_zero() -> None:
    # n = 0: M_N,y = 40e6 (B.25, capped), M_N,z = 25e6 (B.26, n <= a);  α_y = 2;
    #   α_z = 5 × 0 = 0, but not below 1, so α_z = 1
    #   M_y,Ed = 24e6: (24 / 40)² = 0.36;  M_z,Ed = 15e6: (15 / 25)¹ = 0.6;  sum 0.96 <= 1
    r = combine_i(0.0, 24e6, 15e6)
    assert r.formula is CombinedFormula.B23
    assert r.n_csm == 0.0
    assert (r.alpha, r.alpha_z) == (2.0, 1.0)
    assert r.m_n_y_rd == pytest.approx(40e6) and r.m_n_z_rd == pytest.approx(25e6)
    assert r.criterion == pytest.approx(0.96) and r.satisfied
    # M_y,Ed = 30e6: (30 / 40)² = 0.5625;  M_z,Ed = 20e6: 20 / 25 = 0.8;  sum 1.3625 > 1
    r = combine_i(0.0, 30e6, 20e6)
    assert r.criterion == pytest.approx(1.3625) and not r.satisfied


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


def test_every_section_of_b64_is_built_and_nothing_says_arrives_next() -> None:
    assert combine_i(100_000, 1e6).formula is CombinedFormula.B25
    assert combine_chs(100_000, m_ed=1e6).formula is CombinedFormula.B28
    assert combine(100_000, 1e6).formula is CombinedFormula.B21
    with pytest.raises(NotApplicableError) as error:
        combine(100_000, 1e6, section_type=SectionType.ANGLE)
    assert not isinstance(error.value, NotBuiltYetError)


@pytest.mark.parametrize("shape", [SectionType.CHANNEL, SectionType.T_SECTION, SectionType.ANGLE])
def test_channel_t_section_and_angle_are_outside_b64(shape: SectionType) -> None:
    with pytest.raises(NotApplicableError, match=r"EN 1993-1-1, 8\.2\.9") as error:
        combine(100_000, 1e6, section_type=shape)
    assert not isinstance(error.value, NotBuiltYetError)


# --- B.6.4.2: I-sections --------------------------------------------------------------------


def test_b25_reduces_the_major_axis_resistance() -> None:
    # n = 240 000 / 600 000 = 0.4;  M_N,y = 40e6 × (1 − 0.4) / 0.857143 = 24e6 / 0.857143 = 28e6
    #     (below M_csm,y,Rd, no cap);  M_y,Ed = 26e6: 26e6 / 28e6 = 0.928571 <= 1;
    #     M_y,Ed = 30e6: 1.071429 > 1
    r = combine_i(240_000, 26e6)
    assert r.formula is CombinedFormula.B25
    assert r.a == pytest.approx(A_I) and r.a_w is None and r.a_f is None
    assert r.m_n_y_rd == pytest.approx(28e6)
    assert r.criterion == pytest.approx(0.928571, abs=1e-6) and r.satisfied and r.reason is None
    assert r.alpha is None and r.alpha_z is None and r.m_n_z_rd is None
    worse = combine_i(240_000, 30e6)
    assert worse.criterion == pytest.approx(1.071429, abs=1e-6) and not worse.satisfied


def test_b25_is_capped_at_the_bending_resistance() -> None:
    # n = 60 000 / 600 000 = 0.1: uncapped 40e6 × 0.9 / 0.857143 = 42e6 > 40e6, so M_N,y = 40e6;
    #     M_y,Ed = 38e6: 0.95.  n = 0 (pure bending): 40e6 / 0.857143 = 46.67e6, capped: 40e6
    r = combine_i(60_000, 38e6)
    assert r.m_n_y_rd == pytest.approx(40e6) and r.criterion == pytest.approx(0.95)
    assert combine_i(0.0, 30e6).m_n_y_rd == pytest.approx(40e6)
    # just past the kink n = 0.5 a = 0.142857: n = 0.15: 40e6 × 0.85 / 0.857143 = 39.6667e6 < 40e6
    assert combine_i(90_000, 1e6).m_n_y_rd == pytest.approx(39_666_666.67, rel=1e-8)
    step = next(s for s in combine_i(60_000, 1e6).trace if s.symbol == "M_N,csm,y,Rd")
    assert "capped at M_csm,y,Rd" in step.substituted and "prints <" in step.description


def test_b26_does_not_reduce_the_minor_axis_resistance_up_to_n_equal_a() -> None:
    # n = 120 000 / 600 000 = 0.2 <= a = 0.285714: M_N,z = M_csm,z = 25e6;  M_z,Ed = 20e6: 0.8
    r = combine_i(120_000, 0.0, 20e6)
    assert r.formula is CombinedFormula.B26
    assert r.m_n_z_rd == pytest.approx(25e6) and r.m_n_y_rd is None
    assert r.criterion == pytest.approx(0.8) and r.satisfied
    # the boundary n = a belongs to B.26: A = 2000, b = 100, t_f = 5: a = 1000 / 2000 = 0.5,
    # n = 300 000 / 600 000 = 0.5
    edge = combine_i(300_000, 0.0, 20e6, area=2000.0, t_f=5.0)
    assert edge.formula is CombinedFormula.B26 and edge.m_n_z_rd == pytest.approx(25e6)
    just_over = combine_i(300_001, 0.0, 20e6, area=2000.0, t_f=5.0)
    assert just_over.formula is CombinedFormula.B27


def test_b27_is_the_parabola_above_a() -> None:
    # n = 300 000 / 600 000 = 0.5 > a = 0.285714: (n − a) / (1 − a) = 0.214286 / 0.714286 = 0.3,
    #     squared 0.09;  M_N,z = 25e6 × (1 − 0.09) = 22.75e6;
    #     M_z,Ed = 20e6: 20e6 / 22.75e6 = 0.879121
    r = combine_i(300_000, 0.0, 20e6)
    assert r.formula is CombinedFormula.B27
    assert r.m_n_z_rd == pytest.approx(22.75e6)
    assert r.criterion == pytest.approx(0.879121, abs=1e-6) and r.satisfied
    # n = 0.9: (0.9 − 0.285714) / 0.714286 = 0.86; squared 0.7396; M_N,z = 25e6 × 0.2604 = 6.51e6
    r = combine_i(540_000, 0.0, 7e6)
    assert r.m_n_z_rd == pytest.approx(6.51e6)
    assert r.criterion == pytest.approx(7 / 6.51, rel=1e-9) and not r.satisfied
    assert r.reason is None  # above 1 by the criterion itself, not by the n_csm rule


def test_a_of_an_i_section_is_capped_at_one_half() -> None:
    # A = 2800, b = 100, t_f = 2.5: 2 b t_f = 500, a = 2300 / 2800 = 0.821429, capped: a = 0.5,
    #     1 − 0.5 a = 0.75;  n = 0.4: M_N,y = 40e6 × 0.6 / 0.75 = 32e6
    r = combine_i(240_000, 30e6, t_f=2.5)
    assert r.a == 0.5 and r.m_n_y_rd == pytest.approx(32e6)
    step = next(s for s in r.trace if s.symbol == "a")
    assert "capped at 0.5" in step.substituted
    # a below the cap is used as it is
    assert combine_i(240_000, 30e6).a == pytest.approx(A_I)


def test_b23_for_an_i_section_uses_alpha_y_2_and_alpha_z_5n() -> None:
    # n = 0.4: M_N,y = 28e6 (B.25); a = 0.285714: (0.4 − a)/(1 − a) = 0.114286 / 0.714286 = 0.16,
    #     squared 0.0256, M_N,z = 25e6 × 0.9744 = 24.36e6;  α_y = 2, α_z = 5 × 0.4 = 2
    #     M_y,Ed = 14e6: 0.5² = 0.25;  M_z,Ed = 12e6: (12 / 24.36)² = 0.492611² = 0.242665
    #     sum 0.492665 <= 1
    r = combine_i(240_000, 14e6, 12e6)
    assert r.formula is CombinedFormula.B23
    assert (r.alpha, r.alpha_z) == (2.0, pytest.approx(2.0))
    assert r.m_n_y_rd == pytest.approx(28e6) and r.m_n_z_rd == pytest.approx(24.36e6)
    assert r.criterion == pytest.approx(0.492665, abs=1e-6) and r.satisfied
    # M_y,Ed = 24e6: (24 / 28)² = 0.734694;  M_z,Ed = 15e6: (15 / 24.36)² = 0.379164;  sum 1.113858
    r = combine_i(240_000, 24e6, 15e6)
    assert r.criterion == pytest.approx(1.113858, abs=1e-6) and not r.satisfied
    # n = 0.5: α_z = 2.5;  M_N,y = 40e6 × 0.5 / 0.857143 = 23.3333e6, M_N,z = 22.75e6;
    #     M_y,Ed = 10e6: (10 / 23.3333)² = 0.428571² = 0.183673;  M_z,Ed = 10e6:
    #     (10 / 22.75)^2.5 = 0.43956^2.5 = 0.12813 (0.43956² = 0.193214 times √0.43956 = 0.66299)
    r = combine_i(300_000, 10e6, 10e6)
    assert r.alpha_z == pytest.approx(2.5)
    assert r.criterion == pytest.approx(0.183673 + (10 / 22.75) ** 2.5, abs=1e-6)
    assert r.criterion == pytest.approx(0.3118, abs=1e-4)


def test_b23_alpha_z_is_never_below_one_for_an_i_section() -> None:
    # n = 60 000 / 600 000 = 0.1: 5 n = 0.5 < 1, so α_z = 1;  M_N,y = 40e6 (cap), M_N,z = 25e6
    #     (n <= a);  M_y,Ed = 20e6: 0.5² = 0.25;  M_z,Ed = 10e6: (10 / 25)¹ = 0.4;  sum 0.65
    r = combine_i(60_000, 20e6, 10e6)
    assert r.alpha_z == 1.0 and r.alpha == 2.0
    assert r.criterion == pytest.approx(0.65) and r.satisfied
    # n = 0.2: 5 n = 1 exactly: α_z = 1;  n = 0.2 + a bit: 5 n > 1
    assert combine_i(120_000, 1e6, 1e6).alpha_z == pytest.approx(1.0)
    assert combine_i(126_000, 1e6, 1e6).alpha_z == pytest.approx(1.05)  # n = 0.21


def test_i_section_slender_goes_to_b24_with_its_own_resistances() -> None:
    # λ_p,cs = 0.7 > 0.60: n = 180 000 / 600 000 = 0.3;  M_y,Ed / M_csm,y,Rd = 10e6 / 40e6 = 0.25;
    #     M_z,Ed / M_csm,z,Rd = 5e6 / 25e6 = 0.2;  sum 0.75 (no a, no M_N)
    r = combine_i(180_000, 10e6, 5e6, lam=0.7)
    assert r.formula is CombinedFormula.B24
    assert r.criterion == pytest.approx(0.75) and r.satisfied
    assert r.a is None and r.m_n_y_rd is None and r.curves.contour is None
    # the limit itself, 0.60, is still B.25 to B.27 and B.23
    assert combine_i(180_000, 10e6, 5e6, lam=0.60).formula is CombinedFormula.B23
    assert [s.clause for s in r.trace][-1] == "B.6.4.2"


def test_i_section_n_csm_of_one_or_more_is_not_satisfied_with_a_reason() -> None:
    # n = 660 000 / 600 000 = 1.1 (and n = 1): no moment capacity; B.25 would be (1 − n) <= 0 and
    # B.27 gives 25e6 × [1 − ((1 − a) / (1 − a))²] = 0 at n = 1
    for n_ed, my, mz, formula in (
        (660_000, 1e6, 0.0, CombinedFormula.B25),
        (600_000, 1e6, 0.0, CombinedFormula.B25),
        (660_000, 0.0, 1e6, CombinedFormula.B27),
        (600_000, 0.0, 1e6, CombinedFormula.B27),
        (600_000, 1e6, 1e6, CombinedFormula.B23),
    ):
        r = combine_i(n_ed, my, mz)
        assert r.formula is formula
        assert not r.satisfied and r.criterion is None
        assert r.m_n_y_rd is None and r.m_n_z_rd is None
        assert r.reason is not None and "alone reaches N_csm,Rd" in r.reason
        assert "B.25 and B.27" in r.reason
        assert r.curves.contour is None
    # just below 1: a small positive capacity, n = 0.99: M_N,z = 25e6 [1 − (0.704286 / 0.714286)²]
    #     = 25e6 × (1 − 0.972196) = 0.695e6
    r = combine_i(594_000, 0.0, 0.5e6)
    assert r.m_n_z_rd == pytest.approx(25e6 * (1 - (0.704286 / 0.714286) ** 2), rel=1e-4)
    assert r.m_n_z_rd == pytest.approx(0.695e6, rel=1e-2) and r.satisfied


def test_i_section_axial_force_only() -> None:
    r = combine_i(300_000)
    assert r.formula is CombinedFormula.AXIAL and r.satisfied and r.criterion == 0.5


def test_i_section_flanges_larger_than_the_area_are_invalid() -> None:
    # 2 × 200 × 8 = 3200 > A = 2800
    with pytest.raises(InvalidSectionError, match="flanges"):
        combine_i(100_000, 1e6, b=200.0, t_f=8.0)
    with pytest.raises(InvalidSectionError, match="t_f"):
        combine_i(100_000, 1e6, t_f=0.0)


def test_i_section_curves() -> None:
    r = combine_i(240_000, 14e6, 12e6)
    curves = r.curves
    assert curves.y_curve is not None and curves.z_curve is not None
    # B.25: flat at 1 to n = a / 2, B.27: flat at 1 to n = a, then (1 − ((n − a)/(1 − a))²)
    y = dict(curves.y_curve)
    z = dict(curves.z_curve)
    assert y[0.0] == 1.0 and y[1.0] == 0.0 and y[0.5 * A_I] == pytest.approx(1.0)
    assert y[0.5] == pytest.approx(0.5 / 0.857143, rel=1e-5)
    assert z[0.0] == 1.0 and z[A_I] == 1.0 and z[1.0] == 0.0
    assert z[0.5] == pytest.approx(0.91)  # 1 − 0.3² (hand value above)
    # α_csm,z: 1 up to n = 0.2, then 5 n
    alpha = dict(curves.alpha_curve)
    assert alpha[0.0] == 1.0 and alpha[0.2] == 1.0 and alpha[0.5] == pytest.approx(2.5)
    assert alpha[1.0] == 5.0
    # contour at n = 0.4 (α_y = 2, α_z = 2): x² + z² = 1, i.e. a quarter circle
    assert curves.contour is not None
    x, zz = curves.contour[20]
    assert x == 0.5 and zz == pytest.approx(math.sqrt(0.75))
    # n = 0.1: α_y = 2, α_z = 1: z = 1 − x²
    low = dict(combine_i(60_000, 1e6, 1e6).curves.contour or ())
    assert low[0.5] == pytest.approx(0.75)


def test_i_section_trace_symbols_and_sources() -> None:
    r = combine_i(240_000, 14e6, 12e6)
    assert [s.symbol for s in r.trace] == [
        "N_Ed", "M_y,Ed", "M_z,Ed", "λ_p,cs vs 0.60", "n_csm", "a", "M_N,csm,y,Rd",
        "M_N,csm,z,Rd", "α_csm,y", "α_csm,z", "criterion (B.23)",
    ]  # fmt: skip
    for step in r.trace:
        assert step.source is not None and step.latex
        assert step.clause in (*CLAUSES, "input")
    assert any(
        s.clause == "B.6.4.2" and "Annex B criterion alone" in n for s in r.trace for n in r.notes
    )


def test_the_rhs_results_still_carry_alpha_z_equal_to_alpha() -> None:
    r = combine(240_000, 20e6, 10e6)
    assert r.alpha == r.alpha_z and r.a is None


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


# --- B.6.4.2 through the service: rolled I 200 x 100 x 5.6 x 8.5, r = 12, 1.4301 -------------

I_A, I_B, I_TF = 2848.0, 100.0, 8.5  # A typed (about 2848 mm² with the root fillets)
I_WEL_Y, I_WPL_Y = 194_300.0, 220_600.0
I_WEL_Z, I_WPL_Z = 28_387.0, 43_935.0  # typed (flanges 2 × 8.5 × 100³/12 + web, no fillets)


def i_geometry(k_web: float, k_flange: float) -> services.GeometryForm:
    return services.GeometryForm(
        services.GeometryKind.TEMPLATE,
        shape=SectionType.I_SECTION,
        fabrication=Fabrication.ROLLED,
        h=200,
        b=100,
        tw=5.6,
        tf=8.5,
        r=12,
        k_sigma={PlateRole.WEB: k_web, PlateRole.FLANGE: k_flange},
    )


def i_form(n_ed: float, m_y_ed: float, m_z_ed: float, **changes: object) -> services.CombinedForm:
    fields: dict[str, object] = {
        "section_type": SectionType.I_SECTION,
        "compression": services.DeformationForm(i_geometry(4.0, 0.43), OMEGA, NU),
        "area": I_A,
        "gamma_m0": GAMMA_M0,
        "n_ed": n_ed,
        "m_y_ed": m_y_ed,
        "m_z_ed": m_z_ed,
        "bending_y": services.CombinedAxisForm(i_geometry(23.9, 0.43), I_WEL_Y, I_WPL_Y, 0.1),
        "bending_z": services.CombinedAxisForm(i_geometry(23.9, 0.43), I_WEL_Z, I_WPL_Z, 0.1),
    }
    fields.update(changes)
    return services.CombinedForm(**fields)  # type: ignore[arg-type]


def test_service_rolled_i_section_through_compression_and_both_bending_axes() -> None:
    model = CSMBilinearModel(grade_material("1.4301"))
    # compression, k_σ web 4 on c_w = 159, flange 0.43 on c_f = 35.2: σ_cr,web = 4 K (5.6/159)²
    # = 896.9, λ = √(210/896.9) = 0.4839 (the flange gives 0.2153): B.6 gives 0.25 / λ^3.6 = 3.411
    lam = math.sqrt(FY / sigma_cr_i(4.0, 5.6, 159.0))
    ratio = strain_ratio(lam)
    assert lam == pytest.approx(0.4839, abs=1e-4) and ratio == pytest.approx(3.411, abs=1e-3)
    f_csm = FY + E_SH * EPS_Y * (ratio - 1)  # B.16 with B.17
    n_rd = I_A * f_csm / GAMMA_M0
    n_ed = 0.5 * n_rd  # n = 0.5: above a = 0.403, so B.27 for the minor axis
    outcome = services.run_combined(model, i_form(n_ed, 12e6, 1.5e6))
    r = outcome.result
    assert outcome.compression.result.resistance == pytest.approx(n_rd)
    assert r.lambda_p_cs == pytest.approx(lam) and r.lambda_p_cs <= 0.60

    # bending, both flanges and the web far from governing: ratio held to Ω = 15 (λ = 0.2153)
    assert outcome.bending_y is not None and outcome.bending_z is not None
    shape_y, shape_z = I_WEL_Y / I_WPL_Y, I_WEL_Z / I_WPL_Z
    m_y_rd = I_WPL_Y * FY / GAMMA_M0 * (1 + E_SH / E * shape_y * 14 - (1 - shape_y) / 15**2)
    m_z_rd = I_WPL_Z * FY / GAMMA_M0 * (1 + E_SH / E * shape_z * 14 - (1 - shape_z) / 15**1.2)
    assert outcome.bending_y.result.design_resistance == pytest.approx(m_y_rd)
    assert outcome.bending_z.result.design_resistance == pytest.approx(m_z_rd)

    # B.25, B.27 and B.23 by hand
    a = (I_A - 2 * I_B * I_TF) / I_A
    assert a == pytest.approx(0.40309, abs=1e-5)
    n = 0.5
    mn_y = min(m_y_rd * (1 - n) / (1 - 0.5 * a), m_y_rd)
    mn_z = m_z_rd * (1 - ((n - a) / (1 - a)) ** 2)
    crit = (12e6 / mn_y) ** 2 + (1.5e6 / mn_z) ** (5 * n)
    assert r.formula is CombinedFormula.B23
    assert r.a == pytest.approx(a) and r.n_csm == pytest.approx(n)
    assert r.m_n_y_rd == pytest.approx(mn_y) and r.m_n_z_rd == pytest.approx(mn_z)
    assert (r.alpha, r.alpha_z) == (2.0, pytest.approx(2.5))
    assert r.criterion == pytest.approx(crit)
    assert (outcome.dimensions["b"], outcome.dimensions["t_f"]) == (I_B, I_TF)
    assert outcome.dimensions_source == "from the section template"

    # each axis alone, and the formula it lands on
    only_y = services.run_combined(model, i_form(n_ed, 12e6, 0.0, bending_z=None)).result
    assert only_y.formula is CombinedFormula.B25
    assert only_y.criterion == pytest.approx(12e6 / mn_y)
    only_z = services.run_combined(model, i_form(n_ed, 0.0, 1.5e6, bending_y=None)).result
    assert only_z.formula is CombinedFormula.B27 and only_z.criterion == pytest.approx(1.5e6 / mn_z)
    low_n = services.run_combined(model, i_form(0.2 * n_rd, 0.0, 1.5e6, bending_y=None)).result
    assert low_n.formula is CombinedFormula.B26 and low_n.criterion == pytest.approx(1.5e6 / m_z_rd)


def sigma_cr_i(k: float, t: float, c: float) -> float:
    return k * K_PLATE * (t / c) ** 2


def test_service_i_section_trace_has_every_component() -> None:
    model = CSMBilinearModel(grade_material("1.4301"))
    outcome = services.run_combined(model, i_form(300_000, 12e6, 1.5e6))
    symbols = [s.symbol for s in outcome.trace]
    assert len(symbols) == len(set(symbols))
    assert "M_csm,c,Rd [bending z-z]" in symbols and symbols[-1] == "criterion (B.23)"
    assert "a" in symbols and "α_csm,z" in symbols


def test_service_i_section_dimensions_template_detected_and_typed() -> None:
    model = CSMBilinearModel(grade_material("1.4301"))
    # a drawn I: web 94 long (centre-line), flanges 100 wide, t_f = 8.5 (equal flanges)
    nodes = tuple(
        CustomNode(i, x, y)
        for i, (x, y) in enumerate(
            [(0, 0), (50, 0), (100, 0), (50, 191.5), (0, 191.5), (100, 191.5)], start=1
        )
    )
    links = (
        CustomLink(1, 2, 8.5),
        CustomLink(2, 3, 8.5),
        CustomLink(2, 4, 5.6),
        CustomLink(5, 4, 8.5),
        CustomLink(4, 6, 8.5),
    )
    plates = (
        services.PlateForm("web", 159, 5.6, 4.0),
        services.PlateForm("flange", 35.2, 8.5, 0.43),
    )
    geometry = services.GeometryForm(services.GeometryKind.PLATES, plates=plates)
    axis = services.CombinedAxisForm(geometry, I_WEL_Y, I_WPL_Y, 0.1)
    form = i_form(
        200_000, 5e6, 0.0,
        compression=services.DeformationForm(geometry, OMEGA, NU),
        bending_y=axis, bending_z=None, custom_nodes=nodes, custom_links=links,
    )  # fmt: skip
    outcome = services.run_combined(model, form)
    assert outcome.dimensions_source == "detected from your nodes and links"
    assert outcome.dimensions["t_f"] == 8.5 and outcome.dimensions["b"] == pytest.approx(100.0)
    typed = services.run_combined(model, replace(form, i_t_f=9.0))
    assert typed.dimensions["t_f"] == 9.0 and any("Your value is used" in n for n in typed.notes)

    # unequal flanges: the standard does not say which flange, so the user must type b and t_f
    unequal_nodes = (
        CustomNode(1, 0, 0), CustomNode(2, 50, 0), CustomNode(3, 100, 0),
        CustomNode(4, 50, 191.5), CustomNode(5, 20, 191.5), CustomNode(6, 80, 191.5),
    )  # fmt: skip
    unequal = replace(form, custom_nodes=unequal_nodes)
    with pytest.raises(InvalidSectionError, match=r"type the b and t_f you want used"):
        services.run_combined(model, unequal)
    chosen = services.run_combined(model, replace(unequal, i_b=100.0, i_t_f=8.5))
    assert chosen.dimensions["b"] == 100.0 and chosen.dimensions_source == "typed by you"


def test_service_i_section_refuses_another_template_and_tension() -> None:
    model = CSMBilinearModel(grade_material("1.4301"))
    with pytest.raises(InvalidSectionError, match="different shape"):
        services.run_combined(
            model,
            i_form(
                1e5, 1e6, 0.0, compression=services.DeformationForm(rhs_geometry(4, 4), OMEGA, NU)
            ),
        )
    with pytest.raises(NotApplicableError, match="tension"):
        services.run_combined(model, i_form(-1e4, 1e6, 0.0))


# --- B.6.4.3: circular hollow sections -----------------------------------------------------
#
# Typed values: N_csm,Rd = 600 000 N, M_csm,c,Rd = 40e6 N mm (the design resistance, any axis).


def test_b28_within_limits() -> None:
    # λ_c,cs = 0.2 <= 0.27: B.28;  n = 300 000 / 600 000 = 0.5
    #     n^1.7 = exp(1.7 ln 0.5) = exp(−1.178353) = 0.307786;  M_N = 40e6 × (1 − 0.307786)
    #     = 27.68856e6;  M_Ed = 20e6: 20e6 / 27.68856e6 = 0.722320 <= 1;  M_Ed = 30e6: 1.083480 > 1
    r = combine_chs(300_000, m_ed=20e6)
    assert r.formula is CombinedFormula.B28
    assert r.n_csm == pytest.approx(0.5) and r.lambda_p_cs == 0.2
    assert r.m_n_rd == pytest.approx(27.68856e6, rel=1e-6)
    assert r.criterion == pytest.approx(0.722320, abs=1e-6)
    assert r.satisfied and r.reason is None and r.m_ed == 20e6
    assert r.a_w is None and r.a_f is None and r.a is None and r.alpha is None
    assert r.m_n_y_rd is None and r.m_n_z_rd is None and r.curves.contour is None
    over = combine_chs(300_000, m_ed=30e6)
    assert over.criterion == pytest.approx(1.083480, abs=1e-6) and not over.satisfied
    assert over.reason is None
    for step in r.trace:
        assert step.clause in (*CLAUSES, "input")
        assert step.source is not None


def test_b28_at_n_close_to_one_and_at_or_above_one() -> None:
    # n = 570 000 / 600 000 = 0.95;  0.95^1.7 = exp(1.7 × (−0.0512933)) = exp(−0.0871986) = 0.916495
    #     M_N = 40e6 × 0.083505 = 3.34020e6;  M_Ed = 3e6: 0.89814 (satisfied);  4e6: 1.19757 (not)
    near = combine_chs(570_000, m_ed=3e6)
    assert near.m_n_rd == pytest.approx(3.34020e6, rel=1e-5)
    assert near.criterion == pytest.approx(0.89814, abs=1e-4) and near.satisfied
    assert combine_chs(570_000, m_ed=4e6).criterion == pytest.approx(1.19757, abs=1e-4)
    # n = 1: 1 − 1^1.7 = 0, n = 1.1: 1 − 1.1^1.7 < 0: no capacity, never shown
    for n_ed in (600_000, 660_000):
        r = combine_chs(n_ed, m_ed=1e6)
        assert r.formula is CombinedFormula.B28 and not r.satisfied
        assert r.criterion is None and r.m_n_rd is None
        assert r.reason is not None and "alone reaches" in r.reason and "B.28" in r.reason
        assert all(step.value >= 0 for step in r.trace if step.symbol.startswith("M_N"))


def test_b29_for_a_slender_tube() -> None:
    # λ_c,cs = 0.4 > 0.27: B.29;  n = 0.5;  M_Ed = 20e6: 20e6 / 40e6 = 0.5;  0.5 + 0.5 = 1.0 <= 1
    #     M_Ed = 21e6: 0.5 + 0.525 = 1.025 > 1
    r = combine_chs(300_000, m_ed=20e6, lam=0.4)
    assert r.formula is CombinedFormula.B29
    assert r.criterion == pytest.approx(1.0) and r.satisfied and r.m_n_rd is None
    assert combine_chs(300_000, m_ed=21e6, lam=0.4).criterion == pytest.approx(1.025)
    assert not combine_chs(300_000, m_ed=21e6, lam=0.4).satisfied
    # n = 1.1 with M_Ed = 1e6: 1.1 + 0.025 = 1.125, not satisfied, B.29 is linear and just evaluated
    high = combine_chs(660_000, m_ed=1e6, lam=0.4)
    assert high.criterion == pytest.approx(1.125) and not high.satisfied
    assert high.reason is not None and "alone reaches" in high.reason


def test_the_boundary_lambda_0_27_belongs_to_b28() -> None:
    # "λ_c,cs ≤ 0,27" is B.28;  0.27 gives B.28, just above it B.29
    assert combine_chs(300_000, m_ed=1e6, lam=0.27).formula is CombinedFormula.B28
    assert combine_chs(300_000, m_ed=1e6, lam=0.2700001).formula is CombinedFormula.B29
    assert combine_chs(300_000, m_ed=1e6, lam=0.0).formula is CombinedFormula.B28


def test_the_two_moments_are_combined_as_a_resultant_and_traced_as_derived() -> None:
    # M_y,Ed = 3e6, M_z,Ed = 4e6: √(9e12 + 16e12) = 5e6, as if M_Ed = 5e6 (3-4-5)
    pair = combine_chs(300_000, 3e6, 4e6)
    single = combine_chs(300_000, m_ed=5e6)
    assert pair.m_ed == pytest.approx(5e6) and pair.criterion == pytest.approx(single.criterion)
    assert pair.formula is CombinedFormula.B28
    # the resultant is a derived step citing the rotational symmetry, and the notes say so
    step = next(s for s in pair.trace if s.symbol == "M_Ed")
    assert step.value == pytest.approx(5e6) and step.source.kind.value == "derived"
    assert "rotational symmetry" in step.source.citation and "not printed" in step.source.citation
    assert any("not print" in note and "rotational symmetry" in note for note in pair.notes)
    assert not any("rotational" in note for note in single.notes)
    # slender: B.29 with the resultant: 0.5 + 5e6 / 40e6 = 0.625
    assert combine_chs(300_000, 3e6, 4e6, lam=0.4).criterion == pytest.approx(0.625)
    # one component only is the resultant too
    assert combine_chs(300_000, 0.0, 5e6).criterion == pytest.approx(single.criterion)


def test_both_forms_of_the_moment_are_an_error() -> None:
    with pytest.raises(InvalidSectionError, match=r"either M_Ed or the pair"):
        combine_chs(300_000, 3e6, 4e6, m_ed=5e6)
    with pytest.raises(InvalidSectionError, match=r"M_Ed must be zero or more"):
        combine_chs(300_000, m_ed=-1.0)
    with pytest.raises(InvalidSectionError, match=r"M_Ed must be a number"):
        combine_chs(300_000, m_ed=float("nan"))
    with pytest.raises(InvalidSectionError, match=r"M_csm,c,Rd"):
        combine_chs(300_000, m_ed=1e6, m_rd=None)


def test_chs_tension_is_refused_and_no_moment_is_the_axial_check() -> None:
    with pytest.raises(NotApplicableError, match=r"tension"):
        combine_chs(-1.0, m_ed=1e6)
    ok = combine_chs(300_000, m_ed=0.0, m_rd=None)
    assert ok.formula is CombinedFormula.AXIAL and ok.criterion == pytest.approx(0.5)
    assert ok.satisfied and ok.m_ed == 0.0 and any("M_Ed is zero" in n for n in ok.notes)
    over = combine_chs(660_000, m_rd=None)
    assert not over.satisfied and over.reason


def test_chs_interaction_curve_points() -> None:
    # B.28: M_N / M = 1 − n^1.7 from (0, 1) to (1, 0); at n = 0.5 it is 0.692214;
    # B.29: the line 1 − n, at n = 0.5 it is 0.5
    r = combine_chs(300_000, m_ed=20e6)
    b28, b29 = r.curves.chs_b28, r.curves.chs_b29
    assert b28 is not None and b29 is not None
    assert b28[0] == (0.0, 1.0) and b28[-1] == (1.0, 0.0)
    assert b29[0] == (0.0, 1.0) and b29[-1] == (1.0, 0.0)
    assert dict(b28)[0.5] == pytest.approx(0.692214, abs=1e-6)
    assert dict(b29)[0.5] == pytest.approx(0.5)
    assert all(b28[i][1] >= b28[i + 1][1] for i in range(len(b28) - 1))
    # B.28 lies above the B.29 line between the ends (1.7 > 1 keeps more capacity)
    assert all(a[1] >= b[1] for a, b in zip(b28, b29, strict=True))
    assert combine(240_000, 30e6).curves.chs_b28 is None  # the other sections have none


# --- B.6.4.3 through the service: a CHS template with compression and bending ---------------
#
# 1.4307: f_y = 210, E = 200 000, ν = 0.3. B.11: σ_cr,c = E / √(3 (1 − ν²)) × 2t/d, with
# √(3 × 0.91) = 1.652271 so E / 1.652271 = 121 042.9 N/mm².
#   stocky: d = 100, t = 2.5:  2t/d = 0.05,  σ_cr,c = 6052.1,   λ_c,cs = √(210 / 6052.1) = 0.18627
#   slender: d = 150, t = 1.0: 2t/d = 0.01333, σ_cr,c = 1613.9, λ_c,cs = √(210 / 1613.9) = 0.36072
# A = π d t (typed), W_el and W_pl typed.


def chs_geometry(d: float, t: float) -> services.GeometryForm:
    return services.GeometryForm(services.GeometryKind.CHS, d=d, t=t)


def chs_form(d: float, t: float, n_ed: float, **changes: object) -> services.CombinedForm:
    fields: dict[str, object] = {
        "section_type": SectionType.CHS,
        "compression": services.DeformationForm(chs_geometry(d, t), OMEGA, NU),
        "area": math.pi * d * t,
        "gamma_m0": GAMMA_M0,
        "n_ed": n_ed,
        "m_y_ed": None,
        "m_z_ed": None,
        "m_ed": 1e6,
        "bending": services.CombinedAxisForm(chs_geometry(d, t), 30e3, 40e3, 0.1),
    }
    fields.update(changes)
    return services.CombinedForm(**fields)  # type: ignore[arg-type]


def sigma_cr_tube(d: float, t: float) -> float:
    return E / math.sqrt(3 * (1 - NU**2)) * 2 * t / d


def test_service_stocky_chs_is_b28() -> None:
    model = CSMBilinearModel(grade_material("1.4307"))
    lam = math.sqrt(210.0 / sigma_cr_tube(100, 2.5))
    assert lam == pytest.approx(0.18627, abs=1e-5) and lam <= 0.27
    outcome = services.run_combined(model, chs_form(100, 2.5, 100_000.0, m_ed=3e6))
    r = outcome.result
    assert r.formula is CombinedFormula.B28
    assert r.lambda_p_cs == pytest.approx(lam)
    assert outcome.compression.result.resistance == pytest.approx(167_818.16, rel=1e-6)
    assert outcome.bending is not None and outcome.bending_y is None and outcome.bending_z is None
    m_rd = outcome.bending.result.design_resistance
    assert m_rd == pytest.approx(8_293_126.1, rel=1e-6)
    # n = 100 000 / 167 818.16 = 0.595883;  n^1.7 = 0.414738;  M_N = 8 293 126 × 0.585262
    #     = 4 853 652;  3e6 / 4 853 652 = 0.618091
    assert r.n_csm == pytest.approx(0.595883, abs=1e-6)
    assert r.m_n_rd == pytest.approx(4_853_652, rel=1e-6)
    assert r.criterion == pytest.approx(0.618091, abs=1e-6) and r.satisfied
    assert outcome.dimensions == {} and outcome.dimensions_source == "not used"
    assert [s.symbol for s in outcome.trace][-1] == "criterion (B.28)"
    assert any(s.symbol.endswith("[bending]") for s in outcome.trace)
    assert any(s.symbol.endswith("[compression]") for s in outcome.trace)


def test_service_slender_chs_is_b29_and_the_pair_of_moments_is_a_resultant() -> None:
    model = CSMBilinearModel(grade_material("1.4307"))
    lam = math.sqrt(210.0 / sigma_cr_tube(150, 1.0))
    assert lam == pytest.approx(0.36072, abs=1e-5) and lam > 0.27
    outcome = services.run_combined(model, chs_form(150, 1.0, 40_000.0, m_ed=2e6))
    r = outcome.result
    assert r.formula is CombinedFormula.B29 and r.lambda_p_cs == pytest.approx(lam)
    assert outcome.compression.result.resistance == pytest.approx(87_024.44, rel=1e-6)
    assert outcome.bending is not None
    assert outcome.bending.result.design_resistance == pytest.approx(5_540_148.2, rel=1e-6)
    # 40 000 / 87 024.44 = 0.459641;  2e6 / 5 540 148.2 = 0.361001;  sum 0.820642
    assert r.criterion == pytest.approx(0.820642, abs=1e-6) and r.satisfied
    # 1.2e6 and 1.6e6: resultant 2e6, the same result
    pair = services.run_combined(
        model, chs_form(150, 1.0, 40_000.0, m_ed=None, m_y_ed=1.2e6, m_z_ed=1.6e6)
    )
    assert pair.result.criterion == pytest.approx(r.criterion) and pair.result.m_ed == 2e6


def test_service_chs_refusals() -> None:
    model = CSMBilinearModel(grade_material("1.4307"))
    with pytest.raises(InvalidSectionError, match=r"not both"):
        services.run_combined(model, chs_form(100, 2.5, 1e5, m_y_ed=1e6, m_z_ed=0.0))
    with pytest.raises(InvalidSectionError, match=r"needs the design moment"):
        services.run_combined(model, chs_form(100, 2.5, 1e5, m_ed=None))
    with pytest.raises(InvalidSectionError, match=r"bending inputs"):
        services.run_combined(model, chs_form(100, 2.5, 1e5, bending=None))
    axis = services.CombinedAxisForm(chs_geometry(100, 2.5), 30e3, 40e3, 0.1)
    with pytest.raises(InvalidSectionError, match=r"bends alike about every axis"):
        services.run_combined(model, chs_form(100, 2.5, 1e5, bending_y=axis))
    with pytest.raises(NotApplicableError, match=r"tension"):
        services.run_combined(model, chs_form(100, 2.5, -1e4))
    # zero moment needs no bending inputs
    none = services.run_combined(model, chs_form(100, 2.5, 1e5, m_ed=0.0, bending=None))
    assert none.result.formula is CombinedFormula.AXIAL and none.bending is None
    # an RHS still needs both moments, and refuses the single one
    with pytest.raises(InvalidSectionError, match=r"m_y_ed and m_z_ed"):
        services.run_combined(model, combined_form(1e5, None, 0.0))  # type: ignore[arg-type]
    with pytest.raises(InvalidSectionError, match=r"m_y_ed and m_z_ed"):
        services.run_combined(model, combined_form(1e5, 1e6, 0.0, m_ed=1e6))
