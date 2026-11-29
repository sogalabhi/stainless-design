"""B.1 to B.3: the scope checks of B.2 (section type, cross-section slenderness, member limits).

Table 8.3 (λ̄0 only) is read from data/member_slenderness.json. The cells below are spot-checked
against the printed table (austenitic, duplex, ferritic):
    hot rolled and welded I-sections, either axis   0.2  0.3  0.2
    cold-formed RHS                                 0.3  0.3  0.2
    cold-formed circular and elliptical HS          0.2  0.3  0.2
    hot finished RHS and CHS, welded box, lipped channel and hat, other open   0.2  0.2  0.2
"""

import pytest

from helpers import OMEGA, grade_material
from stainless_csm.core.enums import SectionType, StainlessFamily
from stainless_csm.core.errors import InvalidSectionError
from stainless_csm.csm.bending import BendingAxis
from stainless_csm.csm.deformation_capacity import CSMDeformationCapacity, SectionFamily
from stainless_csm.csm.scope import (
    LTB_CLAUSE_CITED,
    MemberType,
    ScopeReport,
    ScopeStatus,
    check_cross_section,
    check_lateral_torsional,
    check_member,
    check_section_type,
    limit_slenderness,
)
from stainless_csm.data.repository import member_limit_rows
from stainless_csm.material_models.csm_bilinear import CSMBilinearModel
from test_detect import detect

AUSTENITIC, DUPLEX, FERRITIC = (
    StainlessFamily.AUSTENITIC,
    StainlessFamily.DUPLEX,
    StainlessFamily.FERRITIC,
)
MAJOR, MINOR = BendingAxis.MAJOR, BendingAxis.MINOR


# --- Table 8.3 ---------------------------------------------------------------------------------


def test_table_8_3_has_every_member_type_and_the_i_section_has_two_axes() -> None:
    rows = member_limit_rows()
    assert {r.member_type for r in rows} == {m.value for m in MemberType}
    assert [r.axis for r in rows if r.member_type == "hot_rolled_welded_i"] == ["major", "minor"]
    assert all(r.axis == "any" for r in rows if r.member_type != "hot_rolled_welded_i")
    assert MemberType.COLD_FORMED_RHS.label == "Cold-formed rectangular hollow sections"


@pytest.mark.parametrize(
    ("member", "axis", "expected"),
    [
        (MemberType.HOT_ROLLED_WELDED_I, MAJOR, (0.2, 0.3, 0.2)),
        (MemberType.HOT_ROLLED_WELDED_I, MINOR, (0.2, 0.3, 0.2)),
        (MemberType.COLD_FORMED_RHS, MAJOR, (0.3, 0.3, 0.2)),
        (MemberType.COLD_FORMED_RHS, MINOR, (0.3, 0.3, 0.2)),
        (MemberType.COLD_FORMED_CHS, MAJOR, (0.2, 0.3, 0.2)),
        (MemberType.HOT_FINISHED_RHS, MINOR, (0.2, 0.2, 0.2)),
        (MemberType.HOT_FINISHED_CHS, MAJOR, (0.2, 0.2, 0.2)),
        (MemberType.WELDED_BOX, MAJOR, (0.2, 0.2, 0.2)),
        (MemberType.COLD_FORMED_LIPPED_CHANNEL_HAT, MINOR, (0.2, 0.2, 0.2)),
        (MemberType.OTHER_OPEN, MAJOR, (0.2, 0.2, 0.2)),
    ],
)
def test_table_8_3_cells(
    member: MemberType, axis: BendingAxis, expected: tuple[float, float, float]
) -> None:
    got = tuple(limit_slenderness(member, axis, f) for f in (AUSTENITIC, DUPLEX, FERRITIC))
    assert got == expected


# --- member limits: flexural buckling, 8.3.2.1(3) -----------------------------------------------


def test_lambda_below_and_at_the_limit_is_satisfied_above_is_not() -> None:
    # cold-formed RHS, austenitic: λ̄0 = 0.3. 0.25 and 0.3 are inside, 0.31 is outside.
    for lam, status in (
        (0.25, ScopeStatus.SATISFIED),
        (0.3, ScopeStatus.SATISFIED),
        (0.31, ScopeStatus.NOT_SATISFIED),
    ):
        major, _ = check_member(MemberType.COLD_FORMED_RHS, AUSTENITIC, lam, 0.1)
        assert major.status is status, lam
    major, _ = check_member(MemberType.COLD_FORMED_RHS, AUSTENITIC, 0.31, 0.1)
    assert "λ̄ = 0.31 is above λ̄0 = 0.3" in major.reason and "use 8.3.2" in major.reason
    assert major.clause == "8.3.2.1(3), Table 8.3"


