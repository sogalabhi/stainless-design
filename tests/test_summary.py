"""B.1 to B.3: the summary of every CSM resistance, with the scope checks and decision paths.

A load case with all its inputs is computed; one with a gap is "waiting for inputs" (which ones);
one the clauses refuse is "not applicable" (why). Nothing is defaulted. The numbers are those of
the individual runs (checked here against them), so the hand values live in the other test files;
this file checks the wiring of B.3: N_t,Rd = N_csm,t,Rd (B.1), N_c,Rd = N_csm,c,Rd (B.2),
M_c,Rd = M_csm,c,Rd (B.3), and the B.6.4 criterion as B.3(2) allows.
"""

import pytest

from helpers import GAMMA_M0, NU, OMEGA, E, grade_material
from stainless_csm import services
from stainless_csm.core.enums import SectionType, StainlessFamily
from stainless_csm.csm.bending import BendingAxis, DesignAxisMethod, NeutralAxisInput
from stainless_csm.csm.scope import MemberType, ScopeStatus
from stainless_csm.material_models.csm_bilinear import CSMBilinearModel
from stainless_csm.sections.properties import CustomLink, CustomNode
from test_bending import plate
from test_combined import combined_form
from test_decision_path import i_geometry

I_SECTION = SectionType.I_SECTION
CASE_KEYS = ["tension", "compression", "bending-major", "combined"]


def model(designation: str = "1.4307") -> CSMBilinearModel:
    return CSMBilinearModel(grade_material(designation))


def material_form(designation: str = "1.4307", **changes: object) -> services.MaterialForm:
    return services.MaterialForm(designation, E, **changes)  # type: ignore[arg-type]


def tension_form(**changes: object) -> services.TensionForm:
    fields: dict[str, object] = {"area": 2800.0, "section_type": I_SECTION, "gamma_m0": GAMMA_M0}
    fields.update(changes)
    return services.TensionForm(**fields)  # type: ignore[arg-type]


def compression_form(geometry: services.GeometryForm | None = None, **changes: object):  # type: ignore[no-untyped-def]
    fields: dict[str, object] = {
        "deformation": services.DeformationForm(geometry or i_geometry(4.0, 0.43), OMEGA, NU),
        "area": 2800.0,
        "gamma_m0": GAMMA_M0,
    }
    fields.update(changes)
    return services.CompressionForm(**fields)  # type: ignore[arg-type]


def bending_form(**changes: object) -> services.BendingForm:
    fields: dict[str, object] = {
        "deformation": services.DeformationForm(i_geometry(23.9, 0.43), OMEGA, NU),
        "section_type": I_SECTION,
        "axis": BendingAxis.MAJOR,
        "w_el": 200e3,
        "w_pl": 230e3,
        "gamma_m0": GAMMA_M0,
        "lambda_lt": 0.15,
    }
    fields.update(changes)
    return services.BendingForm(**fields)  # type: ignore[arg-type]


def full_form(**changes: object) -> services.SummaryForm:
    fields: dict[str, object] = {
        "material": material_form(),
        "tension": tension_form(),
        "compression": compression_form(),
        "bending": (bending_form(),),
        "combined": combined_form(300_000, 10e6, 5e6),
        "member_type": MemberType.COLD_FORMED_RHS,
        "member_lambda_major": 0.25,
        "member_lambda_minor": 0.25,
    }
    fields.update(changes)
    return services.SummaryForm(**fields)  # type: ignore[arg-type]


def by_key(outcome: services.SummaryOutcome) -> dict[str, services.SummaryCase]:
    return {case.key: case for case in outcome.cases}


# --- every input given --------------------------------------------------------------------------


