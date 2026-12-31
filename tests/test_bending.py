"""B.6.3.1 to B.6.3.3: CSM bending, Formulas B.18 to B.20, Table B.2, ε_csm,max (unsymmetric)."""

import dataclasses
import math
from collections.abc import Callable
from typing import Any

import pytest

from helpers import GAMMA_M0, NU, OMEGA, E, grade_material
from stainless_csm import services
from stainless_csm.core.enums import SectionType, StainlessFamily
from stainless_csm.core.errors import (
    InvalidMaterialError,
    InvalidSectionError,
    NotApplicableError,
    NotBuiltYetError,
)
from stainless_csm.core.trace import CalcTrace, SourceKind, source_of
from stainless_csm.csm.bending import (
    BendingAxis,
    BendingFormula,
    BendingInput,
    BendingResult,
    CSMBending,
    DesignAxisMethod,
    NeutralAxisInput,
    about_axis_of_symmetry,
    check_scope,
    formula_for,
    moment_at,
    moment_b19,
    moment_b20,
    require_neutral_axis,
    requires_max_strain,
    table_b2_row,
    table_b2_rows,
)
from stainless_csm.csm.deformation_capacity import (
    CapSource,
    CSMDeformationCapacity,
    DeformationResult,
    SectionFamily,
    Zone,
)
from stainless_csm.csm.equilibrium import equilibrium_axis
from stainless_csm.material_models.csm_bilinear import CSMBilinearModel
from stainless_csm.materials.material import Material
from stainless_csm.sections.properties import (
    CustomLink,
    CustomNode,
    WidthProfile,
    outline,
    principal_axes_of,
)
from stainless_csm.sections.templates import Angle, Fabrication, PlateRole, TSection

B19, B20 = BendingFormula.B19, BendingFormula.B20
MAJOR, MINOR = BendingAxis.MAJOR, BendingAxis.MINOR
I_SECTION, CHANNEL, T_SECTION = SectionType.I_SECTION, SectionType.CHANNEL, SectionType.T_SECTION
ANGLE, RHS, CHS = SectionType.ANGLE, SectionType.RHS, SectionType.CHS

# The worked example (plan.md 4f): austenitic, f_y = 230, f_u = 540, E = 200000 N/mm²,
# W_el = 194318 mm³, W_pl = 220640 mm³, γM0 = 1.1, α = 2.0 (I-section, major axis).
#   ε_y  = 230 / 200000                          = 0.00115
#   ε_u  = C3 (1 - f_y/f_u) = 1.00 (1 - 230/540) = 0.574074
#   E_sh = (540 - 230) / (C2 ε_u - ε_y)          = 310 / (0.16 × 0.574074 - 0.00115)
#        = 310 / 0.0907019                       = 3417.79 N/mm²
#   E_sh / E = 3417.79 / 200000                  = 0.01708896
#   W_el / W_pl = 194318 / 220640                = 0.88070160
#   W_el f_y / γM0 = 194318 × 230 / 1.1 = 44 693 140 / 1.1 = 40 630 127.3 N mm   (M_el)
#   W_pl f_y / γM0 = 220640 × 230 / 1.1 = 50 747 200 / 1.1 = 46 133 818.2 N mm   (M_pl)
FY, FU = 230.0, 540.0
W_EL, W_PL, GAMMA = 194_318.0, 220_640.0, 1.1
E_SH = 310.0 / (0.16 * (1 - 230.0 / 540.0) - 230.0 / 200000.0)
M_EL = 40_630_127.27
M_PL = 46_133_818.18


def worked_model() -> CSMBilinearModel:
    return CSMBilinearModel(Material(StainlessFamily.AUSTENITIC, FY, FU, E))


def deformation_at(ratio: float, model: CSMBilinearModel | None = None) -> DeformationResult:
    """A B.5.1 result with a chosen ε_csm/ε_y, so B.6.3.2 can be tested at exact ratios."""
    model = model or worked_model()
    return DeformationResult(
        SectionFamily.FLAT_PLATES,
        0.5,
        Zone.STOCKY,
        15.0,
        CapSource.OMEGA,
        ratio,
        False,
        ratio,
        ratio * model.yield_strain,
        None,
        CalcTrace(),
    )


def bend(
    ratio: float,
    section_type: SectionType = I_SECTION,
    axis: BendingAxis | None = MAJOR,
    w_el: float = W_EL,
    w_pl: float = W_PL,
    gamma_m0: float = GAMMA,
    lambda_lt: float = 0.15,
    h_over_b: float | None = None,
    legs_equal: bool | None = None,
    m_c_rd: float | None = None,
    neutral_axis: NeutralAxisInput | None = None,
    profile: WidthProfile | None = None,
) -> BendingResult:
    model = worked_model()
    data = BendingInput(
        model,
        deformation_at(ratio, model),
        section_type,
        axis,
        w_el,
        w_pl,
        gamma_m0,
        lambda_lt,
        h_over_b,
        legs_equal,
        profile=profile,
        m_c_rd=m_c_rd,
        neutral_axis=neutral_axis,
    )
    return CSMBending(data).calculate()


def test_m_el_and_m_pl_name_b19_b20_and_formula_8_8() -> None:
    """M_el = W_el f_y / γM0 is B.19 at ε_csm/ε_y = 1 and the 8.2.4(1) Formula (8.8) value for
    Class 3 (M_Rk = W_el f_y); M_pl = W_pl f_y / γM0 is the factor of B.20 and Formula (8.8) for
    Class 1 or 2 (M_Rk = W_pl f_y). Hand values are in the worked example above."""
    trace = bend(2.0).trace
    el, pl = trace.get("M_el"), trace.get("M_pl")
    assert el.value == pytest.approx(M_EL) and pl.value == pytest.approx(M_PL)
    assert "Formula (B.19)" in source_of(el).citation and "(8.8)" in source_of(el).citation
    assert "Class 3" in source_of(el).citation
    assert "Formula (B.20)" in source_of(pl).citation and "(8.8)" in source_of(pl).citation
    assert "Class 1 or 2" in source_of(pl).citation
    # B.19 at ε_csm/ε_y = 1 really is M_el (the first of the two readings), 8.8 Class 3 the second
    assert bend(1.0).resistance == pytest.approx(M_EL)


def test_worked_example_material_values() -> None:
    m = worked_model()
    assert m.yield_strain == pytest.approx(0.00115)
    assert m.strain_hardening_modulus == pytest.approx(3417.79, abs=0.01)
    assert m.strain_hardening_modulus == pytest.approx(E_SH)
    assert m.strain_hardening_modulus / E == pytest.approx(0.01708896, abs=1e-8)
    assert pytest.approx(0.8807016, abs=1e-7) == W_EL / W_PL


def test_reference_moments() -> None:
    r = bend(1.0)
    assert r.elastic_moment == pytest.approx(M_EL, abs=0.01)
    assert r.plastic_moment == pytest.approx(M_PL, abs=0.01)
    assert r.elastic_moment == pytest.approx(44_693_140 / 1.1)
    assert r.plastic_moment == pytest.approx(50_747_200 / 1.1)


def test_b19_below_one() -> None:
    # ε_csm/ε_y = 0.8: M = 0.8 × 194318 × 230 / 1.1 = 35 754 512 / 1.1 = 32 504 101.8 N mm
    r = bend(0.8)
    assert r.formula is B19
    assert r.resistance == pytest.approx(32_504_101.8, abs=0.1)
    assert r.resistance == pytest.approx(0.8 * M_EL, abs=0.1)


def test_b20_at_exactly_one_gives_w_el_fy_over_gamma() -> None:
    # ε_csm/ε_y = 1: bracket = 1 + 0 − (1 − 0.8807016)/1 = 0.8807016 = W_el/W_pl,
    # so M = (W_pl f_y / γM0) W_el / W_pl = W_el f_y / γM0 = 40 630 127.3 N mm
    r = bend(1.0)
    assert r.formula is B20
    assert r.resistance == pytest.approx(40_630_127.3, abs=0.1)
    assert r.resistance == pytest.approx(M_PL * (1 - (1 - W_EL / W_PL)), abs=0.1)


def test_b20_at_three() -> None:
    # bracket = 1 + 0.01708896 × 0.8807016 × (3 − 1) − (1 − 0.8807016) / 3²
    #         = 1 + 0.03010054 − 0.01325538 = 1.01684516
    # M = 46 133 818.2 × 1.01684516 = 46 910 950 N mm
    r = bend(3.0)
    assert r.formula is B20
    bracket = 1 + 0.01708896 * 0.8807016 * 2 - (1 - 0.8807016) / 9
    assert bracket == pytest.approx(1.01684516, abs=1e-7)
    assert r.resistance == pytest.approx(M_PL * bracket, rel=1e-7)
    assert r.resistance == pytest.approx(46_910_950, abs=10.0)


def test_b20_at_six() -> None:
    # bracket = 1 + 0.01708896 × 0.8807016 × 5 − (1 − 0.8807016) / 6² = 1 + 0.07525136 − 0.00331384
    #         = 1.07193752;  M = 46 133 818.2 × 1.07193752 = 49 452 570 N mm
    r = bend(6.0)
    bracket = 1 + 0.01708896 * 0.8807016 * 5 - (1 - 0.8807016) / 36
    assert bracket == pytest.approx(1.07193752, abs=1e-7)
    assert r.resistance == pytest.approx(M_PL * bracket, rel=1e-7)
    assert r.resistance == pytest.approx(49_452_570, abs=10.0)


def test_b20_with_another_alpha() -> None:
    # α = 1.2 at ε_csm/ε_y = 3: the last term is 0.1192984 / 3^1.2 = 0.1192984 / 3.737193
    #   = 0.0319219;  bracket = 1 + 0.03010054 − 0.0319219 = 0.99817864;  M = M_pl × bracket
    r = bend(3.0, I_SECTION, MINOR)
    assert r.alpha == 1.2
    last = (1 - W_EL / W_PL) / 3**1.2
    assert last == pytest.approx(0.0319219, abs=1e-7)
    assert r.resistance == pytest.approx(M_PL * (1 + 0.03010054 - last), rel=1e-7)


