"""The decision path: each result carries the questions the engine asked, built from the branch it
took (docs/ui-redesign-plan.md, section 2a). Every branch has a test that reads the path.

Hand values used (grade 1.4307 and the worked bending example of tests/test_bending.py):
- tension: C₁ε_u/ε_y of 1.4307 is 55.2 (above 15), so 15 governs; of the duplex 1.4462 it is below
  15, so the material ductility governs;
- compression of one plate b = 250, t = 3, k_σ = 8: λ = 1.0043 (> 0.68), ε_csm/ε_y = 0.77 < 1, so
  B.15; a rolled I-section with k_σ 4 and 0.43: λ = 0.4839, ε_csm/ε_y = 3.41 ≥ 1, so B.16;
- combined: N_csm,Rd = 600 000 N, M_csm,y,Rd = 40e6, M_csm,z,Rd = 25e6 (typed), so N_Ed = 300 000
  gives n_csm = 0.5; the I-section has a = 800 / 2800 = 0.285714.
"""

import pytest

from helpers import NU, OMEGA, grade_material
from stainless_csm import services
from stainless_csm.core.decision import DecisionStep, prefixed
from stainless_csm.core.enums import SectionType
from stainless_csm.core.trace import SourceKind, code
from stainless_csm.csm.bending import BendingAxis
from stainless_csm.material_models.csm_bilinear import CSMBilinearModel
from stainless_csm.sections.templates import Fabrication, PlateRole
from test_bending import MAJOR, T_SECTION, axes, bend, plate, service_run
from test_combined import combine, combine_chs, combine_i, combined_form


def model(designation: str = "1.4307") -> CSMBilinearModel:
    return CSMBilinearModel(grade_material(designation))


def find(path: tuple[DecisionStep, ...], question_start: str) -> DecisionStep:
    matches = [step for step in path if step.question.startswith(question_start)]
    assert len(matches) == 1, [step.question for step in path]
    return matches[0]


def test_a_step_needs_text_and_prefixes_cleanly() -> None:
    step = DecisionStep("Q?", "A", "B.1", code("B.1"))
    assert step.source.kind is SourceKind.CODE
    assert prefixed((step,), "In compression")[0].question == "In compression: Q?"
    with pytest.raises(ValueError, match="answer"):
        DecisionStep("Q?", " ", "B.1", code("B.1"))


# --- tension ----------------------------------------------------------------------------------


def tension(designation: str) -> services.TensionForm:
    return services.TensionForm(area=1000.0, section_type=SectionType.I_SECTION, gamma_m0=1.1)


def test_tension_fixed_limit_15_governs_for_austenitic() -> None:
    path = services.run_tension(model("1.4307"), tension("1.4307")).decision_path
    assert [s.clause for s in path] == ["B.6.1(1)", "B.6.1(1), B.14"]
    step = find(path, "Which strain limit governs: 15 or C₁ε_u/ε_y?")
    assert "C₁ε_u/ε_y = 55.2" in step.question
    assert step.answer.startswith("The fixed limit 15")
    assert "No: the CSM tension rule" in find(path, "Does the section have holes?").answer


def test_tension_material_ductility_governs_for_the_duplex() -> None:
    result = services.run_tension(model("1.4462"), tension("1.4462"))
    step = find(result.decision_path, "Which strain limit governs")
    assert step.answer.startswith("The material ductility C₁ε_u/ε_y")
    assert result.strain_ratio < 15  # the engine's own choice: the path says what it chose


# --- compression: B.15 and B.16 ---------------------------------------------------------------


def compression(geometry: services.GeometryForm) -> services.CompressionForm:
    return services.CompressionForm(services.DeformationForm(geometry, OMEGA, NU), 2800.0, 1.1)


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