def test_every_case_computed_and_named_as_b3_replaces_it() -> None:
    m = model()
    out = services.run_summary(m, full_form())
    cases = by_key(out)
    assert list(cases) == CASE_KEYS
    assert all(c.status is services.CaseStatus.COMPUTED for c in cases.values())

    # B.3(1): N_t,Rd = N_csm,t,Rd (B.1), N_c,Rd = N_csm,c,Rd (B.2), M_c,Rd = M_csm,c,Rd (B.3)
    t = cases["tension"].resistances
    assert [(r.replaces, r.equals, r.formula, r.clause) for r in t] == [
        ("N_t,Rd", "N_csm,t,Rd", "B.1", "B.6.1")
    ]
    assert t[0].value == pytest.approx(services.run_tension(m, tension_form()).resistance)
    assert t[0].unit == "N"
    c = cases["compression"].resistances
    assert [(r.replaces, r.equals, r.formula, r.clause) for r in c] == [
        ("N_c,Rd", "N_csm,c,Rd", "B.2", "B.6.2")
    ]
    assert c[0].value == pytest.approx(
        services.run_compression(m, compression_form()).result.resistance
    )
    b = cases["bending-major"].resistances
    assert [(r.replaces, r.equals, r.formula, r.clause) for r in b] == [
        ("M_c,Rd", "M_csm,c,Rd", "B.3", "B.6.3.2")
    ]
    assert b[0].value == pytest.approx(services.run_bending(m, bending_form()).result.resistance)
    assert b[0].unit == "N mm"


def test_the_combined_case_gives_the_criterion_of_b3_2() -> None:
    m = model()
    out = services.run_summary(m, full_form())
    combined = by_key(out)["combined"]
    direct = services.run_combined(m, combined_form(300_000, 10e6, 5e6)).result
    verdict = combined.verdict
    assert verdict is not None and combined.resistances == ()
    assert (verdict.formula, verdict.clause) == (direct.formula.value, "B.6.4.1")
    assert verdict.criterion == pytest.approx(direct.criterion)
    assert verdict.satisfied is direct.satisfied


def test_every_computed_case_has_a_decision_path_from_the_engine() -> None:
    out = services.run_summary(model(), full_form())
    for case in out.cases:
        assert len(case.decision_path) >= 2, case.key
    cases = by_key(out)
    assert cases["tension"].decision_path[0].question == "Does the section have holes?"
    assert cases["combined"].decision_path[0].question.startswith("In compression: ")
    assert cases["combined"].decision_path[-1].question == "Bending about one axis or two?"


def test_the_b18_range_names_the_interpolated_resistance_too() -> None:
    form = full_form(bending=(bending_form(lambda_lt=0.3, m_c_rd=40e6),))
    case = by_key(services.run_summary(model("1.4301"), form))["bending-major"]
    assert [(r.equals, r.clause) for r in case.resistances] == [
        ("M_csm,c,Rd", "B.6.3.2"),
        ("M_csm,int,Rd", "B.6.3.1(2), B.18"),
    ]
    steps = [s.clause for s in case.decision_path]
    assert "B.6.3.1(2), B.18" in steps


def test_the_symmetry_answer_says_where_it_came_from_for_a_drawing() -> None:
    # unequal-flange I-section drawn as nodes and links, bent about the major axis: not symmetric
    nodes = (
        CustomNode(1, 0, 0),
        CustomNode(2, 0, 280),
        CustomNode(3, -47, 280),
        CustomNode(4, 47, 280),
        CustomNode(5, -97, 0),
        CustomNode(6, 97, 0),
    )
    links = (
        CustomLink(1, 2, 6),
        CustomLink(3, 2, 10),
        CustomLink(2, 4, 10),
        CustomLink(5, 1, 10),
        CustomLink(1, 6, 10),
    )
    form = bending_form(
        deformation=services.DeformationForm(plate(250, 3, 8.0), OMEGA, NU),
        custom_nodes=nodes,
        custom_links=links,
        neutral_axis=NeutralAxisInput(285.0, 100.0, DesignAxisMethod.MIDWAY, 130.0),
    )
    case = by_key(
        services.run_summary(
            model("1.4301"), services.SummaryForm(material_form("1.4301"), bending=(form,))
        )
    )["bending-major"]
    assert case.status is services.CaseStatus.COMPUTED
    sym = next(s for s in case.decision_path if s.question.startswith("Is the bending axis"))
    assert sym.answer.startswith("No") and sym.answer.endswith("[detected from the drawing]")
    assert sym.clause == "B.6.3.3"