def test_b19_and_b20_meet_at_one() -> None:
    model = worked_model()
    at_one = moment_at(model, 1.0, W_EL, W_PL, 2.0, GAMMA)
    assert moment_b19(1.0, W_EL, FY, GAMMA) == pytest.approx(at_one, rel=1e-12)
    assert moment_b20(1.0, W_EL, W_PL, FY, E_SH / E, 2.0, GAMMA) == pytest.approx(at_one, rel=1e-12)
    assert at_one == pytest.approx(W_EL * FY / GAMMA)


def test_resistance_has_no_jump_across_one() -> None:
    below, at_one, above = bend(1 - 1e-9), bend(1.0), bend(1 + 1e-9)
    assert below.formula is B19
    assert at_one.formula is B20
    assert above.formula is B20
    assert below.resistance == pytest.approx(at_one.resistance, rel=1e-8)
    assert above.resistance == pytest.approx(at_one.resistance, rel=1e-8)


def test_formula_switches_at_one() -> None:
    assert formula_for(0.999999) is B19
    assert formula_for(1.0) is B20


def test_b20_tends_to_w_pl_fy_over_gamma_when_hardening_is_zero() -> None:
    """On the pure formula with E_sh = 0, the bracket tends to 1 as the strain ratio grows."""
    limit = W_PL * FY / GAMMA
    assert limit == pytest.approx(46_133_818.18, abs=0.01)
    values = [moment_b20(r, W_EL, W_PL, FY, 0.0, 2.0, GAMMA) for r in (2, 10, 100, 1e4, 1e8)]
    assert values == sorted(values)  # rises towards the limit
    assert all(v <= limit for v in values)  # float rounding reaches it at the end
    assert values[-1] == pytest.approx(limit, rel=1e-12)
    # at 10: bracket = 1 − 0.1192984 / 100 = 0.99880702, so M = 46 078 7xx
    assert values[1] == pytest.approx(limit * (1 - 0.1192984 / 100), rel=1e-7)


def test_b20_rises_with_the_strain_ratio_and_with_alpha() -> None:
    model = worked_model()
    curve = [moment_at(model, r, W_EL, W_PL, 2.0, GAMMA) for r in (0.2, 0.6, 1.0, 2.0, 5.0, 10.0)]
    assert curve == sorted(curve)
    steeper = moment_at(model, 3.0, W_EL, W_PL, 2.0, GAMMA)
    assert steeper > moment_at(model, 3.0, W_EL, W_PL, 1.0, GAMMA)


def test_when_w_pl_equals_w_el_b20_has_no_alpha_term() -> None:
    # W_el = W_pl: the last term (1 − W_el/W_pl)(...) vanishes, bracket = 1 + (E_sh/E)(ε/ε_y − 1)
    r = bend(4.0, w_el=200_000.0, w_pl=200_000.0)
    assert r.resistance == pytest.approx(200_000 * FY / GAMMA * (1 + E_SH / E * 3))


def test_gamma_and_moduli_are_applied() -> None:
    assert bend(3.0, gamma_m0=1.0).resistance == pytest.approx(bend(3.0).resistance * 1.1)
    assert bend(0.8, w_el=2 * W_EL, w_pl=2 * W_PL).resistance == pytest.approx(
        2 * bend(0.8).resistance
    )


# --- Table B.2 -------------------------------------------------------------------------------


def test_table_b2_is_the_whole_printed_table() -> None:
    rows = table_b2_rows()
    assert len(rows) == 13
    printed = [
        ("Rectangular hollow section", "any", "Any", 2.0),
        ("Circular hollow section", "any", "-", 2.0),
        ("I-section", "major", "Any", 2.0),
        ("I-section", "minor", "Any", 1.2),
        ("Channel section", "major", "Any", 2.0),
        ("Channel section", "minor", "h/b < 2", 1.5),
        ("Channel section", "minor", "h/b ≥ 2", 1.0),
        ("T-section", "major", "h/b < 1", 1.0),
        ("T-section", "major", "h/b ≥ 1", 1.5),
        ("T-section", "minor", "Any", 1.2),
        ("Equal angle", "any", "-", 1.0),
        ("Unequal angle", "major", "Any", 1.5),
        ("Unequal angle", "minor", "Any", 1.0),
    ]
    assert [(r.section, r.axis, r.aspect_ratio, r.alpha) for r in rows] == printed


@pytest.mark.parametrize(
    ("section_type", "axis", "h_over_b", "legs_equal", "alpha"),
    [
        (RHS, MAJOR, None, None, 2.0),
        (RHS, MINOR, None, None, 2.0),
        (RHS, None, None, None, 2.0),
        (CHS, None, None, None, 2.0),
        (CHS, MAJOR, None, None, 2.0),
        (I_SECTION, MAJOR, None, None, 2.0),
        (I_SECTION, MINOR, None, None, 1.2),
        (CHANNEL, MAJOR, None, None, 2.0),
        (CHANNEL, MAJOR, 3.0, None, 2.0),  # an h/b given where the table does not ask is ignored
        (CHANNEL, MINOR, 1.999, None, 1.5),
        (CHANNEL, MINOR, 2.0, None, 1.0),
        (CHANNEL, MINOR, 5.0, None, 1.0),
        (T_SECTION, MAJOR, 0.999, None, 1.0),
        (T_SECTION, MAJOR, 1.0, None, 1.5),
        (T_SECTION, MAJOR, 2.5, None, 1.5),
        (T_SECTION, MINOR, None, None, 1.2),
        (ANGLE, MAJOR, None, True, 1.0),
        (ANGLE, None, None, True, 1.0),
        (ANGLE, MAJOR, None, False, 1.5),
        (ANGLE, MINOR, None, False, 1.0),
    ],
)
def test_table_b2_lookup(
    section_type: SectionType,
    axis: BendingAxis | None,
    h_over_b: float | None,
    legs_equal: bool | None,
    alpha: float,
) -> None:
    if axis is None and section_type not in (CHS, ANGLE, RHS):
        pytest.skip("the axis is required for this shape")
    assert table_b2_row(section_type, axis, h_over_b, legs_equal).alpha == alpha


def test_table_b2_asks_for_what_it_needs() -> None:
    with pytest.raises(InvalidSectionError, match=r"h/b"):
        table_b2_row(CHANNEL, MINOR)
    with pytest.raises(InvalidSectionError, match=r"h/b"):
        table_b2_row(T_SECTION, MAJOR)
    with pytest.raises(InvalidSectionError, match="equal and unequal"):
        table_b2_row(ANGLE, MAJOR)
    with pytest.raises(InvalidSectionError, match="axis of bending"):
        table_b2_row(I_SECTION, None)


def test_every_section_type_and_axis_has_exactly_one_row() -> None:
    for section_type in SectionType:
        for axis in (MAJOR, MINOR):
            for h_over_b in (0.5, 1.0, 1.5, 2.0, 3.0):
                for legs_equal in (True, False):
                    row = table_b2_row(section_type, axis, h_over_b, legs_equal)
                    assert row.alpha in (1.0, 1.2, 1.5, 2.0)


def test_the_result_names_the_row_it_used() -> None:
    r = bend(3.0, I_SECTION, MINOR)
    assert (r.alpha_row.section, r.alpha_row.axis, r.alpha_row.alpha) == ("I-section", "minor", 1.2)
    alpha_step = r.trace.get("α")
    assert alpha_step.clause == "B.6.3.2"
    assert "Table B.2" in alpha_step.description
    assert "minor axis" in alpha_step.description
    assert alpha_step.value == 1.2


# --- the gate of B.6.3.1 and the scope of B.6.3.2 -------------------------------------------


@pytest.mark.parametrize(
    ("section_type", "axis", "inside"),
    [
        (I_SECTION, MAJOR, True),
        (I_SECTION, MINOR, True),
        (RHS, MAJOR, True),
        (RHS, MINOR, True),
        (CHS, None, True),
        (CHS, MAJOR, True),
        (CHANNEL, MAJOR, True),
        (CHANNEL, MINOR, False),
        (T_SECTION, MINOR, True),
        (T_SECTION, MAJOR, False),
        (ANGLE, MAJOR, False),
        (ANGLE, MINOR, False),
    ],
)
def test_which_axes_are_axes_of_symmetry(
    section_type: SectionType, axis: BendingAxis | None, inside: bool
) -> None:
    assert about_axis_of_symmetry(section_type, axis) is inside


@pytest.mark.parametrize(
    ("section_type", "axis"),
    [(CHANNEL, MINOR), (T_SECTION, MAJOR), (ANGLE, MAJOR), (ANGLE, MINOR)],
)
def test_b633_shapes_are_in_scope_and_need_the_neutral_axis_inputs(
    section_type: SectionType, axis: BendingAxis
) -> None:
    check_scope(section_type, axis, 0.15)  # no longer "arrives in phase 3"
    assert requires_max_strain(section_type, axis)
    for call in (
        lambda: require_neutral_axis(section_type, axis, None),
        lambda: bend(3.0, section_type, axis, h_over_b=1.5, legs_equal=False),
    ):
        with pytest.raises(InvalidSectionError, match=r"B\.6\.3\.3") as error:
            call()
        assert not isinstance(error.value, NotBuiltYetError)
        assert "elastic neutral axis" in str(error.value)


# B.18 with the worked example at ε_csm/ε_y = 3 (B.20) and M_c,Rd = 40 000 000 N mm (typed):
#   bracket = 1 + 0.0170889565 × 0.8807015954 × 2 − 0.1192984046 / 9 = 1.0168451642
#   M_csm,c,Rd = 46 133 818.18 × 1.0168451642 = 46 910 949.92 N mm   (> M_c,Rd, so B.18 applies)
#   M_csm,c,Rd − M_c,Rd = 6 910 949.92
#   λ_LT = 0.25: 40 000 000 + 6 910 949.92 × (0.4 − 0.25) / 0.2 = 40 000 000 + 5 183 212.44
#              = 45 183 212.44 N mm
#   λ_LT = 0.3:  40 000 000 + 6 910 949.92 × 0.5 = 43 455 474.96 N mm
#   λ_LT = 0.4:  40 000 000 + 6 910 949.92 × 0 = 40 000 000 N mm
M_C_RD = 40_000_000.0
M_CSM_C_RD = 46_910_949.92


