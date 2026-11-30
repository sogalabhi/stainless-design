"""7.4.3.5: CSM strain limits for the plastic zone method (Formulae 7.7 to 7.12).

Hand calculations use 1.4307 (austenitic): f_y = 210 N/mm², E = 200 000, ε_y = 0.00105,
n = 7 (Table 9.1), C₁ε_u/ε_y = 55.24 so the cap is Ω = 15 (the project parameter).
"""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from helpers import grade_material
from stainless_csm.api.main import create_app
from stainless_csm.core.enums import StainlessFamily
from stainless_csm.core.errors import InvalidMaterialError, InvalidSectionError, NotApplicableError
from stainless_csm.core.trace import source_of
from stainless_csm.csm.plastic_zone import (
    PLASTIC_HINGE_NOTE,
    AnalysisMethod,
    CSMPlasticZone,
    MaterialRoute,
    PlasticZoneInput,
    PlasticZoneResult,
    StrainElement,
    average_strain,
)
from stainless_csm.data.repository import strain_hardening_exponent_for
from stainless_csm.material_models.csm_bilinear import CSMBilinearModel

EPS_Y = 210 / 200_000  # 0.00105
MODEL = CSMBilinearModel(grade_material("1.4307"))
BIL = MaterialRoute.BILINEAR
RO = MaterialRoute.RAMBERG_OSGOOD


def run(
    lam: float, route: MaterialRoute = BIL, eps_ed: float | None = 0.002, **kw: Any
) -> PlasticZoneResult:
    data = PlasticZoneInput(MODEL, lam, kw.pop("omega", 15.0), route, eps_ed, **kw)
    return CSMPlasticZone(data).calculate()


def test_table_9_1() -> None:
    assert strain_hardening_exponent_for(StainlessFamily.FERRITIC) == 14
    assert strain_hardening_exponent_for(StainlessFamily.AUSTENITIC) == 7
    assert strain_hardening_exponent_for(StainlessFamily.DUPLEX) == 8


def test_bilinear_stocky_below_cap() -> None:
    # λ = 0.5: 0.5^3.6 = 0.082469, 0.25 / 0.082469 = 3.0313 (below Ω = 15)
    r = run(0.5)
    assert r.zone == "stocky"
    assert not r.capped
    assert r.strain_ratio == pytest.approx(3.0313, rel=1e-3)
    assert r.strain == pytest.approx(3.0313 * 0.00105, rel=1e-3)


def test_bilinear_stocky_capped_at_omega() -> None:
    # λ = 0.3: 0.3^3.6 = 0.013107, 0.25 / 0.013107 = 19.07 > 15, so the cap Ω = 15 governs
    r = run(0.3)
    assert r.capped
    assert r.strain_ratio == pytest.approx(15.0)


def test_cap_is_material_ductility_when_below_omega() -> None:
    # Ω = 100 > C₁ε_u/ε_y = 0.1 × 0.58 / 0.00105 = 55.24; λ = 0.2 gives 0.25/0.2^3.6 = 82.1
    r = run(0.2, omega=100.0)
    assert r.strain_ratio == pytest.approx(55.238, rel=1e-3)


def test_bilinear_slender_branch() -> None:
    # λ = 0.8: 0.8^1.05 = 0.79114; (1 − 0.222/0.79114) / 0.79114 = 0.71940 / 0.79114 = 0.9093
    r = run(0.8)
    assert r.zone == "slender"
    assert r.strain_ratio == pytest.approx(0.9093, rel=1e-3)
    assert r.upper_limit == 1.0


def test_slenderness_exactly_one_is_allowed_above_refused() -> None:
    # λ = 1: (1 − 0.222) / 1 = 0.778
    assert run(1.0).strain_ratio == pytest.approx(0.778)
    with pytest.raises(NotApplicableError, match=r"7\.4\.3\.5"):
        run(1.01)  # B.6 would allow up to 1.6, 7.4.3.5(3) stops at 1.0


def test_ramberg_osgood_stocky_adds_proof_strain_term() -> None:
    # λ = 0.5: 3.0313 + 0.002 / 0.00105 = 3.0313 + 1.9048 = 4.9361 (<= Ω = 15)
    r = run(0.5, RO, sigma=210.0)
    assert r.n == 7
    assert r.strain_ratio == pytest.approx(4.9361, rel=1e-3)