def test_the_same_lambda_passes_for_a_duplex_i_section_and_fails_for_austenitic() -> None:
    # hot rolled I-section: λ̄0 = 0.3 duplex, 0.2 austenitic and ferritic; λ̄ = 0.25
    assert check_member(MemberType.HOT_ROLLED_WELDED_I, DUPLEX, 0.25, 0.25)[0].status is (
        ScopeStatus.SATISFIED
    )
    for family in (AUSTENITIC, FERRITIC):
        major, minor = check_member(MemberType.HOT_ROLLED_WELDED_I, family, 0.25, 0.25)
        assert major.status is minor.status is ScopeStatus.NOT_SATISFIED


def test_each_axis_has_its_own_lambda() -> None:
    major, minor = check_member(MemberType.WELDED_BOX, AUSTENITIC, 0.1, 0.5)
    assert (major.status, minor.status) == (ScopeStatus.SATISFIED, ScopeStatus.NOT_SATISFIED)
    assert major.step is not None and "major" in major.step.symbol
    assert minor.step is not None and minor.step.value == 0.5


def test_member_checks_are_a_status_when_an_input_is_missing_not_an_error() -> None:
    no_type = check_member(None, AUSTENITIC, 0.1, 0.1)
    assert all(c.status is ScopeStatus.NOT_CHECKED for c in no_type)
    assert "Give the member type (Table 8.3)" in no_type[0].reason
    no_lambda = check_member(MemberType.OTHER_OPEN, AUSTENITIC, None, 0.1)
    assert no_lambda[0].status is ScopeStatus.NOT_CHECKED
    assert no_lambda[0].reason == "Not checked: give λ̄ (member design, 8.3.2.1)."
    assert no_lambda[0].step is None and no_lambda[1].status is ScopeStatus.SATISFIED


def test_a_negative_member_slenderness_is_refused() -> None:
    with pytest.raises(InvalidSectionError, match="zero or more"):
        check_member(MemberType.OTHER_OPEN, AUSTENITIC, -0.1, None)


# --- lateral-torsional buckling, 8.3.3(3) (cited by B.2 as 8.3.3.1(3)) -------------------------


def test_lambda_lt_up_to_0_4_is_satisfied_above_is_not() -> None:
    assert check_lateral_torsional(0.4).status is ScopeStatus.SATISFIED
    assert check_lateral_torsional(0.0).status is ScopeStatus.SATISFIED
    over = check_lateral_torsional(0.41, "bending-major")
    assert over.status is ScopeStatus.NOT_SATISFIED and over.case == "bending-major"
    assert "above 0.4" in over.reason and "B.6.3 does not apply" in over.reason


def test_the_cross_reference_slip_is_recorded_in_the_clause_and_the_working() -> None:
    check = check_lateral_torsional(0.3)
    assert check.clause == LTB_CLAUSE_CITED == "8.3.3(3) (B.2 cites it as 8.3.3.1(3))"
    assert check.step is not None
    assert check.step.clause == "8.3.3(3)"
    assert "B.2 cites this as 8.3.3.1(3), the printed clause is 8.3.3(3)" in check.step.description
    assert check.step.source.citation == "EN 1993-1-4:2025, 8.3.3(3), cited in B.2 as 8.3.3.1(3)"


def test_lambda_lt_not_given_is_not_checked_and_a_negative_one_is_refused() -> None:
    assert check_lateral_torsional(None).status is ScopeStatus.NOT_CHECKED
    with pytest.raises(InvalidSectionError):
        check_lateral_torsional(-0.1)


# --- B.2: the section type ----------------------------------------------------------------------


def test_a_template_type_is_one_of_the_six() -> None:
    for shape in SectionType:
        check = check_section_type(shape, None)
        assert check.status is ScopeStatus.SATISFIED and shape.value in check.reason


def test_no_section_type_is_not_checked() -> None:
    check = check_section_type(None, None)
    assert check.status is ScopeStatus.NOT_CHECKED and check.reason == "Give the section type."