def test_the_b18_range_is_in_scope_and_needs_m_c_rd() -> None:
    for lam in (0.2001, 0.3, 0.4):
        check_scope(I_SECTION, MAJOR, lam)  # no longer refused
        with pytest.raises(InvalidSectionError, match=r"M_c,Rd"):
            bend(3.0, lambda_lt=lam)


@pytest.mark.parametrize(
    ("lam", "expected"),
    [(0.25, 45_183_212.44), (0.3, 43_455_474.96), (0.4, 40_000_000.0)],
)
def test_b18_interpolates_between_m_csm_and_m_c_rd(lam: float, expected: float) -> None:
    r = bend(3.0, lambda_lt=lam, m_c_rd=M_C_RD)
    assert r.resistance == pytest.approx(M_CSM_C_RD, abs=0.01)  # B.20, unchanged
    assert r.formula is B20
    assert r.m_c_rd == M_C_RD
    assert r.interpolated_resistance == pytest.approx(expected, abs=0.01)
    assert r.design_resistance == r.interpolated_resistance
    assert any("Formula B.18" in note for note in r.notes)


def test_b18_is_continuous_at_0_2_and_0_4() -> None:
    r = bend(3.0, lambda_lt=0.2, m_c_rd=M_C_RD)  # still B.19/B.20, no interpolation
    assert r.interpolated_resistance is None and r.m_c_rd is None
    assert r.design_resistance == pytest.approx(M_CSM_C_RD, abs=0.01)
    just_above = bend(3.0, lambda_lt=0.2000001, m_c_rd=M_C_RD).design_resistance
    assert just_above == pytest.approx(M_CSM_C_RD, abs=10.0)
    assert bend(3.0, lambda_lt=0.4, m_c_rd=M_C_RD).design_resistance == pytest.approx(M_C_RD)


def test_b18_follows_b19_below_the_elastic_strain_ratio() -> None:
    r = bend(0.8, lambda_lt=0.3, m_c_rd=20_000_000.0)
    # B.19: M = 0.8 × 194318 × 230 / 1.1 = 32 504 101.8; B.18: 20e6 + 12 504 101.8 × 0.5
    assert r.formula is B19
    assert r.interpolated_resistance == pytest.approx(26_252_050.9, abs=0.1)


def test_m_c_rd_is_ignored_up_to_lambda_lt_0_2() -> None:
    for lam in (0.0, 0.15, 0.2):
        r = bend(3.0, lambda_lt=lam, m_c_rd=M_C_RD)
        assert r.interpolated_resistance is None and r.m_c_rd is None
        assert r.design_resistance == r.resistance
        assert "M_c,Rd" not in [s.symbol for s in r.trace]


def test_b18_gives_no_csm_resistance_when_m_c_rd_is_not_smaller() -> None:
    for m_c in (50_000_000.0, 46_910_949.93, 46_910_950.0):
        with pytest.raises(NotApplicableError, match=r"8\.2\.4") as error:
            bend(3.0, lambda_lt=0.3, m_c_rd=m_c)
        assert not isinstance(error.value, NotBuiltYetError)
        assert "M_csm,c,Rd" in str(error.value) and "M_c,Rd" in str(error.value)
        assert f"{m_c / 1e6:.4g}" in str(error.value)


@pytest.mark.parametrize("bad", [0.0, -1.0, math.nan, math.inf])
def test_m_c_rd_must_be_a_positive_number(bad: float) -> None:
    with pytest.raises(InvalidSectionError, match=r"M_c,Rd"):
        bend(3.0, lambda_lt=0.3, m_c_rd=bad)
    with pytest.raises(InvalidSectionError, match=r"M_c,Rd"):
        bend(3.0, lambda_lt=0.1, m_c_rd=bad)  # validated even where it is not used


def test_the_b18_working_names_its_sources() -> None:
    r = bend(3.0, lambda_lt=0.3, m_c_rd=M_C_RD)
    symbols = [s.symbol for s in r.trace]
    assert symbols.index("M_csm,c,Rd") < symbols.index("M_c,Rd") < symbols.index("M_csm,int,Rd")
    assert symbols[-1] == "M_csm,int,Rd"
    given = r.trace.get("M_c,Rd")
    assert given.clause == "B.6.3.1" and given.value == M_C_RD
    assert given.source is not None and given.source.kind.value == "input"
    compare = r.trace.get("M_csm,c,Rd vs M_c,Rd")
    assert compare.clause == "B.6.3.1" and "B.6.3.1(2)" in compare.source.citation
    final = r.trace.get("M_csm,int,Rd")
    assert final.clause == "B.6.3.1"
    assert "Formula (B.18)" in final.source.citation
    assert final.value == pytest.approx(43_455_474.96, abs=0.01)
    assert all(step.latex for step in r.trace)
    assert len({s.symbol for s in r.trace}) == len(symbols)


def test_lambda_lt_up_to_0_2_is_calculated() -> None:
    for lam in (0.0, 0.1, 0.2):
        check_scope(I_SECTION, MAJOR, lam)
        assert bend(3.0, lambda_lt=lam).formula is B20


def test_lambda_lt_above_0_4_is_refused() -> None:
    for lam in (0.4001, 0.5, 2.0):
        with pytest.raises(NotApplicableError, match=r"B\.6\.3\.1 does not apply; use 8\.2\.4"):
            check_scope(I_SECTION, MAJOR, lam)
        with pytest.raises(NotApplicableError, match=r"use 8\.2\.4"):
            bend(3.0, lambda_lt=lam)


def test_the_refusal_comes_before_the_not_built_yet_messages() -> None:
    with pytest.raises(NotApplicableError, match=r"use 8\.2\.4"):
        check_scope(ANGLE, MAJOR, 0.5)


@pytest.mark.parametrize("lam", [-0.1, float("nan"), float("inf")])
def test_lambda_lt_must_be_a_number_of_zero_or_more(lam: float) -> None:
    with pytest.raises(InvalidSectionError, match="λ_LT"):
        check_scope(I_SECTION, MAJOR, lam)


def test_the_axis_is_needed_except_for_a_tube() -> None:
    with pytest.raises(InvalidSectionError, match="axis of bending"):
        check_scope(I_SECTION, None, 0.1)
    with pytest.raises(InvalidSectionError, match="axis of bending"):
        check_scope(RHS, None, 0.1)
    check_scope(CHS, None, 0.1)


# --- inputs ----------------------------------------------------------------------------------


@pytest.mark.parametrize("w_el", [0.0, -5.0, float("nan"), float("inf")])
def test_bad_w_el_rejected(w_el: float) -> None:
    with pytest.raises(InvalidMaterialError, match="W_el"):
        bend(1.0, w_el=w_el)


@pytest.mark.parametrize("w_pl", [0.0, -5.0, float("nan"), float("inf")])
def test_bad_w_pl_rejected(w_pl: float) -> None:
    with pytest.raises(InvalidMaterialError, match="W_pl"):
        bend(1.0, w_pl=w_pl)


@pytest.mark.parametrize("gamma_m0", [0.0, -1.1, float("nan"), float("inf")])
def test_bad_gamma_rejected(gamma_m0: float) -> None:
    with pytest.raises(InvalidMaterialError, match="γM0"):
        bend(1.0, gamma_m0=gamma_m0)


def test_w_pl_below_w_el_is_rejected_with_a_hint_that_they_may_be_swapped() -> None:
    with pytest.raises(InvalidSectionError, match=r"W_pl .* less than W_el"):
        bend(1.0, w_el=W_PL, w_pl=W_EL)


def test_w_pl_equal_to_w_el_is_allowed() -> None:
    assert bend(1.0, w_el=1000.0, w_pl=1000.0).resistance == pytest.approx(1000 * FY / GAMMA)


def test_refuses_beyond_the_slenderness_limit_with_the_b5_message() -> None:
    model = worked_model()
    beyond = CSMDeformationCapacity(model, SectionFamily.FLAT_PLATES, 1.7, OMEGA).calculate()
    assert not beyond.allowed
    data = BendingInput(model, beyond, I_SECTION, MAJOR, W_EL, W_PL, GAMMA, 0.1)
    with pytest.raises(NotApplicableError) as error:
        CSMBending(data).calculate()
    assert str(error.value) == beyond.message
    assert "1.7" in str(error.value) and "1.6" in str(error.value)


def test_there_is_no_pass_fail_verdict_or_classic_comparison() -> None:
    result = bend(3.0)
    for name in ("utilisation", "passes", "classic_resistance", "gain", "design_moment"):
        assert not hasattr(result, name)
    assert not hasattr(BendingInput, "design_moment")


def test_nothing_outside_annex_b_has_a_default() -> None:
    fields = {f.name: f for f in dataclasses.fields(BendingInput)}
    for name in ("w_el", "w_pl", "gamma_m0", "lambda_lt", "axis", "section_type"):
        assert fields[name].default is dataclasses.MISSING, name
        assert fields[name].default_factory is dataclasses.MISSING, name


# --- the working -----------------------------------------------------------------------------


def test_trace_has_the_b5_steps_then_the_bending_steps() -> None:
    model = worked_model()
    family = SectionFamily.CIRCULAR_HOLLOW
    deformation = CSMDeformationCapacity(model, family, 0.2, OMEGA).calculate()
    data = BendingInput(model, deformation, CHS, None, W_EL, W_PL, GAMMA, 0.1)
    r = CSMBending(data).calculate()
    symbols = [s.symbol for s in r.trace]
    assert symbols[:3] == ["E", "C₁", "C₂"]
    assert symbols.index("ε_csm") < symbols.index("λ_LT") < symbols.index("α")
    assert symbols[-4:] == ["M_el", "M_pl", "ε_csm/ε_y vs 1", "M_csm,c,Rd"][-4:]
    assert [s.clause for s in r.trace if s.symbol == "λ_LT"] == ["B.6.3.1"]
    assert [s.clause for s in r.trace if s.symbol in ("α", "M_csm,c,Rd")] == ["B.6.3.2"] * 2
    assert r.trace.get("M_csm,c,Rd").value == r.resistance
    assert all(step.latex for step in r.trace)
    assert len({s.symbol for s in r.trace}) == len(symbols)