# --- partial inputs: waiting --------------------------------------------------------------------


def test_nothing_entered_is_every_case_waiting_and_the_scope_not_checked() -> None:
    out = services.run_summary(model(), services.SummaryForm(material_form()))
    assert [c.key for c in out.cases] == ["tension", "compression", "bending", "combined"]
    assert all(c.status is services.CaseStatus.WAITING for c in out.cases)
    assert "area A" in out.cases[0].missing and "γM0" in out.cases[0].missing
    assert "W_el" in out.cases[2].missing and "λ_LT" in out.cases[2].missing
    assert all(not c.resistances and c.verdict is None for c in out.cases)
    assert out.scope.status is ScopeStatus.NOT_CHECKED
    assert {c.status for c in out.scope.checks} == {ScopeStatus.NOT_CHECKED}


def test_only_tension_given_runs_it_and_waits_for_the_rest() -> None:
    form = services.SummaryForm(material_form(), tension=tension_form())
    cases = by_key(services.run_summary(model(), form))
    assert cases["tension"].status is services.CaseStatus.COMPUTED
    for key in ("compression", "bending", "combined"):
        assert cases[key].status is services.CaseStatus.WAITING, key


def test_a_gap_inside_a_case_names_the_missing_input() -> None:
    # the template needs k_σ for each plate role: leave the flange's out
    geometry = i_geometry(4.0, 0.43)
    gap = services.GeometryForm(
        geometry.kind,
        shape=geometry.shape,
        fabrication=geometry.fabrication,
        h=geometry.h,
        b=geometry.b,
        tw=geometry.tw,
        tf=geometry.tf,
        r=geometry.r,
    )
    form = services.SummaryForm(material_form(), compression=compression_form(gap))
    case = by_key(services.run_summary(model(), form))["compression"]
    assert case.status is services.CaseStatus.WAITING
    assert any("k_σ of the" in name for name in case.missing)
    assert case.reason is not None and "please give" in case.reason


def test_bending_in_the_b18_range_waits_for_m_c_rd_without_a_template() -> None:
    """A section given as plates has no template to classify: M_c,Rd of 8.2.4 stays an input."""
    plates = services.GeometryForm(
        services.GeometryKind.PLATES, plates=(services.PlateForm("web", 100, 5, 23.9),)
    )
    form = services.SummaryForm(
        material_form(),
        bending=(
            bending_form(lambda_lt=0.3, deformation=services.DeformationForm(plates, OMEGA, NU)),
        ),
    )
    case = by_key(services.run_summary(model(), form))["bending-major"]
    assert case.status is services.CaseStatus.WAITING and case.missing == ("M_c,Rd",)
    assert case.reason is not None and "section template" in case.reason


def test_bending_in_the_b18_range_computes_m_c_rd_for_a_template() -> None:
    form = services.SummaryForm(material_form(), bending=(bending_form(lambda_lt=0.3),))
    case = by_key(services.run_summary(model(), form))["bending-major"]
    assert case.status is services.CaseStatus.COMPUTED


def test_an_unsymmetric_bending_waits_for_the_neutral_axis_inputs() -> None:
    form = services.SummaryForm(
        material_form(),
        bending=(bending_form(section_type=SectionType.T_SECTION, axis=BendingAxis.MAJOR),),
    )
    case = by_key(services.run_summary(model(), form))["bending-major"]
    assert case.status is services.CaseStatus.WAITING
    assert "elastic neutral axis" in case.missing


# --- not applicable and invalid -----------------------------------------------------------------