def test_a_detected_i_section_is_satisfied_with_or_without_a_choice() -> None:
    d = detect(
        [(0, 0), (0, 200), (-50, 0), (50, 0), (-50, 200), (50, 200)],
        [(1, 2, 6), (3, 1, 10), (1, 4, 10), (5, 2, 10), (2, 6, 10)],
    )
    assert d.shape is SectionType.I_SECTION
    chosen = check_section_type(SectionType.I_SECTION, d, drawn=True)
    assert chosen.status is ScopeStatus.SATISFIED
    only_drawn = check_section_type(None, d, drawn=True)
    assert only_drawn.status is ScopeStatus.SATISFIED and "detected from the drawing" in (
        only_drawn.reason
    )


def test_a_custom_shape_outside_annex_b_is_outside_b2_with_the_reason() -> None:
    cross = detect(
        [(0, 0), (50, 0), (-50, 0), (0, 50), (0, -50)],
        [(1, 2, 5), (1, 3, 5), (1, 4, 5), (1, 5, 5)],
    )
    assert cross.shape is None
    check = check_section_type(SectionType.I_SECTION, cross, drawn=True)
    assert check.status is ScopeStatus.NOT_SATISFIED
    assert check.reason.startswith("Outside B.2: your nodes and links are not an I-section")
    assert cross.reason is not None and cross.reason in check.reason
    z = detect([(0, 0), (0, 200), (60, 0), (-60, 200)], [(3, 1, 10), (1, 2, 6), (2, 4, 10)])
    assert "Z-section" in check_section_type(None, z, drawn=True).reason


def test_a_drawing_that_disagrees_with_the_chosen_type_is_outside_b2_as_entered() -> None:
    channel = detect([(0, 0), (0, 200), (60, 0), (60, 200)], [(3, 1, 10), (1, 2, 6), (2, 4, 10)])
    check = check_section_type(SectionType.I_SECTION, channel, drawn=True)
    assert check.status is ScopeStatus.NOT_SATISFIED
    assert "draw a channel, but the section type is I-section" in check.reason


def test_a_drawing_that_cannot_be_read_is_not_checked() -> None:
    check = check_section_type(SectionType.RHS, None, drawn=True)
    assert check.status is ScopeStatus.NOT_CHECKED


# --- B.2: the cross-section slenderness limit ---------------------------------------------------


def deformation(lam: float, family: SectionFamily = SectionFamily.FLAT_PLATES):  # type: ignore[no-untyped-def]
    model = CSMBilinearModel(grade_material("1.4307"))
    return CSMDeformationCapacity(model, family, lam, OMEGA).calculate()


def test_slenderness_within_and_beyond_the_b5_limit() -> None:
    # plates: limit 1.60; circular hollow sections: 0.60
    inside = check_cross_section(deformation(1.6), "compression")
    assert inside.status is ScopeStatus.SATISFIED and "is within the limit 1.6" in inside.reason
    outside = check_cross_section(deformation(1.7), "compression")
    assert outside.status is ScopeStatus.NOT_SATISFIED
    assert "λ_p,cs = 1.7 is above the limit 1.6" in outside.reason
    assert outside.step is not None and outside.step.substituted == "1.7 > 1.6"
    tube = check_cross_section(deformation(0.61, SectionFamily.CIRCULAR_HOLLOW), "bending")
    assert tube.status is ScopeStatus.NOT_SATISFIED and "λ_c,cs = 0.61" in tube.reason


def test_no_deformation_result_is_not_checked_with_the_reason_given() -> None:
    check = check_cross_section(None, "tension", "Only the area was given.")
    assert check.status is ScopeStatus.NOT_CHECKED and check.reason == "Only the area was given."


# --- the report ---------------------------------------------------------------------------------


def test_the_report_status_is_the_worst_check() -> None:
    ok = check_lateral_torsional(0.1)
    unknown = check_lateral_torsional(None)
    bad = check_lateral_torsional(0.9)
    assert ScopeReport((ok,)).status is ScopeStatus.SATISFIED
    assert ScopeReport((ok, unknown)).status is ScopeStatus.NOT_CHECKED
    assert ScopeReport((ok, unknown, bad)).status is ScopeStatus.NOT_SATISFIED
    assert ScopeReport(()).status is ScopeStatus.NOT_CHECKED