def test_the_working_of_b19_and_b20_names_the_formula_and_the_numbers() -> None:
    low, high = bend(0.8), bend(3.0)
    assert "B.19" in low.trace.get("M_csm,c,Rd").description
    assert "B.20" in high.trace.get("M_csm,c,Rd").description
    assert "used by Formula B.20 only" in low.trace.get("α").description
    assert "used by Formula B.20 only" not in high.trace.get("α").description
    latex = high.trace.get("M_csm,c,Rd").latex
    assert r"\alpha" in latex and "194318" not in latex  # the bracket uses W_el/W_pl, not W_el
    assert "0.880702" in latex
    assert any("B.19 applies" in note for note in low.notes)
    assert not any("B.19 applies" in note for note in high.notes)
    assert any("Lateral-torsional buckling" in note for note in high.notes)


# --- a full run through the service, with a real B.5 geometry --------------------------------

K_BENDING_PLATE = 8.0


def service_form(
    geometry: services.GeometryForm,
    section_type: SectionType = I_SECTION,
    axis: BendingAxis | None = MAJOR,
    lambda_lt: float = 0.15,
    w_el: float = W_EL,
    w_pl: float = W_PL,
    neutral_axis: NeutralAxisInput | None = None,
    m_c_rd: float | None = None,
) -> services.BendingForm:
    return services.BendingForm(
        services.DeformationForm(geometry, OMEGA, NU),
        section_type,
        axis,
        w_el,
        w_pl,
        GAMMA_M0,
        lambda_lt,
        m_c_rd=m_c_rd,
        neutral_axis=neutral_axis,
    )


def service_run(
    geometry: services.GeometryForm,
    designation: str = "1.4307",
    **changes: Any,
) -> services.BendingOutcome:
    model = CSMBilinearModel(grade_material(designation))
    return services.run_bending(model, service_form(geometry, **changes))


def plate(width: float, thickness: float, k: float) -> services.GeometryForm:
    return services.GeometryForm(
        services.GeometryKind.PLATES, plates=(services.PlateForm("web", width, thickness, k),)
    )


def test_service_slender_plate_uses_b19_with_the_bending_k_sigma() -> None:
    # One plate b = 250, t = 3, grade 1.4307 (f_y 210, f_u 500), k_σ of the bending case = 8.
    #   σ_cr = 8 π² 200000 3² / (12 (1 − 0.3²) 250²) = 208.2 N/mm²; λ = sqrt(210 / 208.2) = 1.0043
    #   ε_csm/ε_y = (1 − 0.222 / λ^1.05) / λ^1.05 = 0.77..., below 1: Formula B.19
    #   M = ratio × W_el × 210 / 1.1
    sigma_cr = K_BENDING_PLATE * math.pi**2 * E * 3**2 / (12 * (1 - NU**2) * 250**2)
    lam = math.sqrt(210 / sigma_cr)
    power = lam**1.05
    ratio = (1 - 0.222 / power) / power
    out = service_run(plate(250, 3, K_BENDING_PLATE))
    assert out.deformation.slenderness.slenderness == pytest.approx(lam)
    assert 0.68 < lam <= 1.6
    assert ratio < 1
    assert out.result.formula is B19
    assert out.result.strain_ratio == pytest.approx(ratio)
    assert out.result.resistance == pytest.approx(ratio * W_EL * 210 / GAMMA_M0)


def test_service_stocky_plate_uses_b20() -> None:
    # One plate b = 100, t = 5, grade 1.4307, k_σ = 4: σ_cr = 1807.6, λ = 0.34083, ratio 12.04.
    #   E_sh = (500 − 210) / (0.16 × 0.58 − 0.00105) = 3160.8; E_sh/E = 0.015804
    #   M = (W_pl 210 / 1.1)[1 + 0.015804 (W_el/W_pl)(12.04 − 1) − (1 − W_el/W_pl) / 12.04²]
    sigma_cr = 4 * math.pi**2 * E * 5**2 / (12 * (1 - NU**2) * 100**2)
    lam = math.sqrt(210 / sigma_cr)
    ratio = 0.25 / lam**3.6
    e_sh = (500 - 210) / (0.16 * 0.58 - 210 / E)
    shape = W_EL / W_PL
    bracket = 1 + e_sh / E * shape * (ratio - 1) - (1 - shape) / ratio**2
    out = service_run(plate(100, 5, 4.0))
    assert out.result.formula is B20
    assert out.result.strain_ratio == pytest.approx(ratio)
    assert out.result.resistance == pytest.approx(W_PL * 210 / GAMMA_M0 * bracket)


def test_the_bending_k_sigma_changes_the_strain_limit() -> None:
    """Same plate, two stress patterns: the k_σ of bending, not of compression, is what is used."""
    compression_like = service_run(plate(250, 3, 4.0))
    bending_like = service_run(plate(250, 3, K_BENDING_PLATE))
    assert bending_like.result.strain_ratio > compression_like.result.strain_ratio
    assert bending_like.deformation.slenderness.slenderness < (
        compression_like.deformation.slenderness.slenderness
    )


def test_service_i_section_template_major_axis() -> None:
    # Rolled I 200 x 100 x 5.6 x 8.5, r 12: c_w = 159.0, c_f = 35.2; the web k_σ of bending is 23.9
    # and the flange outstand 0.43. The flange governs (λ = 0.2153 on the B.6 stocky branch):
    #   ε_csm/ε_y = 0.25 / λ^3.6, held to the cap Ω = 15.
    k = {PlateRole.WEB: 23.9, PlateRole.FLANGE: 0.43}
    geometry = services.GeometryForm(
        services.GeometryKind.TEMPLATE,
        shape=I_SECTION,
        fabrication=Fabrication.ROLLED,
        h=200,
        b=100,
        tw=5.6,
        tf=8.5,
        r=12,
        k_sigma=k,
    )
    out = service_run(geometry, "1.4301", w_el=194_300.0, w_pl=220_600.0)
    assert out.deformation.slenderness.governing_label == "flange"
    assert out.result.formula is B20
    assert out.result.alpha == 2.0
    assert out.result.strain_ratio == pytest.approx(15.0)  # held to Ω
    assert out.deformation.capacity.capped
    # f_y and f_u of 1.4301 from Table 5.1 (grades.json), E_sh from B.4, ε_csm/ε_y held to Ω = 15:
    #   M = (W_pl f_y / γM0)[1 + (E_sh/E)(W_el/W_pl)(15 − 1) − (1 − W_el/W_pl) / 15²]
    fy, fu = grade_material("1.4301").fy, grade_material("1.4301").fu
    e_sh = (fu - fy) / (0.16 * (1 - fy / fu) - fy / E)
    shape = 194_300.0 / 220_600.0
    expected = 220_600.0 * fy / GAMMA_M0 * (1 + e_sh / E * shape * 14 - (1 - shape) / 15**2)
    assert out.result.resistance == pytest.approx(expected)


def test_service_i_section_minor_axis_uses_alpha_1_2() -> None:
    out = service_run(plate(100, 5, 4.0), axis=MINOR)
    assert out.result.alpha == 1.2


def test_service_circular_hollow_section() -> None:
    # d = 100, t = 3, grade 1.4307: B.11 is valid for compression and bending, no k_σ is needed.
    #   σ_cr,c = E / sqrt(3 (1 − ν²)) × 2t/d = 7262.8; λ = 0.17; ratio = 4.44e-3 / λ^4.5 (cap 15)
    sigma_cr = E / math.sqrt(3 * (1 - NU**2)) * 2 * 3 / 100
    lam = math.sqrt(210 / sigma_cr)
    ratio = min(4.44e-3 / lam**4.5, OMEGA)
    geometry = services.GeometryForm(services.GeometryKind.CHS, d=100, t=3)
    out = service_run(geometry, section_type=CHS, axis=None)
    assert out.deformation.family is SectionFamily.CIRCULAR_HOLLOW
    assert out.result.strain_ratio == pytest.approx(ratio)
    assert out.result.alpha == 2.0
    e_sh = (500 - 210) / (0.16 * 0.58 - 210 / E)
    shape = W_EL / W_PL
    expected = W_PL * 210 / GAMMA_M0 * (1 + e_sh / E * shape * (ratio - 1) - (1 - shape) / ratio**2)
    assert out.result.resistance == pytest.approx(expected)


def test_service_gate_runs_before_anything_else() -> None:
    # no k_σ, no ν needed: the gate answers first
    geometry = services.GeometryForm(services.GeometryKind.PLATES, plates=())
    with pytest.raises(NotApplicableError, match=r"use 8\.2\.4"):
        service_run(geometry, lambda_lt=0.5)
    with pytest.raises(InvalidSectionError, match=r"B\.6\.3\.3"):  # the typed axes come next
        service_run(geometry, section_type=ANGLE)


def test_service_refuses_a_plate_beyond_the_limit() -> None:
    with pytest.raises(NotApplicableError, match="too slender"):
        service_run(plate(400, 2, 4.0))


def test_service_rejects_a_mismatch_of_section_type_and_route() -> None:
    with pytest.raises(InvalidSectionError, match="do not match"):
        service_run(services.GeometryForm(services.GeometryKind.CHS, d=100, t=3))  # I-section
    with pytest.raises(InvalidSectionError, match="do not match"):
        service_run(plate(100, 5, 4.0), section_type=CHS, axis=None)


def test_service_rejects_a_template_of_another_shape() -> None:
    geometry = services.GeometryForm(
        services.GeometryKind.TEMPLATE, shape=RHS, h=100, b=50, t=4, k_sigma={}
    )
    with pytest.raises(InvalidSectionError, match="different shapes"):
        service_run(geometry)