def test_compression_b16_for_a_stocky_section() -> None:
    out = services.run_compression(model("1.4301"), compression(i_geometry(4.0, 0.43)))
    path = out.result.decision_path
    assert out.result.formula.value == "B.16"
    stocky = find(path, "Is the section stocky or slender?")
    assert "λ_p,cs = 0.484" in stocky.question and stocky.answer.startswith("Stocky")
    assert stocky.clause == "B.5.1, B.6"
    step = find(path, "Does the section yield before it buckles?")
    assert "ε_csm/ε_y = 3.41" in step.question
    assert step.answer.startswith("Yes (1 or more)") and step.clause == "B.6.2(1), B.16"


def test_compression_b15_for_a_slender_plate() -> None:
    out = services.run_compression(model("1.4307"), compression(plate(250, 3, 8.0)))
    path = out.result.decision_path
    assert out.result.formula.value == "B.15"
    slender = find(path, "Is the section stocky or slender?")
    assert slender.answer.startswith("Slender (0.68 < λ_p,cs ≤ 1.6)")
    step = find(path, "Does the section yield before it buckles?")
    assert step.answer.startswith("No (below 1)") and step.clause == "B.6.2(1), B.15"


def test_a_capped_stocky_section_says_the_cap_held_it() -> None:
    # λ_p,cs = 0.215: the base curve gives far above Ω = 15, so the cap holds it
    out = service_run(i_geometry(23.9, 0.43), designation="1.4301")
    step = find(out.result.decision_path, "Is the section stocky or slender?")
    assert "held to the cap 15 (Ω)" in step.answer


# --- bending: B.19/B.20, B.6.3.2/B.6.3.3, B.18 ------------------------------------------------


def test_bending_b20_for_a_stocky_symmetric_section_braced_against_twisting() -> None:
    out = service_run(i_geometry(23.9, 0.43), designation="1.4301", lambda_lt=0.15)
    path = out.result.decision_path
    assert out.result.formula.value == "B.20"
    sym = find(path, "Is the bending axis an axis of symmetry")
    assert sym.answer.startswith("Yes") and sym.clause == "B.6.3.2"
    lt = find(path, "Is the beam braced against twisting? λ_LT = 0.15")
    assert lt.answer.startswith("Yes: λ_LT ≤ 0.2") and lt.clause == "B.6.3.1(1)"
    last = find(path, "Slender or stocky?")
    assert "ε_csm/ε_y = 15" in last.question
    assert last.answer.startswith("Stocky (1 or more)") and last.clause == "B.20"
    assert not any("Is the CSM moment above" in s.question for s in path)


def test_bending_b19_for_a_slender_plate() -> None:
    out = service_run(plate(250, 3, 8.0), designation="1.4307")
    path = out.result.decision_path
    assert out.result.formula.value == "B.19"
    last = find(path, "Slender or stocky?")
    assert last.answer.startswith("Slender (below 1)") and last.clause == "B.19"


def test_bending_b18_range_says_the_gain_is_reduced() -> None:
    out = service_run(i_geometry(23.9, 0.43), designation="1.4301", lambda_lt=0.3, m_c_rd=40e6)
    path = out.result.decision_path
    lt = find(path, "Is the beam braced against twisting? λ_LT = 0.3")
    assert lt.answer.startswith("Partly: 0.2 < λ_LT ≤ 0.4, so the gain is reduced")
    assert lt.clause == "B.6.3.1(2), B.18"
    assert find(path, "Is the CSM moment above the ordinary resistance?").clause == (
        "B.6.3.1(2), B.18"
    )


def test_bending_b18_boundaries_follow_the_engine() -> None:
    low = service_run(i_geometry(23.9, 0.43), designation="1.4301", lambda_lt=0.2)
    assert find(low.result.decision_path, "Is the beam braced").clause == "B.6.3.1(1)"
    high = service_run(i_geometry(23.9, 0.43), designation="1.4301", lambda_lt=0.4, m_c_rd=40e6)
    assert find(high.result.decision_path, "Is the beam braced").clause == "B.6.3.1(2), B.18"