def test_ramberg_osgood_slender_uses_sigma_and_n() -> None:
    # λ = 0.8, σ = 189 = 0.9 f_y, n = 7: 0.9^7 = 0.478297; 0.002 × 0.478297 / 0.00105 = 0.91104
    # total = 0.9093 + 0.9110 = 1.8204
    r = run(0.8, RO, sigma=189.0)
    assert r.strain_ratio == pytest.approx(1.8204, rel=1e-3)


def test_ramberg_osgood_needs_sigma() -> None:
    with pytest.raises(InvalidMaterialError, match="σ"):
        run(0.5, RO)


def test_ramberg_osgood_cap_applies_to_stocky_total() -> None:
    # λ = 0.3: 19.07 + 1.90 > 15
    assert run(0.3, RO, sigma=210.0).strain_ratio == pytest.approx(15.0)


def test_strain_criterion_7_8() -> None:
    # ε_csm = 3.0313 × 0.00105 = 0.0031829; 0.002 / 0.0031829 = 0.6284 satisfied;
    # 0.005 / 0.0031829 = 1.5709 not satisfied
    ok = run(0.5, eps_ed=0.002).strain_check
    assert ok.ratio == pytest.approx(0.6284, rel=1e-3)
    assert ok.satisfied
    bad = run(0.5, eps_ed=0.005).strain_check
    assert bad.ratio == pytest.approx(1.5709, rel=1e-3)
    assert not bad.satisfied


def test_shear_not_checked_without_inputs() -> None:
    r = run(0.5)
    assert r.shear_check is None
    assert r.rho_csm is None
    assert any("7.10" in n and "not checked" in n for n in r.notes)


def test_shear_below_half_has_rho_csm_one() -> None:
    # V_Ed = 0.5 V_pl,Rd exactly: not above, ρ_csm = 1, so 7.10 equals 7.8
    r = run(0.5, v_ed=50_000.0, v_pl_rd=100_000.0)
    assert r.rho_csm == 1.0
    assert r.rho is None
    assert r.shear_check is not None
    assert r.shear_check.ratio == pytest.approx(r.strain_check.ratio)


def test_shear_above_half_reduces_the_strain_limit() -> None:
    # V_Ed / V_pl = 0.75: ρ = (2 × 0.75 − 1)² = 0.25; ρ_csm = 0.5 / 0.75 = 0.66667;
    # ratio = 0.002 / (0.66667 × 0.0031829) = 0.9426 (satisfied); at ε_Ed = 0.0025 it is 1.178
    r = run(0.5, v_ed=75_000.0, v_pl_rd=100_000.0)
    assert r.rho == pytest.approx(0.25)
    assert r.rho_csm == pytest.approx(2 / 3)
    assert r.shear_check is not None
    assert r.shear_check.ratio == pytest.approx(0.9426, rel=1e-3)
    assert r.shear_check.satisfied
    worse = run(0.5, eps_ed=0.0025, v_ed=75_000.0, v_pl_rd=100_000.0)
    assert worse.shear_check is not None
    assert worse.shear_check.ratio == pytest.approx(1.1783, rel=1e-3)
    assert not worse.shear_check.satisfied
    assert worse.strain_check.satisfied  # 7.8 alone would pass


def test_resistance_criterion_7_7() -> None:
    # F_Rd = 1100 / 1.1 = 1000; 900 / 1000 = 0.9 satisfied; 1100 / 1000 = 1.1 not satisfied
    ok = run(0.5, f_d=900.0, f_rk=1100.0, gamma_m1=1.1)
    assert ok.f_rd == pytest.approx(1000.0)
    assert ok.resistance_check is not None
    assert ok.resistance_check.ratio == pytest.approx(0.9)
    assert ok.resistance_check.satisfied
    bad = run(0.5, f_d=1100.0, f_rk=1100.0, gamma_m1=1.1)
    assert bad.resistance_check is not None
    assert not bad.resistance_check.satisfied


def test_resistance_not_checked_without_inputs() -> None:
    r = run(0.5)
    assert r.resistance_check is None
    assert r.f_rd is None
    assert any("7.7" in n and "not checked" in n for n in r.notes)


@pytest.mark.parametrize(
    "kw",
    [{"v_ed": 1.0}, {"v_pl_rd": 1.0}, {"f_d": 1.0}, {"f_d": 1.0, "f_rk": 2.0}, {"gamma_m1": 1.1}],
)
def test_partial_groups_refused(kw: dict[str, float]) -> None:
    with pytest.raises(InvalidSectionError):
        run(0.5, **kw)