def test_service_trace_runs_b4_then_b5_then_b63() -> None:
    out = service_run(plate(100, 5, 4.0))
    clauses = [s.clause for s in out.trace]
    assert clauses[0] == "input"
    assert clauses.index("B.4") < clauses.index("B.5.2") < clauses.index("B.5.1")
    assert clauses.index("B.5.1") < clauses.index("B.6.3.1") < clauses.index("B.6.3.2")
    assert clauses[-1] == "B.6.3.2"
    assert len({s.symbol for s in out.trace}) == len(out.trace)


# --- the charts ------------------------------------------------------------------------------


def figures(
    geometry: services.GeometryForm, **changes: Any
) -> tuple[dict[str, Any], dict[str, Any], services.BendingOutcome]:
    from stainless_csm.viz import plotly_figures

    model = CSMBilinearModel(grade_material())
    form = service_form(geometry, **changes)
    out = services.run_bending(model, form)
    moment = plotly_figures.bending_moment_figure(
        model, out.deformation.capacity, out.result, form.w_el, form.w_pl, form.gamma_m0
    )
    blocks = plotly_figures.bending_blocks_figure(model, out.result)
    return moment, blocks, out


def trace_named(figure: dict[str, Any], fragment: str) -> dict[str, Any]:
    return next(t for t in figure["data"] if fragment in str(t.get("name")))


def test_moment_chart_branches_meet_at_one_and_follow_the_engine() -> None:
    moment, _, out = figures(plate(100, 5, 4.0))
    b19 = trace_named(moment, "B.19")
    b20 = trace_named(moment, "B.20")
    assert b19["x"][-1] == b20["x"][0] == 1.0
    assert b19["y"][-1] == pytest.approx(b20["y"][0])
    assert b20["y"][0] == pytest.approx(out.result.elastic_moment / 1e6)  # W_el f_y / γM0
    model = CSMBilinearModel(grade_material())
    for x, y in zip(b20["x"], b20["y"], strict=True):
        assert y == pytest.approx(moment_at(model, x, W_EL, W_PL, 2.0, GAMMA_M0) / 1e6)
    assert b19["y"] == sorted(b19["y"])  # rises with the ratio
    assert b20["y"] == sorted(b20["y"])
    assert max(b20["x"]) == pytest.approx(out.deformation.capacity.cap)


def test_moment_chart_has_reference_lines_the_cap_and_the_user_dot_in_kn_m() -> None:
    moment, _, out = figures(plate(100, 5, 4.0))
    levels = sorted(
        s["y0"] for s in moment["layout"]["shapes"] if s["x0"] == 0 and s["y0"] == s["y1"]
    )
    assert levels[-2] == pytest.approx(out.result.elastic_moment / 1e6)
    assert levels[-1] == pytest.approx(out.result.plastic_moment / 1e6)
    yours = trace_named(moment, "Your section")
    assert yours["x"] == [pytest.approx(out.result.strain_ratio)]
    assert yours["y"] == [pytest.approx(out.result.resistance / 1e6)]
    assert "kN m" in moment["layout"]["yaxis"]["title"]["text"]
    assert "kN m" in yours["text"][0]
    assert any("cap" in a["text"] for a in moment["layout"]["annotations"])


def test_moment_chart_below_one_has_only_the_b19_branch_in_use() -> None:
    moment, _, out = figures(plate(250, 3, K_BENDING_PLATE))
    assert out.result.formula is B19
    yours = trace_named(moment, "Your section")
    assert yours["x"][0] < 1
    assert yours["y"] == [pytest.approx(out.result.resistance / 1e6)]


def test_blocks_chart_strain_is_straight_and_stress_is_read_from_the_curve() -> None:
    _, blocks, out = figures(plate(100, 5, 4.0))
    model = CSMBilinearModel(grade_material())
    ratio = out.result.strain_ratio
    strain = next(t for t in blocks["data"] if t["name"] == "Strain")
    stress = next(t for t in blocks["data"] if t["name"] == "Stress")
    # the polygon: (0, -1), the points down the depth, (0, 1); the compression edge is at ε_csm
    assert strain["y"][1:-1] == [-1.0, pytest.approx(-1 / ratio), pytest.approx(1 / ratio), 1.0]
    assert strain["x"][-2] == pytest.approx(ratio)
    assert strain["x"][1] == pytest.approx(-ratio)
    assert stress["x"][-2] == pytest.approx(model.stress_at(ratio * model.yield_strain))
    assert stress["x"][-2] > model.material.fy  # past yield, on the hardening line
    assert stress["x"][2] == pytest.approx(-model.material.fy)  # the elastic part ends at f_y


def test_blocks_chart_below_yield_stays_elastic() -> None:
    _, blocks, out = figures(plate(250, 3, K_BENDING_PLATE))
    stress = next(t for t in blocks["data"] if t["name"] == "Stress")
    assert out.result.strain_ratio < 1
    assert max(abs(x) for x in stress["x"]) < 210  # f_y of 1.4307
    assert len(stress["y"]) == 4  # (0, -1), the two edges, (0, 1)


# --- B.6.3.3: bending about an axis that is not one of symmetry -------------------------------
#
# The worked material of the top of the file (ε_y = 0.00115, E_sh/E = 0.01708896, W_el/W_pl =
# 0.8807016, M_el = 40 630 127.27 N mm). Positions z are from the extreme tension fibre, the
# section depth h_b = 100 mm, so d_t = z and d_c = 100 − z. ε_csm/ε_y is set exactly (B.5.1 is
# tested elsewhere); ε_csm,t/ε_y = (ε_csm/ε_y) d_t / d_c (the linear strain distribution).

MIDWAY, EQUILIBRIUM = DesignAxisMethod.MIDWAY, DesignAxisMethod.EQUILIBRIUM


def axes(
    elastic: float,
    plastic: float | None = None,
    method: DesignAxisMethod = MIDWAY,
    depth: float = 100.0,
) -> NeutralAxisInput:
    return NeutralAxisInput(depth, elastic, method, plastic)


def test_b633_no_recalculation_when_epsilon_csm_max_is_not_above_yield() -> None:
    # Channel, minor axis (Table B.2 row for h/b = 1.5). ε_csm/ε_y = 0.6, elastic axis z = 40:
    #   d_t = 40, d_c = 60, ε_csm,t/ε_y = 0.6 × 40 / 60 = 0.4 < 0.6, so ε_csm,max/ε_y = 0.6 ≤ 1
    #   (B.6.3.3(3): ε_csm,t is not recalculated). B.19: M = 0.6 × 194318 × 230 / 1.1
    #   = 24 378 076.36 N mm. The plastic axis (55) is typed but not used.
    r = bend(0.6, CHANNEL, MINOR, h_over_b=1.5, neutral_axis=axes(40, 55))
    m = r.max_strain
    assert m is not None
    assert m.elastic_tension_ratio == pytest.approx(0.4)
    assert m.max_ratio == pytest.approx(0.6)
    assert not m.recalculated and m.design_axis == 40
    assert r.formula is B19
    assert r.resistance == pytest.approx(24_378_076.36, abs=0.01)
    assert r.design_strain_ratio == 0.6 and r.strain_ratio == 0.6
    symbols = [s.symbol for s in r.trace]
    assert "z_pl" not in symbols and "z_d" not in symbols  # no recalculation in the working
    assert symbols.index("ε_csm,max vs ε_y") < symbols.index("M_csm,c,Rd")


def test_b633_midway_axis_recalculation_then_b20() -> None:
    # T-section, major axis (α = 1.5 for h/b >= 1). ε_csm/ε_y = 1.5, elastic axis z_el = 60:
    #   d_t = 60, d_c = 40, ε_csm,t/ε_y = 1.5 × 60 / 40 = 2.25 > 1.5, so ε_csm,max/ε_y = 2.25 > 1
    #   Recalculate: z_pl = 50, midway z_d = (60 + 50) / 2 = 55, d_t = 55, d_c = 45
    #   ε_csm,t/ε_y = 1.5 × 55 / 45 = 1.833333 > 1.5, so ε_csm,max/ε_y = 1.833333 (B.20)
    #   r^1.5 = 1.833333 × sqrt(1.833333) = 1.833333 × 1.354006 = 2.482344
    #   bracket = 1 + 0.01708896 × 0.8807016 × 0.833333 − 0.1192984 / 2.482344
    #           = 1 + 0.0125419 − 0.0480584 = 0.9644835
    #   M = 46 133 818.18 × 0.9644835 = 44 495 290 N mm
    r = bend(1.5, T_SECTION, MAJOR, h_over_b=1.0, neutral_axis=axes(60, 50))
    m = r.max_strain
    assert m is not None
    assert m.elastic_tension_ratio == pytest.approx(2.25)
    assert m.recalculated and m.design_axis == pytest.approx(55.0)
    assert m.tension_ratio == pytest.approx(1.5 * 55 / 45)
    assert m.max_ratio == pytest.approx(1.833333, abs=1e-6)
    assert r.formula is B20 and r.alpha == 1.5
    bracket = 1 + 0.01708896 * 0.8807016 * (11 / 6 - 1) - 0.1192984 / (11 / 6) ** 1.5
    assert bracket == pytest.approx(0.9644835, abs=1e-6)
    assert r.resistance == pytest.approx(M_PL * bracket, rel=1e-6)
    assert r.resistance == pytest.approx(44_495_290, abs=10.0)
    assert r.strain_ratio == 1.5  # the B.5.1 value is kept; B.20 used ε_csm,max
    assert r.design_strain_ratio == pytest.approx(11 / 6)
    assert r.max_strain.method is MIDWAY


def test_b633_recalculation_can_bring_epsilon_csm_max_below_yield() -> None:
    # ε_csm/ε_y = 0.6, z_el = 70: d_t = 70, d_c = 30, ε_csm,t/ε_y = 0.6 × 70 / 30 = 1.4 > 1
    #   Recalculate with z_pl = 50: z_d = 60, d_t = 60, d_c = 40, ε_csm,t/ε_y = 0.6 × 60/40 = 0.9
    #   ε_csm,max/ε_y = 0.9 < 1: B.19 with 0.9: M = 0.9 × 40 630 127.27 = 36 567 114.5 N mm
    r = bend(0.6, T_SECTION, MAJOR, h_over_b=1.0, neutral_axis=axes(70, 50))
    m = r.max_strain
    assert m is not None
    assert m.elastic_tension_ratio == pytest.approx(1.4)
    assert m.recalculated and m.tension_ratio == pytest.approx(0.9)
    assert r.formula is B19
    assert r.resistance == pytest.approx(36_567_114.5, abs=0.1)