def test_tension_with_holes_is_not_applicable_with_the_clause_reason() -> None:
    form = services.SummaryForm(material_form(), tension=tension_form(has_holes=True))
    case = by_key(services.run_summary(model(), form))["tension"]
    assert case.status is services.CaseStatus.NOT_APPLICABLE
    assert case.reason is not None and "B.6.1(1)" in case.reason and not case.resistances


def test_lambda_lt_above_0_4_is_not_applicable_and_the_scope_says_not_satisfied() -> None:
    form = services.SummaryForm(material_form(), bending=(bending_form(lambda_lt=0.5),))
    out = services.run_summary(model(), form)
    case = by_key(out)["bending-major"]
    assert case.status is services.CaseStatus.NOT_APPLICABLE
    assert case.reason is not None and "B.6.3.1 does not apply" in case.reason
    ltb = [c for c in out.scope.checks if c.name.startswith("Lateral-torsional")]
    assert [c.status for c in ltb] == [ScopeStatus.NOT_SATISFIED]
    assert out.scope.status is ScopeStatus.NOT_SATISFIED


def test_a_section_beyond_the_b5_limit_is_not_applicable_and_not_satisfied_in_scope() -> None:
    # one plate b = 1500, t = 2, k_σ = 4: σ_cr = 4 π² 200000 2² / (12 × 0.91 × 1500²) = 1.285,
    # λ = √(210 / 1.285) = 12.8 > 1.60
    form = services.SummaryForm(material_form(), compression=compression_form(plate(1500, 2, 4.0)))
    out = services.run_summary(model(), form)
    case = by_key(out)["compression"]
    assert case.status is services.CaseStatus.NOT_APPLICABLE
    assert case.reason is not None and "too slender" in case.reason
    check = [c for c in out.scope.checks if c.name.startswith("Cross-section slenderness")]
    assert [c.status for c in check] == [ScopeStatus.NOT_SATISFIED]
    assert "above the limit 1.6" in check[0].reason


def test_a_bad_value_is_invalid_and_does_not_stop_the_others() -> None:
    form = full_form(tension=tension_form(area=-5.0))
    cases = by_key(services.run_summary(model(), form))
    assert cases["tension"].status is services.CaseStatus.INVALID
    assert cases["tension"].reason is not None and "Area" in cases["tension"].reason
    assert cases["compression"].status is services.CaseStatus.COMPUTED


# --- the scope ----------------------------------------------------------------------------------


def test_all_checks_given_and_inside_the_limits_is_satisfied() -> None:
    form = full_form(
        tension=None,
        member_type=MemberType.HOT_ROLLED_WELDED_I,
        member_lambda_major=0.15,
        member_lambda_minor=0.15,
    )
    out = services.run_summary(model(), form)
    non_tension = [c for c in out.scope.checks if c.case != "tension"]
    assert {c.status for c in non_tension} == {ScopeStatus.SATISFIED}
    # the tension case waits (nothing entered) but is not in the scope checks, so the rest decide
    assert out.scope.status is ScopeStatus.SATISFIED


def test_the_tension_slenderness_is_not_checked_and_says_why() -> None:
    out = services.run_summary(model(), full_form())
    check = [
        c for c in out.scope.checks if c.case == "tension" and c.name.startswith("Cross-section")
    ]
    assert check[0].status is ScopeStatus.NOT_CHECKED
    assert "only the area" in check[0].reason.lower() or "needs only the area" in check[0].reason


def test_member_lambda_above_the_table_8_3_limit_is_not_satisfied() -> None:
    # cold-formed RHS, austenitic 1.4307: λ̄0 = 0.3; λ̄ = 0.35 on the minor axis fails
    form = full_form(member_lambda_major=0.25, member_lambda_minor=0.35)
    out = services.run_summary(model(), form)
    member = [c for c in out.scope.checks if c.clause == "8.3.2.1(3), Table 8.3"]
    assert [c.status for c in member] == [ScopeStatus.SATISFIED, ScopeStatus.NOT_SATISFIED]
    assert out.scope.status is ScopeStatus.NOT_SATISFIED