def test_bending_about_an_axis_that_is_not_symmetric_goes_through_b633() -> None:
    # T-section, major axis: ε_csm/ε_y = 1.5, z_el = 60, z_pl = 50: ε_csm,t/ε_y = 2.25 (elastic),
    # recalculated at the midway axis 55 to 1.8333: tension governs, ε_csm,max/ε_y = 1.83 (B.20)
    result = bend(1.5, T_SECTION, MAJOR, h_over_b=1.0, neutral_axis=axes(60, 50))
    path = result.decision_path
    sym = find(path, "Is the bending axis an axis of symmetry")
    assert sym.answer.startswith("No") and sym.clause == "B.6.3.3"
    fibre = find(path, "Which fibre reaches the larger strain?")
    assert "compression ε_csm/ε_y = 1.5" in fibre.question
    assert fibre.answer.startswith("The tension fibre: ε_csm,max/ε_y = 1.83")
    recalculated = find(path, "Does the section go beyond yield at the elastic neutral axis?")
    assert recalculated.answer.startswith("Yes: the design neutral axis is found again (midway")
    last = find(path, "Slender or stocky?")
    assert last.question.startswith("Slender or stocky? ε_csm,max/ε_y = 1.83")
    assert last.clause == "B.20"


def test_b633_with_no_recalculation_and_the_compression_fibre_governing() -> None:
    # ε_csm/ε_y = 0.6, z_el = 40: ε_csm,t/ε_y = 0.4 < 0.6, so the compression fibre governs
    result = bend(
        0.6, SectionType.CHANNEL, BendingAxis.MINOR, h_over_b=1.5, neutral_axis=axes(40, 55)
    )
    path = result.decision_path
    assert find(path, "Which fibre").answer.startswith("The compression fibre")
    assert find(path, "Does the section go beyond yield").answer.startswith("No:")
    assert find(path, "Slender or stocky?").clause == "B.19"


def test_a_tube_is_symmetric_about_every_axis() -> None:
    result = bend(1.5, SectionType.CHS, None, h_over_b=None)
    sym = find(result.decision_path, "Is the bending axis an axis of symmetry")
    assert "a tube is symmetric about every axis" in sym.answer


# --- combined: B.21 to B.29 -------------------------------------------------------------------


def clauses(result) -> list[str]:  # type: ignore[no-untyped-def]
    return [step.clause for step in result.decision_path]


def test_combined_rhs_one_axis_routes() -> None:
    y = combine(300_000, m_y_ed=10e6)  # n_csm = 0.5, λ_p,cs = 0.4 ≤ 0.60
    assert y.formula.value == "B.21"
    one = find(y.decision_path, "Bending about one axis or two?")
    assert one.answer.startswith("One axis (y-y), B.21") and one.clause == "B.21"
    assert "B.21 to B.23" in find(y.decision_path, "Is the section stocky enough").clause
    z = combine(300_000, m_z_ed=5e6)
    assert find(z.decision_path, "Bending about one axis or two?").clause == "B.22"


def test_combined_rhs_two_axes_is_b23() -> None:
    both = combine(300_000, m_y_ed=10e6, m_z_ed=5e6)
    assert both.formula.value == "B.23"
    step = find(both.decision_path, "Bending about one axis or two?")
    assert step.answer.startswith("Two axes at once") and step.clause == "B.23"


def test_combined_slender_section_is_the_linear_b24() -> None:
    result = combine(300_000, m_y_ed=10e6, m_z_ed=5e6, lam=0.7)
    assert result.formula.value == "B.24"
    step = find(result.decision_path, "Is the section stocky enough")
    assert "λ_p,cs = 0.7 against 0.6" in step.question
    assert step.answer.startswith("No: the linear sum of B.24") and step.clause == "B.24"
    assert not any(s.question.startswith("Bending about one axis") for s in result.decision_path)