def test_b633_keeps_epsilon_csm_when_the_tension_fibre_has_less_strain() -> None:
    # ε_csm/ε_y = 3, z_el = 30: ε_csm,t/ε_y = 3 × 30 / 70 = 1.2857 < 3, so ε_csm,max = ε_csm = 3 > 1
    #   Recalculate: z_pl = 40, z_d = 35, ε_csm,t/ε_y = 3 × 35 / 65 = 1.6154 < 3: ε_csm,max/ε_y = 3
    #   The resistance is that of the symmetric formula at 3: B.20, α = 1.5 (T-section major)
    r = bend(3.0, T_SECTION, MAJOR, h_over_b=1.0, neutral_axis=axes(30, 40))
    assert r.max_strain is not None and r.max_strain.recalculated
    assert r.max_strain.tension_ratio == pytest.approx(3 * 35 / 65)
    assert r.max_strain.max_ratio == 3.0
    bracket = 1 + 0.01708896 * 0.8807016 * 2 - 0.1192984 / 3**1.5
    assert r.resistance == pytest.approx(M_PL * bracket, rel=1e-7)


def test_b633_angle_uses_the_table_b2_angle_rows_with_typed_axes() -> None:
    # unequal angle, major axis, 1.5 × the elastic axis: only α changes the B.20 value
    r = bend(1.5, ANGLE, MAJOR, h_over_b=1.5, legs_equal=False, neutral_axis=axes(60, 50))
    row = table_b2_row(ANGLE, MAJOR, 1.5, False)
    assert r.alpha == row.alpha and r.formula is B20
    assert r.max_strain is not None and r.max_strain.max_ratio == pytest.approx(11 / 6)
    equal = bend(1.5, ANGLE, MAJOR, h_over_b=1.0, legs_equal=True, neutral_axis=axes(60, 50))
    assert equal.alpha == table_b2_row(ANGLE, MAJOR, 1.0, True).alpha


def test_b633_trace_names_the_source_of_every_step() -> None:
    r = bend(1.5, T_SECTION, MAJOR, h_over_b=1.0, neutral_axis=axes(60, 50))
    steps = {s.symbol: s for s in r.trace if s.clause == "B.6.3.3"}
    for symbol in ("W_el", "h_b", "z_el", "z_pl"):  # typed
        assert source_of(steps[symbol]).kind is SourceKind.INPUT, symbol
    for symbol in (
        "d_c (outer fibre) [elastic]",
        "d_t (outer fibre) [design]",
        "ε_csm,t (outer fibre) [elastic]",
        "ε_csm,t (outer fibre) [design]",
    ):  # derived: the linear strain assumption of B.6.3.3(3)
        source = source_of(steps[symbol])
        assert source.kind is SourceKind.DERIVED and "B.6.3.3(3)" in source.citation, symbol
    assert source_of(steps["ε_csm,max [elastic]"]).citation.endswith("B.6.3.3(2)")
    assert source_of(steps["ε_csm,max vs ε_y"]).citation.endswith("B.6.3.3(3)")
    assert source_of(steps["z_d"]).citation.endswith("B.6.3.3(3)")  # midway: the printed rule
    assert "B.6.3.3(1)" in source_of(r.trace.get("M_csm,c,Rd")).citation
    assert "ε_csm,max" in r.trace.get("M_csm,c,Rd").formula
    assert "ε_csm,max" in r.trace.get("ε_csm/ε_y vs 1").formula
    assert all(step.latex for step in r.trace)
    assert len({s.symbol for s in r.trace}) == len(r.trace)


def test_b633_symmetric_bending_ignores_the_neutral_axis_and_is_unchanged() -> None:
    plain = bend(3.0)
    typed = bend(3.0, neutral_axis=axes(30, 40))
    assert typed.max_strain is None and typed.resistance == plain.resistance
    assert typed.design_strain_ratio == 3.0
    assert "z_el" not in [s.symbol for s in typed.trace]


def test_b633_with_lambda_lt_0_3_goes_through_b18() -> None:
    # the T-section major axis of the recalculation test above: M_csm,c,Rd = 44 495 290 N mm
    # M_c,Rd = 40 000 000: M_csm,int,Rd = 40e6 + (44 495 290 − 40e6) × (0.4 − 0.3) / 0.2
    #                                   = 40e6 + 2 247 645 = 42 247 645 N mm
    r = bend(
        1.5,
        T_SECTION,
        MAJOR,
        lambda_lt=0.3,
        h_over_b=1.0,
        neutral_axis=axes(60, 50),
        m_c_rd=40_000_000.0,
    )
    assert r.resistance == pytest.approx(44_495_290, abs=10.0)
    assert r.interpolated_resistance == pytest.approx(42_247_645, abs=10.0)
    assert r.design_resistance == r.interpolated_resistance
    symbols = [s.symbol for s in r.trace]
    assert symbols.index("M_csm,c,Rd") < symbols.index("M_csm,int,Rd")
    assert "B.6.3.3" in {s.clause for s in r.trace}
    with pytest.raises(InvalidSectionError, match=r"M_c,Rd"):  # B.18 still needs M_c,Rd
        bend(1.5, T_SECTION, MAJOR, lambda_lt=0.3, h_over_b=1.0, neutral_axis=axes(60, 50))
    with pytest.raises(NotApplicableError, match=r"use 8\.2\.4"):
        bend(1.5, T_SECTION, MAJOR, lambda_lt=0.5, h_over_b=1.0, neutral_axis=axes(60, 50))


@pytest.mark.parametrize(
    ("depth", "elastic", "plastic", "method", "fragment"),
    [
        (0.0, 40.0, 50.0, MIDWAY, "depth of the section"),
        (-5.0, 40.0, 50.0, MIDWAY, "depth of the section"),
        (100.0, 100.0, 50.0, MIDWAY, "elastic neutral axis must lie inside"),  # d_c = 0
        (100.0, 120.0, 50.0, MIDWAY, "elastic neutral axis must lie inside"),  # d_c < 0
        (100.0, 0.0, 50.0, MIDWAY, "elastic neutral axis must lie inside"),  # d_t = 0
        (100.0, 40.0, 100.0, MIDWAY, "plastic neutral axis must lie inside"),
        (100.0, math.nan, 50.0, MIDWAY, "elastic neutral axis"),
        (100.0, 40.0, None, MIDWAY, "needs the position of the plastic neutral axis"),
    ],
)
def test_b633_refuses_invalid_axis_positions(
    depth: float, elastic: float, plastic: float | None, method: DesignAxisMethod, fragment: str
) -> None:
    with pytest.raises(InvalidSectionError, match=fragment):
        NeutralAxisInput(depth, elastic, method, plastic)


def test_b633_the_equilibrium_method_needs_no_plastic_axis_but_needs_an_outline() -> None:
    na = axes(40, None, EQUILIBRIUM)  # constructs: the plastic axis is not used
    assert na.plastic_axis is None
    # high strain so that ε_csm,max > ε_y and the design axis is looked for
    with pytest.raises(InvalidSectionError, match=r"needs the outline.*midway"):
        bend(3.0, T_SECTION, MAJOR, h_over_b=1.0, neutral_axis=na)
    # below yield nothing is recalculated, so no outline is needed
    assert bend(0.5, T_SECTION, MAJOR, h_over_b=1.0, neutral_axis=axes(40, None, EQUILIBRIUM))


def grid_axis(
    model: CSMBilinearModel, normal: tuple[float, float], ratio: float, cell: float = 0.25
) -> tuple[float, float]:
    """(depth, axis) across `normal` for the sharp 100 x 75 x 8 angle, without WidthProfile.

    The angle is two rectangles, the leg along y (0 to 75, 0 to 8) and the leg along z (0 to 8,
    8 to 100), cut into square cells; each cell carries σ at its centre over its area. The axis is
    measured from the low edge along `normal`, the compression fibre at ε/ε_y = `ratio`.
    """
    ny, nz = normal
    centres: list[float] = []
    for y0, y1, z0, z1 in ((0.0, 75.0, 0.0, 8.0), (0.0, 8.0, 8.0, 100.0)):
        for i in range(round((y1 - y0) / cell)):
            for j in range(round((z1 - z0) / cell)):
                y, z = y0 + (i + 0.5) * cell, z0 + (j + 0.5) * cell
                centres.append(ny * y + nz * z)
    corners = [(0, 0), (75, 0), (75, 8), (8, 8), (8, 100), (0, 100)]
    along = [ny * y + nz * z for y, z in corners]
    low, high = min(along), max(along)

    def force(z_na: float) -> float:
        return sum(stress_of(model, ratio * (c - z_na) / (high - z_na)) for c in centres)

    a, b = low + 0.5, high - 0.5
    for _ in range(40):
        m = (a + b) / 2
        if force(m) > 0:
            a = m
        else:
            b = m
    return high - low, (a + b) / 2 - low


@pytest.mark.parametrize("about", ["u", "v"])
def test_b633_equilibrium_for_an_angle_works_across_its_principal_axis(about: str) -> None:
    # G2: an angle bends about its principal axes, tilted to the legs; the outline is taken
    # across the axis (v for bending about u, −u for bending about v) and the same ∫σ dA = 0 search
    # gives the axis. Checked against a cell-by-cell integration of the two rectangles.
    model = worked_model()
    loops = outline(Angle(100, 75, 8, 0))
    principal = principal_axes_of(loops)
    pb = principal.about_u if about == "u" else principal.about_v
    profile = WidthProfile(loops, pb.normal)
    depth, expected = grid_axis(model, pb.normal, 4.0)
    assert pb.depth == pytest.approx(depth, abs=1e-6)
    z = equilibrium_axis(model, profile, 4.0) - profile.low
    assert z == pytest.approx(expected, abs=0.05)
    # through the bending check: the design axis of B.6.3.3(3) is that axis
    na = axes(pb.elastic_axis, None, EQUILIBRIUM, depth=pb.depth)
    axis = MAJOR if about == "u" else MINOR
    r = bend(
        4.0, ANGLE, axis, h_over_b=100 / 75, legs_equal=False, neutral_axis=na, profile=profile
    )
    assert r.max_strain is not None and r.max_strain.recalculated
    assert r.max_strain.design_axis == pytest.approx(z, abs=1e-9)
    # and it lies between the elastic and the plastic axes (within half a millimetre)
    low, high = sorted((pb.elastic_axis, pb.plastic_axis))
    assert low - 0.5 < z < high + 0.5