def test_plastic_hinge_scope_note_and_criteria_note() -> None:
    r = run(0.5)
    assert PLASTIC_HINGE_NOTE in r.notes
    assert "7.4.3.2(5)" in PLASTIC_HINGE_NOTE


def test_trace_and_decision_path_cite_clauses() -> None:
    r = run(0.8, RO, sigma=189.0, v_ed=75_000.0, v_pl_rd=100_000.0)
    steps = {s.symbol: s for s in r.trace.steps}
    for symbol in (
        "n",
        "σ",
        "ε_csm/ε_y",
        "ε_csm",
        "ε_Ed/ε_csm",
        "ρ",
        "ρ_csm",
        "ε_Ed/(ρ_csm ε_csm)",
    ):
        assert symbol in steps
    questions = [d.question for d in r.decision_path]
    assert any("material model" in q for q in questions)
    assert any("0,5 V_pl,Rd" in q for q in questions)
    assert any("Ramberg-Osgood" in d.answer for d in r.decision_path)


# --- 7.4.3.3(4), 7.4.3.4(3): E = 191 000 N/mm² for methods M4 and M5 ----------------------------

M4, M5, OTHER = AnalysisMethod.M4, AnalysisMethod.M5, AnalysisMethod.OTHER


def run_with_e(e: float, route: MaterialRoute = BIL, **kw: Any) -> PlasticZoneResult:
    model = CSMBilinearModel(grade_material("1.4307", e))
    kw.setdefault("sigma", 200.0)
    data = PlasticZoneInput(model, 0.5, 15.0, route, 0.002, **kw)
    return CSMPlasticZone(data).calculate()


@pytest.mark.parametrize("method", [M4, M5])
def test_m4_and_m5_warn_when_e_is_not_191_000(method: AnalysisMethod) -> None:
    r = run_with_e(200_000.0, analysis_method=method)
    assert len(r.warnings) == 1
    warning = r.warnings[0]
    assert "7.4.3.3(4)" in warning and "191 000 N/mm²" in warning and "fifth percentile" in warning
    assert f"Your method is {method.value}" in warning and "your E is 200000" in warning
    assert "Nothing was replaced" in warning
    # no silent substitution: ε_y = 210 / 200000 stays the one in use
    assert r.strain == pytest.approx(3.0313 * 210 / 200_000, rel=1e-3)


def test_the_ramberg_osgood_route_cites_7_4_3_4_3() -> None:
    r = run_with_e(200_000.0, RO, analysis_method=M4)
    assert "7.4.3.4(3)" in r.warnings[0] and "7.4.3.3(4)" not in r.warnings[0]


def test_m4_with_191_000_is_a_note_not_a_warning() -> None:
    r = run_with_e(191_000.0, analysis_method=M5)
    assert r.warnings == ()
    assert any("as required" in n and "191 000" in n for n in r.notes)
    # ε_y = 210 / 191000 = 0.0010995; ε_csm = 3.0313 × 0.0010995
    assert r.strain == pytest.approx(3.0313 * 210 / 191_000, rel=1e-3)


def test_another_method_takes_e_from_5_1_5_and_no_method_is_a_note() -> None:
    other = run_with_e(200_000.0, analysis_method=OTHER)
    assert other.warnings == () and any("5.1.5" in n for n in other.notes)
    unknown = run_with_e(200_000.0)
    assert unknown.warnings == ()
    assert any("was not given" in n and "M4 or M5" in n for n in unknown.notes)
    assert any(
        "Does the analysis follow method M4 or M5" in d.question for d in other.decision_path
    )


# --- 7.4.3.5(4), (5): ε_Ed averaged over L_b,cs ------------------------------------------------

# Five elements of 50 mm, maximum strains 0.0010, 0.0030, 0.0040, 0.0020, 0.0010 (typed).
# L_b,cs = 100 mm holds two elements; the windows (neighbours that fit and cannot take another):
#   {1,2} mean 0.0020; {2,3} mean 0.0035; {3,4} mean 0.0030; {4,5} mean 0.0015
# so ε_Ed = 0.0035, in the span 50 to 150 (the single peak 0.0040 is not the strain used).
# L_b,cs = 150 mm holds three: {1,2,3} 0.0026667; {2,3,4} 0.0030; {3,4,5} 0.0023333: ε_Ed = 0.0030.
STRAINS = (0.0010, 0.0030, 0.0040, 0.0020, 0.0010)
ELEMENTS = tuple(StrainElement(50.0 * i, 50.0 * (i + 1), s) for i, s in enumerate(STRAINS))