def test_combined_the_boundary_0_60_is_stocky() -> None:
    result = combine(300_000, m_y_ed=10e6, lam=0.6)
    assert find(result.decision_path, "Is the section stocky enough").answer.startswith("Yes")


def test_combined_without_a_moment_is_the_axial_check() -> None:
    result = combine(300_000)
    assert result.formula.value == "n_csm ≤ 1"
    assert clauses(result) == ["B.6.4.1", "B.6.2, B.15 and B.16"]
    assert "No: only the axial force" in result.decision_path[1].answer


def test_combined_axial_force_that_reaches_the_resistance_says_so() -> None:
    result = combine(600_000, m_y_ed=10e6)  # n_csm = 1
    step = find(result.decision_path, "Does the axial force alone reach N_csm,Rd?")
    assert "n_csm = 1" in step.question and step.answer.startswith("Yes: no moment can be carried")
    assert not result.satisfied


def test_combined_i_section_routes_b25_b26_b27_b23() -> None:
    assert combine_i(300_000, m_y_ed=10e6).formula.value == "B.25"
    y = combine_i(300_000, m_y_ed=10e6)
    assert find(y.decision_path, "Bending about one axis or two?").clause == "B.25"
    # z-z only: n_csm = 120 000 / 600 000 = 0.2 ≤ a = 0.2857 gives B.26; 0.5 > a gives B.27
    low = combine_i(120_000, m_z_ed=5e6)
    step = find(low.decision_path, "Is n_csm ≤ a?")
    assert "a = 0.286" in step.question and step.clause == "B.26"
    assert step.answer.startswith("Yes: B.26")
    high = combine_i(300_000, m_z_ed=5e6)
    assert find(high.decision_path, "Is n_csm ≤ a?").clause == "B.27"
    both = combine_i(300_000, m_y_ed=10e6, m_z_ed=5e6)
    assert find(both.decision_path, "Bending about one axis or two?").clause == "B.23"
    assert clauses(both)[0] == "B.6.4.2"


def test_combined_chs_routes_b28_and_b29() -> None:
    stocky = combine_chs(300_000, m_ed=10e6, lam=0.2)
    assert stocky.formula.value == "B.28"
    step = find(stocky.decision_path, "Is the tube stocky?")
    assert "λ_c,cs = 0.2 against 0.27" in step.question
    assert step.answer.startswith("Yes: B.28") and step.clause == "B.28"
    assert find(stocky.decision_path, "Does the axial force alone").answer.startswith("No")
    slender = combine_chs(300_000, m_ed=10e6, lam=0.4)
    assert slender.formula.value == "B.29"
    assert find(slender.decision_path, "Is the tube stocky?").clause == "B.29"
    assert clauses(slender)[0] == "B.6.4.3"
    edge = combine_chs(300_000, m_ed=10e6, lam=0.27)
    assert find(edge.decision_path, "Is the tube stocky?").clause == "B.28"


def test_combined_chs_that_reaches_n_csm_one_is_not_satisfied_under_b28() -> None:
    result = combine_chs(600_000, m_ed=10e6, lam=0.2)
    assert not result.satisfied
    assert find(result.decision_path, "Does the axial force alone").answer.startswith("Yes")


def test_the_service_path_joins_compression_bending_and_the_combined_rule() -> None:
    out = services.run_combined(model("1.4307"), combined_form(300_000, 10e6, 5e6))
    questions = [s.question for s in out.decision_path]
    assert questions[0].startswith("In compression: ")
    assert any(q.startswith("About y-y: ") for q in questions)
    assert any(q.startswith("About z-z: ") for q in questions)
    assert questions[-1].startswith("Bending about one axis or two?")
    assert out.decision_path[-len(out.result.decision_path) :] == out.result.decision_path


def test_every_step_names_a_source() -> None:
    out = services.run_combined(model(), combined_form(300_000, 10e6, 5e6))
    for step in out.decision_path:
        assert step.source.citation.startswith("EN 1993-1-4:2025")