# The equilibrium route, on a T-section built from two rectangles with sharp corners: flange
# 100 × 10 on top of a stem 10 × 90 (h = b = 100, t_w = t_f = 10), bending about the major axis,
# the flange in compression (sagging). The independent check integrates σ·w over 20 000 strips
# with the B.4 stress of the material and bisects ∫σ dA = 0, without the engine's WidthProfile.

T_PROFILE = WidthProfile(outline(TSection(100, 100, 10, 10, Fabrication.ROLLED, r=0)), (0.0, 1.0))


def width_of_t(z: float) -> float:
    return 100.0 if z >= 90.0 else 10.0


def stress_of(model: CSMBilinearModel, rho: float) -> float:
    """σ at ε/ε_y = rho: f_y ρ up to |ρ| = 1, then the hardening line of B.4 (odd about zero)."""
    fy, k = model.material.fy, model.strain_hardening_modulus * model.yield_strain
    value = fy * abs(rho) if abs(rho) <= 1 else fy + k * (abs(rho) - 1)
    return math.copysign(value, rho)


def width_of_t_hogging(z: float) -> float:
    """The same T turned over (hogging): the flange is at the tension fibre, z = 0 to 10."""
    return 100.0 if z < 10.0 else 10.0


def numeric_axis(
    model: CSMBilinearModel,
    ratio: float,
    strips: int = 20_000,
    width: Callable[[float], float] = width_of_t,
) -> float:
    """z (mm from the tension fibre, here the stem tip z = 0) with ∫σ dA = 0, by midpoints."""
    h = 100.0
    dz = h / strips

    def force(z_na: float) -> float:
        total = 0.0
        for i in range(strips):
            z = (i + 0.5) * dz
            rho = ratio * (z - z_na) / (h - z_na)
            total += stress_of(model, rho) * width(z) * dz
        return total

    low, high = 0.5, 99.5
    for _ in range(40):
        mid = (low + high) / 2
        if force(mid) > 0:
            low = mid
        else:
            high = mid
    return (low + high) / 2


def test_equilibrium_axis_of_a_t_section_matches_an_independent_integration() -> None:
    model = worked_model()
    for ratio in (1.0, 2.0, 5.0):
        z = equilibrium_axis(model, T_PROFILE, ratio) - T_PROFILE.low
        assert z == pytest.approx(numeric_axis(model, ratio), abs=2e-3), ratio
    # Hand check, Gere 10.3 (elastic, perfectly plastic material: hardening 0): for a large strain
    # the axis tends to the plastic axis, which halves the area. A = 1000 + 900 = 1900, half 950 is
    # less than the flange 1000, so it lies 9.5 mm below the top: z = 90.5 mm from the stem tip.
    z_plastic = equilibrium_axis(model, T_PROFILE, 1000.0, hardening=0.0) - T_PROFILE.low
    assert z_plastic == pytest.approx(90.5, abs=0.01)
    # With the hardening of B.4 the tension side of the stem takes more stress and the axis moves
    # towards the stem (z falls to the 80s), which is why the plastic axis is only an approximation.
    assert 80.0 < equilibrium_axis(model, T_PROFILE, 15.0) - T_PROFILE.low < 90.5


def test_b633_equilibrium_route_on_the_t_section_template() -> None:
    model = worked_model()
    elastic = 100.0 - 21.0  # typed: the elastic axis z from the stem tip (only used for ε_csm,t)
    na = axes(elastic, None, EQUILIBRIUM, depth=100.0)
    r = bend(4.0, T_SECTION, MAJOR, h_over_b=1.0, neutral_axis=na, profile=T_PROFILE)
    m = r.max_strain
    assert m is not None and m.recalculated and m.method is EQUILIBRIUM
    # elastic step: d_t = 79, d_c = 21: ε_csm,t/ε_y = 4 × 79 / 21 = 15.0476 > 4
    assert m.elastic_tension_ratio == pytest.approx(4 * 79 / 21)
    # design axis: ∫σ dA = 0 with the compression fibre at ε_csm/ε_y = 4
    z_d = numeric_axis(model, 4.0)
    assert m.design_axis == pytest.approx(z_d, abs=2e-3)
    d_t, d_c = m.design_axis, 100.0 - m.design_axis
    assert m.tension_ratio == pytest.approx(4.0 * d_t / d_c)
    assert m.max_ratio == pytest.approx(max(4.0, 4.0 * d_t / d_c))
    step = r.trace.get("z_d")
    assert source_of(step).kind is SourceKind.TEXTBOOK
    assert "Section 10.7" in source_of(step).citation and "(10-28)" in source_of(step).citation
    assert "B.6.3.3(3)" in source_of(step).citation


def test_b633_equilibrium_refuses_a_depth_that_is_not_the_outline_depth() -> None:
    with pytest.raises(InvalidSectionError, match=r"not the depth of the section outline"):
        bend(
            4.0,
            T_SECTION,
            MAJOR,
            h_over_b=1.0,
            neutral_axis=axes(79, None, EQUILIBRIUM, depth=120.0),
            profile=T_PROFILE,
        )


def test_service_t_section_equilibrium_and_midway_from_the_template() -> None:
    geometry = services.GeometryForm(
        services.GeometryKind.TEMPLATE,
        shape=T_SECTION,
        fabrication=Fabrication.ROLLED,
        h=100,
        b=100,
        tw=10,
        tf=10,
        r=0,
        c_stem=90,
        k_sigma={PlateRole.FLANGE: 0.43, PlateRole.STEM: 0.43},
    )
    model = CSMBilinearModel(grade_material("1.4307"))
    ratio_csm = service_run(
        geometry,
        section_type=T_SECTION,
        axis=MAJOR,
        neutral_axis=axes(79, None, EQUILIBRIUM),
    ).result.strain_ratio
    assert ratio_csm > 1
    out = service_run(
        geometry, section_type=T_SECTION, axis=MAJOR, neutral_axis=axes(79, None, EQUILIBRIUM)
    )
    m = out.result.max_strain
    assert m is not None and m.recalculated
    assert m.design_axis == pytest.approx(numeric_axis(model, ratio_csm), abs=2e-3)
    assert out.result.formula is B20 and out.result.alpha == 1.5
    assert {"z_d", "ε_csm,max [design]"} <= {s.symbol for s in out.trace}
    midway = service_run(
        geometry, section_type=T_SECTION, axis=MAJOR, neutral_axis=axes(79, 90.5, MIDWAY)
    ).result.max_strain
    assert midway is not None and midway.design_axis == pytest.approx((79 + 90.5) / 2)
    # the missing typed axes are refused before any calculation
    with pytest.raises(InvalidSectionError, match=r"B\.6\.3\.3"):
        service_run(geometry, section_type=T_SECTION, axis=MAJOR)


def test_service_hogging_puts_the_flange_at_the_tension_fibre() -> None:
    """Distances stay from the tension fibre; hogging only turns the section over (the T's stem is
    then in compression), so the design axis is read from the flange face, mirrored."""
    geometry = services.GeometryForm(
        services.GeometryKind.TEMPLATE,
        shape=T_SECTION,
        fabrication=Fabrication.ROLLED,
        h=100,
        b=100,
        tw=10,
        tf=10,
        r=0,
        c_stem=90,
        k_sigma={PlateRole.FLANGE: 0.43, PlateRole.STEM: 0.43},
    )
    model = CSMBilinearModel(grade_material("1.4307"))
    form = dataclasses.replace(
        service_form(geometry, T_SECTION, MAJOR, neutral_axis=axes(30, None, EQUILIBRIUM)),
        hogging=True,
    )
    out = services.run_bending(model, form)
    m = out.result.max_strain
    assert m is not None and m.recalculated
    expected = numeric_axis(model, out.result.strain_ratio, width=width_of_t_hogging)
    assert m.design_axis == pytest.approx(expected, abs=2e-3)
    sagging = service_run(
        geometry, section_type=T_SECTION, axis=MAJOR, neutral_axis=axes(30, None, EQUILIBRIUM)
    ).result.max_strain
    assert sagging is not None and abs(sagging.design_axis - m.design_axis) > 1.0


def test_symmetric_about_axis_override_sends_an_i_section_through_b633() -> None:
    """A custom I with unequal flanges is not symmetric about its major axis: the hook overrides
    the type table (None keeps it). The detection from geometry is a later step."""
    assert not requires_max_strain(I_SECTION, MAJOR)
    assert requires_max_strain(I_SECTION, MAJOR, False)
    assert not requires_max_strain(T_SECTION, MINOR) and requires_max_strain(T_SECTION, MAJOR)
    assert not requires_max_strain(T_SECTION, MAJOR, True)  # an override the other way
    with pytest.raises(InvalidSectionError, match=r"B\.6\.3\.3"):
        require_neutral_axis(I_SECTION, MAJOR, None, False)
    model = worked_model()
    data = BendingInput(
        model,
        deformation_at(1.5, model),
        I_SECTION,
        MAJOR,
        W_EL,
        W_PL,
        GAMMA,
        0.15,
        neutral_axis=axes(60, 50),
        symmetric_about_axis=False,
    )
    r = CSMBending(data).calculate()
    assert r.max_strain is not None and r.max_strain.max_ratio == pytest.approx(11 / 6)
    assert r.alpha == 2.0  # Table B.2 row of the I-section, major axis
    bracket = 1 + 0.01708896 * 0.8807016 * (11 / 6 - 1) - 0.1192984 / (11 / 6) ** 2.0
    assert r.resistance == pytest.approx(M_PL * bracket, rel=1e-6)
    # not overridden: the same input is a plain B.6.3.2 case and the typed axes are ignored
    plain = dataclasses.replace(data, symmetric_about_axis=None)
    assert CSMBending(plain).calculate().max_strain is None
    # True makes a T-section about its major axis symmetric: no neutral-axis input is needed
    forced = BendingInput(
        model, deformation_at(1.5, model), T_SECTION, MAJOR, W_EL, W_PL, GAMMA, 0.15,
        h_over_b=1.0, symmetric_about_axis=True,
    )  # fmt: skip
    assert CSMBending(forced).calculate().max_strain is None