def test_average_over_two_elements() -> None:
    a = average_strain(100.0, ELEMENTS)
    assert a.value == pytest.approx(0.0035)
    assert (a.count, a.window_start, a.window_end, a.peak) == (2, 50.0, 150.0, 0.0040)


def test_average_over_three_elements() -> None:
    a = average_strain(150.0, ELEMENTS)
    assert a.value == pytest.approx(0.0030)
    assert (a.count, a.window_start, a.window_end) == (3, 50.0, 200.0)


def test_one_element_per_window_is_the_peak_and_order_does_not_matter() -> None:
    assert average_strain(50.0, ELEMENTS).value == pytest.approx(0.0040)
    assert average_strain(100.0, tuple(reversed(ELEMENTS))).value == pytest.approx(0.0035)
    # L_b,cs longer than the member: all elements, mean (0.001 + 0.003 + 0.004 + 0.002 + 0.001) / 5
    assert average_strain(1000.0, ELEMENTS).value == pytest.approx(0.0022)


def test_the_service_averages_and_the_result_uses_it() -> None:
    # λ = 0.5: ε_csm = 3.0313 × 0.00105 = 0.0031829; ε_Ed = 0.0035 → 0.0035 / 0.0031829 = 1.0996
    r = run(0.5, eps_ed=None, l_b_cs=100.0, elements=ELEMENTS)
    assert r.eps_ed == pytest.approx(0.0035)
    assert r.averaged is not None and r.averaged.count == 2
    assert r.strain_check.ratio == pytest.approx(1.0996, rel=1e-3)
    assert not r.strain_check.satisfied
    steps = {s.symbol: s for s in r.trace}
    assert source_of(steps["L_b,cs"]).kind.value == "input"
    assert "[10]" in source_of(steps["L_b,cs"]).citation
    assert "7.4.3.5(4)" in source_of(steps["ε_Ed"]).citation
    assert any("outside this program" in n for n in r.notes)
    assert r.averaged.peak == 0.0040


@pytest.mark.parametrize(
    "kwargs",
    [
        {"eps_ed": 0.002, "l_b_cs": 100.0, "elements": ELEMENTS},  # both
        {"eps_ed": None},  # neither
        {"eps_ed": None, "l_b_cs": 100.0},  # no elements
        {"eps_ed": None, "elements": ELEMENTS},  # no L_b,cs
        {"eps_ed": None, "l_b_cs": 40.0, "elements": ELEMENTS},  # elements longer than L_b,cs
        {"eps_ed": None, "l_b_cs": 100.0, "elements": (StrainElement(0, 50, -0.1),)},
        {"eps_ed": None, "l_b_cs": 100.0, "elements": (StrainElement(0, 60, 0.1),) * 2},
    ],
)
def test_bad_averaging_inputs_are_refused(kwargs: dict[str, Any]) -> None:
    with pytest.raises(InvalidSectionError):
        run(0.5, **kwargs)


# --- API ------------------------------------------------------------------------------------

client = TestClient(create_app())
URL = "/api/v1/plastic-zone-strain-limits"
I_TEMPLATE = {
    "kind": "template",
    "shape": "I-section",
    "fabrication": "rolled",
    "h": 200,
    "b": 100,
    "t_w": 5.6,
    "t_f": 8.5,
    "r": 12,
    "k_sigma": {"web": 4.0, "flange": 0.43},
}


def body(**changes: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "material": {"designation": "1.4307", "elastic_modulus": 200_000},
        "geometry": I_TEMPLATE,
        "section_type": "I-section",
        "material_model": "bilinear",
        "omega": 15,
        "poisson_ratio": 0.3,
        "eps_ed": 0.002,
    }
    return {**base, **changes}


def test_api_i_section_bilinear() -> None:
    # B.5 gives λ_p,cs = 0.4839 (web, c_w = 159): 0.25 / 0.4839^3.6 = 3.411
    r = client.post(URL, json=body())
    assert r.status_code == 200
    out = r.json()
    assert out["slenderness"]["value"] == pytest.approx(0.4839, rel=1e-3)
    assert out["strain_ratio"] == pytest.approx(3.411, rel=1e-3)
    assert out["strain_check"]["clause"] == "7.8"
    assert out["strain_check"]["ratio"] == pytest.approx(0.002 / (3.411 * 0.00105), rel=2e-3)
    assert out["strain_check"]["satisfied"] is True
    assert out["shear_check"] is None
    assert out["resistance_check"] is None
    assert out["n"] is None
    assert PLASTIC_HINGE_NOTE in out["notes"]
    assert out["decision_path"]