def test_the_member_limit_follows_the_steel_family() -> None:
    # duplex 1.4462, hot rolled I: λ̄0 = 0.3, so λ̄ = 0.25 passes; austenitic would fail at 0.25
    form = services.SummaryForm(
        material_form("1.4462"),
        member_type=MemberType.HOT_ROLLED_WELDED_I,
        member_lambda_major=0.25,
        member_lambda_minor=0.25,
    )
    out = services.run_summary(model("1.4462"), form)
    assert {c.status for c in out.scope.checks} == {ScopeStatus.SATISFIED}
    assert model("1.4462").material.family is StainlessFamily.DUPLEX


def test_the_member_checks_without_inputs_are_not_checked_not_refused() -> None:
    form = full_form(member_type=None, member_lambda_major=None, member_lambda_minor=None)
    out = services.run_summary(model(), form)
    member = [c for c in out.scope.checks if c.clause == "8.3.2.1(3), Table 8.3"]
    assert [c.status for c in member] == [ScopeStatus.NOT_CHECKED] * 2
    assert "member type" in member[0].reason


def test_a_custom_shape_outside_annex_b_is_outside_b2() -> None:
    cross_nodes = (
        CustomNode(1, 0, 0),
        CustomNode(2, 50, 0),
        CustomNode(3, -50, 0),
        CustomNode(4, 0, 50),
        CustomNode(5, 0, -50),
    )
    cross_links = tuple(CustomLink(1, n, 5) for n in (2, 3, 4, 5))
    form = services.SummaryForm(
        material_form(),
        compression=compression_form(
            plate(100, 5, 4.0), custom_nodes=cross_nodes, custom_links=cross_links
        ),
    )
    out = services.run_summary(model(), form)
    check = [c for c in out.scope.checks if c.name.startswith("The section is one of the six")]
    assert [c.status for c in check] == [ScopeStatus.NOT_SATISFIED]
    assert check[0].reason.startswith("Outside B.2")
    assert out.scope.status is ScopeStatus.NOT_SATISFIED
    # the resistance itself is still computed from the typed plates: the scope says it is outside
    assert by_key(out)["compression"].status is services.CaseStatus.COMPUTED


def test_enhanced_strengths_add_the_b3_3_note() -> None:
    enhanced = services.MaterialForm(None, E, StainlessFamily.AUSTENITIC, 260.0, 540.0, True)
    out = services.run_summary(
        CSMBilinearModel(services.build_material(enhanced)), services.SummaryForm(enhanced)
    )
    assert len(out.scope.notes) == 1 and out.scope.notes[0].startswith("B.3(3):")
    assert "f_ya and f_ua" in out.scope.notes[0] and "5.1.2.3" in out.scope.notes[0]
    plain = services.run_summary(model(), services.SummaryForm(material_form()))
    assert plain.scope.notes == ()


def test_the_scope_working_has_unique_symbols_and_names_its_sources() -> None:
    out = services.run_summary(model(), full_form())
    symbols = [s.symbol for s in out.trace]
    assert len(symbols) == len(set(symbols)) and len(symbols) >= 5
    assert all(s.source.citation.startswith("EN 1993-1-4:2025") for s in out.trace)
    assert any("8.3.3.1(3)" in s.description for s in out.trace)


def test_the_combined_case_checks_the_lambda_lt_of_each_axis_with_a_moment() -> None:
    out = services.run_summary(
        model(), services.SummaryForm(material_form(), combined=combined_form(300_000, 10e6, 5e6))
    )
    ltb = [c for c in out.scope.checks if c.name.startswith("Lateral-torsional")]
    assert len(ltb) == 2 and {c.case for c in ltb} == {"combined"}
    only_y = services.run_summary(
        model(), services.SummaryForm(material_form(), combined=combined_form(300_000, 10e6, 0.0))
    )
    assert len([c for c in only_y.scope.checks if c.name.startswith("Lateral-torsional")]) == 1