# --- a custom section: the type and the symmetry come from the drawing ---------------


def drawn(points: list[tuple[float, float]], links: list[tuple[int, int, float]]) -> dict[str, Any]:
    return {
        "custom_nodes": tuple(CustomNode(i, x, y) for i, (x, y) in enumerate(points, start=1)),
        "custom_links": tuple(CustomLink(a, b, t) for a, b, t in links),
    }


# the website's example: an I-section with unequal flanges (194 and 94 mm wide), web 280 x 6
UNEQUAL_I = drawn(
    [(0, 0), (0, 280), (-47, 280), (47, 280), (-97, 0), (97, 0)],
    [(1, 2, 6), (3, 2, 10), (2, 4, 10), (5, 1, 10), (1, 6, 10)],
)
EQUAL_I = drawn(
    [(0, 0), (0, 280), (-47, 280), (47, 280), (-47, 0), (47, 0)],
    [(1, 2, 6), (3, 2, 10), (2, 4, 10), (5, 1, 10), (1, 6, 10)],
)
CHANNEL_DRAWN = drawn(
    [(0, 0), (0, 200), (60, 0), (60, 200)],
    [(3, 1, 10), (1, 2, 6), (2, 4, 10)],
)
CROSS = drawn(
    [(0, 0), (50, 0), (-50, 0), (0, 50), (0, -50)],
    [(1, 2, 5), (1, 3, 5), (1, 4, 5), (1, 5, 5)],
)
B633_INPUTS = axes(114.3, None, EQUILIBRIUM, depth=290.0)


def custom_run(
    drawing: dict[str, Any], symmetric: bool | None = None, **changes: Any
) -> services.BendingOutcome:
    form = dataclasses.replace(
        service_form(plate(100, 5, 4.0), **changes), symmetric_about_axis=symmetric, **drawing
    )
    return services.run_bending(CSMBilinearModel(grade_material("1.4307")), form)


def test_the_unequal_flange_i_section_goes_through_b633_by_itself() -> None:
    out = custom_run(UNEQUAL_I, neutral_axis=B633_INPUTS)
    assert out.result.max_strain is not None  # B.6.3.3, not B.6.3.2
    custom = out.custom
    assert custom is not None and custom.detected is not None
    assert custom.detected.shape is I_SECTION and custom.symmetric is False
    assert custom.symmetry_source == "detected from the drawing" and custom.shape_matches is True
    assert any("B.6.3.3 applies" in note for note in custom.notes)
    step = out.trace.get("sym_axis")
    assert step.value == 0.0 and step.symbol in [s.symbol for s in out.trace]
    assert source_of(step).kind is SourceKind.DERIVED
    assert "not a rule of EN 1993-1-4" in source_of(step).citation
    assert out.trace.get("shape_ok").value == 1.0
    symbols = [s.symbol for s in out.trace]
    assert symbols.index("sym_axis") < symbols.index("M_csm,c,Rd")


def test_without_the_b633_inputs_the_detected_case_asks_for_them() -> None:
    with pytest.raises(InvalidSectionError) as error:
        custom_run(UNEQUAL_I)  # no silent fall back to B.6.3.2
    text = str(error.value)
    assert "I-section with unequal flanges" in text and "B.6.3.3" in text
    assert "elastic neutral axis" in text and "set the section as symmetric" in text


def test_a_symmetric_drawing_stays_on_b632() -> None:
    out = custom_run(EQUAL_I)
    assert out.result.max_strain is None
    assert out.custom is not None and out.custom.symmetric is True
    assert out.custom.symmetry_source == "detected from the drawing"
    assert out.trace.get("sym_axis").value == 1.0
    # the same numbers as a drawing-free run: the detection only decides the route
    assert out.result.resistance == service_run(plate(100, 5, 4.0)).result.resistance


def test_a_typed_symmetry_wins_over_the_drawing_and_says_so() -> None:
    out = custom_run(UNEQUAL_I, symmetric=True)
    assert out.result.max_strain is None  # B.6.3.2, as typed
    custom = out.custom
    assert custom is not None and custom.symmetric is True
    assert custom.symmetry_source == "typed by you"
    assert any("Your choice is used" in n and "not symmetric" in n for n in custom.notes)
    mine = out.trace.get("sym_axis [your choice]")
    assert mine.value == 1.0 and source_of(mine).kind is SourceKind.INPUT
    assert out.trace.get("sym_axis").value == 0.0
    # typing what the drawing says adds no second step
    agreeing = custom_run(UNEQUAL_I, symmetric=False, neutral_axis=B633_INPUTS)
    assert "sym_axis [your choice]" not in [s.symbol for s in agreeing.trace]
    assert agreeing.custom is not None and agreeing.custom.symmetry_source == "typed by you"


def test_a_typed_section_type_wins_over_the_detected_shape_and_says_so() -> None:
    out = custom_run(EQUAL_I, section_type=RHS)  # RHS: Table B.2 has one row for any axis
    custom = out.custom
    assert custom is not None and custom.shape_matches is False
    assert any("look like an I-section" in n and "Your choice is used" in n for n in custom.notes)
    assert out.trace.get("shape_ok").value == 0.0
    assert out.result.alpha == 2.0


def test_a_drawing_that_is_not_an_annex_b_shape_is_noted_not_refused() -> None:
    out = custom_run(CROSS)
    custom = out.custom
    assert custom is not None and custom.detected is not None and custom.detected.shape is None
    assert custom.shape_matches is False
    assert any("not one of the Annex B shapes (B.2)" in n for n in custom.notes)
    assert any("I-section you chose" in n or "(I-section) is used" in n for n in custom.notes)
    assert out.result.resistance > 0  # B.6.3.2 ran on the typed section type


def test_a_broken_table_gives_a_note_and_the_typed_behaviour() -> None:
    broken = drawn([(0, 0)], [(1, 99, 5)])
    out = custom_run(broken)
    assert out.custom is not None and out.custom.detected is None
    assert any("were not detected" in n for n in out.custom.notes)
    assert out.result.max_strain is None


def test_h_over_b_of_a_drawn_channel_picks_the_row_of_table_b2() -> None:
    # channel about the minor axis: h/b = (200 + 10 + ...) / 60 is above 2, so α = 1.0 (not 1.5)
    out = custom_run(
        CHANNEL_DRAWN, section_type=CHANNEL, axis=MINOR, neutral_axis=axes(20, 30, MIDWAY, 60)
    )
    d = out.custom.detected if out.custom else None
    assert d is not None and d.shape is CHANNEL and d.h_over_b is not None and d.h_over_b >= 2
    assert out.result.alpha == 1.0
    step = out.trace.get("h/b [drawing]")
    assert step.value == pytest.approx(d.h_over_b)
    assert source_of(step).kind is SourceKind.DERIVED
    assert out.custom is not None and out.custom.symmetric is False  # the channel's minor axis
    assert out.result.max_strain is not None


def test_a_drawn_channel_about_its_major_axis_is_symmetric() -> None:
    out = custom_run(CHANNEL_DRAWN, section_type=CHANNEL, axis=MAJOR)
    assert out.custom is not None and out.custom.symmetric is True
    assert out.result.max_strain is None and out.result.alpha == 2.0
    assert "h/b [drawing]" not in [s.symbol for s in out.trace]  # the table does not ask for it


def test_equal_and_unequal_drawn_angles_pick_their_rows() -> None:
    equal = drawn([(0, 0), (80, 0), (0, 80)], [(2, 1, 8), (1, 3, 8)])
    unequal = drawn([(0, 0), (60, 0), (0, 100)], [(2, 1, 8), (1, 3, 8)])
    kwargs: dict[str, Any] = {
        "section_type": ANGLE,
        "axis": MAJOR,
        "neutral_axis": axes(30, 40, MIDWAY, 80),
    }
    a, b = custom_run(equal, **kwargs), custom_run(unequal, **kwargs)
    assert (a.result.alpha, b.result.alpha) == (1.0, 1.5)
    assert a.trace.get("legs_eq").value == 1.0 and b.trace.get("legs_eq").value == 0.0
    assert a.custom is not None and a.custom.symmetric is False  # angles: B.6.3.3
    assert any("45°" in n for n in a.custom.detected.notes) if a.custom.detected else False


def test_the_bounding_box_gives_h_over_b_when_the_type_is_not_the_detected_one() -> None:
    # a channel drawing checked as a T-section about its major axis: Table B.2 needs h/b
    out = custom_run(
        CHANNEL_DRAWN, section_type=T_SECTION, axis=MAJOR, neutral_axis=axes(40, 50, MIDWAY, 210)
    )
    assert out.custom is not None and out.custom.shape_matches is False
    assert any("bounding box" in n for n in out.custom.notes)
    assert out.trace.get("h/b [drawing]").value == pytest.approx(210 / 63)
    assert out.result.alpha == 1.5  # h/b >= 1


def test_a_template_section_is_unchanged_by_the_detection() -> None:
    geometry = services.GeometryForm(
        services.GeometryKind.TEMPLATE,
        shape=I_SECTION,
        fabrication=Fabrication.ROLLED,
        h=200,
        b=100,
        tw=5.6,
        tf=8.5,
        r=12,
        k_sigma={PlateRole.WEB: 4.0, PlateRole.FLANGE: 0.43},
    )
    out = service_run(geometry)
    assert out.custom is None
    assert not {"sym_axis", "shape_ok", "h/b [drawing]"} & {s.symbol for s in out.trace}