def test_api_checks_with_all_groups() -> None:
    r = client.post(
        URL, json=body(v_ed=75_000, v_pl_rd=100_000, f_d=900, f_rk=1100, gamma_m1=1.1)
    ).json()
    assert r["rho"] == pytest.approx(0.25)
    assert r["rho_csm"] == pytest.approx(2 / 3)
    assert r["shear_check"]["clause"] == "7.10"
    assert r["resistance_check"]["ratio"] == pytest.approx(0.9)


def test_api_ramberg_osgood_rhs() -> None:
    geometry = {
        "kind": "template",
        "shape": "rectangular hollow section",
        "h": 100,
        "b": 50,
        "t": 4,
        "k_sigma": {"web": 4.0, "flange": 4.0},
    }
    r = client.post(
        URL,
        json=body(
            geometry=geometry,
            section_type="rectangular hollow section",
            material_model="ramberg_osgood",
            sigma=200,
        ),
    )
    assert r.status_code == 200
    out = r.json()
    assert out["n"] == 7
    assert out["material_model"] == "ramberg_osgood"


def test_api_ramberg_osgood_without_sigma_is_422() -> None:
    r = client.post(URL, json=body(material_model="ramberg_osgood"))
    assert r.status_code == 422
    assert r.json()["error_type"] == "InvalidMaterialError"


def test_api_too_slender_is_422_with_reason() -> None:
    # σ_cr,cs = 150: λ = √(210/150) = 1.183 > 1.0
    geometry = {"kind": "sigma_cr", "sigma_cr_cs": 150, "family": "flat_plates"}
    r = client.post(URL, json=body(geometry=geometry))
    assert r.status_code == 422
    assert r.json()["error_type"] == "NotApplicableError"
    assert "1" in r.json()["detail"] and "7.4.3.5" in r.json()["detail"]


def test_api_other_sections_are_refused() -> None:
    channel = {**I_TEMPLATE, "shape": "channel"}
    r = client.post(URL, json=body(geometry=channel, section_type="channel"))
    assert r.status_code == 422
    assert r.json()["error_type"] == "NotApplicableError"
    assert "7.4.3.5(1)" in r.json()["detail"]
    chs = {"kind": "chs", "d": 100, "t": 3}
    r = client.post(URL, json=body(geometry=chs, section_type="circular hollow section"))
    assert r.json()["error_type"] == "NotApplicableError"


def test_api_partial_shear_group_is_422() -> None:
    r = client.post(URL, json=body(v_ed=1000))
    assert r.status_code == 422
    assert r.json()["error_type"] == "InvalidSectionError"


def test_api_m4_with_e_200_000_warns_and_changes_nothing() -> None:
    plain = client.post(URL, json=body()).json()
    r = client.post(URL, json=body(analysis_method="M4")).json()
    assert len(r["warnings"]) == 1 and "191 000" in r["warnings"][0]
    assert r["strain"] == plain["strain"] and r["warnings"] != plain["warnings"]
    assert plain["warnings"] == []
    ok = client.post(
        URL,
        json=body(
            material={"designation": "1.4307", "elastic_modulus": 191_000}, analysis_method="M5"
        ),
    ).json()
    assert ok["warnings"] == []


def test_api_averages_eps_ed_over_l_b_cs() -> None:
    elements = [{"start": 50 * i, "end": 50 * (i + 1), "strain": s} for i, s in enumerate(STRAINS)]
    r = client.post(URL, json=body(eps_ed=None, l_b_cs=100, strain_elements=elements)).json()
    assert r["eps_ed"] == pytest.approx(0.0035)
    assert r["averaging"] == {"count": 2, "window_start": 50, "window_end": 150, "peak": 0.004}
    assert r["strain_check"]["ratio"] == pytest.approx(0.0035 / r["strain"])
    typed = client.post(URL, json=body()).json()
    assert typed["averaging"] is None and typed["eps_ed"] == 0.002


def test_api_eps_ed_and_averaging_together_are_422() -> None:
    elements = [{"start": 0, "end": 50, "strain": 0.001}]
    r = client.post(URL, json=body(l_b_cs=100, strain_elements=elements))
    assert r.status_code == 422 and r.json()["error_type"] == "InvalidSectionError"
    r = client.post(URL, json=body(eps_ed=None))
    assert r.status_code == 422
