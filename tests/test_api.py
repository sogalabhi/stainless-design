import json
import math

import pytest
from fastapi.testclient import TestClient

from stainless_csm import services
from stainless_csm.api.main import create_app
from stainless_csm.core.enums import SectionType
from stainless_csm.data.repository import GradeRepository
from stainless_csm.material_models.csm_bilinear import CSMBilinearModel
from stainless_csm.sections.properties import PrincipalBending

client = TestClient(create_app())
V1 = "/api/v1"


E = 200_000
GAMMA_M0 = 1.10
NU = 0.3
OMEGA = 15


def material(designation: str = "1.4307") -> dict[str, object]:
    return {"designation": designation, "elastic_modulus": E}


def tension_body(designation: str = "1.4307", **tension: object) -> dict[str, object]:
    return {
        "material": material(designation),
        "tension": {"area": 1000, "section_type": "I-section", "gamma_m0": GAMMA_M0, **tension},
    }


def test_health() -> None:
    assert client.get(f"{V1}/health").json() == {"status": "ok"}


def test_grades_lists_table_5_1() -> None:
    grades = client.get(f"{V1}/grades").json()
    assert len(grades) == 15
    g = next(x for x in grades if x["designation"] == "1.4307")
    assert (g["family"], g["fy"], g["fu"], g["corrosion_class"]) == ("austenitic", 210, 500, "II")
    assert g["label"] == "1.4307 · austenitic · 210/500"


def test_coefficients_are_table_b1() -> None:
    rows = {r["family"]: r for r in client.get(f"{V1}/csm-coefficients").json()}
    assert (rows["ferritic"]["c1"], rows["ferritic"]["c2"], rows["ferritic"]["c3"]) == (
        0.4,
        0.45,
        0.6,
    )


def test_material_model_hand_checked_values() -> None:
    r = client.post(f"{V1}/material-model", json={"material": material()})
    assert r.status_code == 200
    body = r.json()
    values = body["values"]
    assert values["yield_strain"] == pytest.approx(0.00105)
    assert values["ultimate_strain"] == pytest.approx(0.58)
    assert values["strain_hardening_modulus"] == pytest.approx(3160.8, rel=1e-3)
    assert body["material"]["source"] == "Table 5.1 – 1.4307"
    assert [row["selected"] for row in body["coefficients"]] == [True, False, False]
    assert body["trace"][0]["symbol"] == "E"
    assert body["trace"][0]["clause"] == "input"
    assert body["trace"][0]["latex"].startswith("E = 200000")
    assert all(step["latex"] for step in body["trace"])
    assert "15 will govern" in body["hint"]


def test_material_model_returns_a_plotly_figure_in_both_views() -> None:
    for view, word in (("schematic", "not to scale"), ("true_scale", "true scale")):
        body = client.post(
            f"{V1}/material-model", json={"material": material(), "graph_view": view}
        ).json()
        fig = body["figure"]
        assert word in fig["layout"]["xaxis"]["title"]["text"]
        assert any(t.get("name") == "CSM bilinear (B.4)" for t in fig["data"])


@pytest.mark.parametrize(
    ("designation", "f_csm_t", "n_rd", "governing"),
    [
        ("1.4307", 256.5, 233_150, "fixed_limit_15"),
        ("1.4003", 279.5, 254_060, "fixed_limit_15"),
        ("1.4462", 571.4, 519_470, "material_ductility"),
    ],
)
def test_tension_hand_checked_values(
    designation: str, f_csm_t: float, n_rd: float, governing: str
) -> None:
    r = client.post(f"{V1}/tension", json=tension_body(designation))
    assert r.status_code == 200
    body = r.json()
    assert body["design_stress"] == pytest.approx(f_csm_t, rel=1e-3)
    assert body["resistance"] == pytest.approx(n_rd, rel=1e-3)
    assert body["governing"] == governing
    assert "utilisation" not in body
    assert "verdict" not in body


def test_tension_returns_resistances_and_figures_only() -> None:
    body = client.post(f"{V1}/tension", json=tension_body()).json()
    assert set(body) >= {"resistance", "design_stress", "trace", "figure"}
    assert not {"utilisation", "passes", "verdict", "classic_resistance", "gain"} & set(body)
    names = [t.get("name") for t in body["figure"]["data"]]
    assert "Extra strength used in tension" in names
    assert not any("design_force" in str(step) for step in body["trace"])


def test_holes_are_a_clear_422() -> None:
    r = client.post(f"{V1}/tension", json=tension_body(has_holes=True))
    assert r.status_code == 422
    assert r.json()["error_type"] == "NotApplicableError"
    assert "B.6.1" in r.json()["detail"]


def test_domain_errors_become_422_with_a_message() -> None:
    body = {"material": {"family": "austenitic", "fy": 500, "fu": 400, "elastic_modulus": E}}
    r = client.post(f"{V1}/material-model", json=body)
    assert r.status_code == 422
    assert r.json()["error_type"] == "InvalidMaterialError"
    assert "Ultimate strength" in r.json()["detail"]

    r = client.post(f"{V1}/tension", json=tension_body(area=0))
    assert r.status_code == 422
    assert "Area" in r.json()["detail"]


def test_incomplete_custom_material_is_rejected() -> None:
    r = client.post(f"{V1}/material-model", json={"material": {"fy": 210}})
    assert r.status_code == 422


def test_unknown_grade_is_a_422_listing_alternatives() -> None:
    r = client.post(f"{V1}/material-model", json={"material": material("9.9999")})
    assert r.status_code == 422
    assert "1.4307" in r.json()["detail"]


def test_custom_material_works() -> None:
    body = {
        "material": {
            "family": "duplex",
            "fy": 450,
            "fu": 650,
            "elastic_modulus": E,
            "enhanced": True,
        }
    }
    r = client.post(f"{V1}/material-model", json=body)
    assert r.json()["material"]["source"] == "user-enhanced (cold-formed)"


def test_no_emoji_in_responses() -> None:
    from test_no_emoji import EMOJI

    body = client.post(f"{V1}/tension", json=tension_body()).text
    assert not EMOJI.search(body)


@pytest.mark.parametrize("designation", GradeRepository.load_default().designations())
def test_contract_api_equals_service_for_every_grade(designation: str) -> None:
    """The web numbers must be exactly the engine numbers."""
    api = client.post(f"{V1}/tension", json=tension_body(designation)).json()

    model = CSMBilinearModel(services.build_material(services.MaterialForm(designation, E)))
    result = services.run_tension(
        model, services.TensionForm(1000.0, SectionType.I_SECTION, GAMMA_M0)
    )
    assert api["design_stress"] == result.design_stress
    assert api["resistance"] == result.resistance
    assert [step["symbol"] for step in api["trace"]] == [s.symbol for s in result.trace]


def test_openapi_spec_documents_every_endpoint() -> None:
    paths = client.get("/openapi.json").json()["paths"]
    assert set(paths) == {
        f"{V1}/health",
        f"{V1}/grades",
        f"{V1}/csm-coefficients",
        f"{V1}/material-model",
        f"{V1}/tension",
        f"{V1}/compression",
        f"{V1}/bending",
        f"{V1}/plastic-zone-strain-limits",
        f"{V1}/deflection",
        f"{V1}/combined",
        f"{V1}/deformation-capacity",
        f"{V1}/section-comparison",
        f"{V1}/section-properties",
        f"{V1}/section-properties/custom",
        f"{V1}/symbols",
        f"{V1}/input-help",
        f"{V1}/member-types",
        f"{V1}/summary",
    }
    json.dumps(client.get("/openapi.json").json())


# --- B.5 ---------------------------------------------------------------------------------


def deformation_body(designation: str = "1.4307", **geometry: object) -> dict[str, object]:
    return {
        "material": material(designation),
        "geometry": geometry,
        "omega": OMEGA,
        "poisson_ratio": NU,
    }


def plate_input(label: str = "web", width: float = 100, thickness: float = 5, k: float = 4.0):  # type: ignore[no-untyped-def]
    return {"label": label, "width": width, "thickness": thickness, "k_sigma": k}


def test_deformation_capacity_for_a_single_plate() -> None:
    body = deformation_body(kind="plates", plates=[plate_input()])
    r = client.post(f"{V1}/deformation-capacity", json=body)
    assert r.status_code == 200
    out = r.json()
    assert out["family"] == "flat_plates"
    assert out["slenderness"]["sigma_cr_cs"] == pytest.approx(1807.6, rel=1e-3)
    assert out["slenderness"]["value"] == pytest.approx(0.3408, rel=1e-3)
    limit = out["strain_limit"]
    assert limit["zone"] == "stocky"
    assert limit["strain_ratio"] == pytest.approx(12.03, rel=1e-2)
    assert limit["cap"] == 15.0
    assert limit["cap_source"] == "omega"
    assert (limit["switch"], limit["upper"]) == (0.68, 1.6)
    assert out["slenderness"]["plates"][0]["governing"] is True
    assert out["slenderness"]["plates"][0]["k_sigma"] == 4.0
    assert out["figure"]["layout"]["xaxis"]["title"]["text"].startswith("relative cross-section")
    assert any("your input" in note for note in out["notes"])


def test_the_users_k_sigma_and_nu_reach_the_calculation() -> None:
    base = client.post(
        f"{V1}/deformation-capacity", json=deformation_body(kind="plates", plates=[plate_input()])
    ).json()
    double_k = client.post(
        f"{V1}/deformation-capacity",
        json=deformation_body(kind="plates", plates=[plate_input(k=8.0)]),
    ).json()
    assert double_k["slenderness"]["sigma_cr_cs"] == pytest.approx(
        2 * base["slenderness"]["sigma_cr_cs"]
    )
    other_nu = deformation_body(kind="plates", plates=[plate_input()])
    other_nu["poisson_ratio"] = 0.2
    changed = client.post(f"{V1}/deformation-capacity", json=other_nu).json()
    assert changed["slenderness"]["sigma_cr_cs"] != base["slenderness"]["sigma_cr_cs"]


def test_deformation_capacity_chs() -> None:
    chs = client.post(f"{V1}/deformation-capacity", json=deformation_body(kind="chs", d=100, t=3))
    assert chs.json()["family"] == "circular_hollow"
    assert chs.json()["strain_limit"]["zone"] == "stocky"


def test_deformation_capacity_not_allowed_is_a_200_with_a_clear_message() -> None:
    body = deformation_body(kind="plates", plates=[plate_input("thin", 400, 2)])
    out = client.post(f"{V1}/deformation-capacity", json=body).json()
    limit = out["strain_limit"]
    assert limit["zone"] == "not_allowed"
    assert limit["allowed"] is False
    assert limit["strain_ratio"] is None
    assert "too slender" in limit["message"]
    assert out["figure"]["layout"]["shapes"]  # the chart still shows where the section falls


def test_deformation_capacity_direct_sigma_cr_and_omega() -> None:
    body = deformation_body(kind="sigma_cr", sigma_cr_cs=840, family="flat_plates")
    body["omega"] = 10
    out = client.post(f"{V1}/deformation-capacity", json=body).json()
    assert out["slenderness"]["value"] == pytest.approx(0.5)
    assert out["strain_limit"]["zone"] == "stocky"
    assert out["strain_limit"]["cap"] == 10.0


def test_deformation_capacity_duplex_cap_is_material_ductility() -> None:
    body = deformation_body("1.4462", kind="chs", d=100, t=20)
    limit = client.post(f"{V1}/deformation-capacity", json=body).json()["strain_limit"]
    assert limit["cap_source"] == "material_ductility"
    assert limit["cap"] == pytest.approx(13.68, abs=0.01)


def test_deformation_capacity_errors_are_clear_422s() -> None:
    missing = client.post(f"{V1}/deformation-capacity", json=deformation_body(kind="chs", d=100))
    assert missing.status_code == 422
    assert missing.json()["error_type"] == "InvalidSectionError"
    assert "t" in missing.json()["detail"]
    empty = client.post(f"{V1}/deformation-capacity", json=deformation_body(kind="plates"))
    assert empty.status_code == 422
    assert "at least one" in empty.json()["detail"]
    bad_nu = deformation_body(kind="chs", d=100, t=3)
    bad_nu["poisson_ratio"] = 0.7
    assert client.post(f"{V1}/deformation-capacity", json=bad_nu).status_code == 422


def test_deformation_capacity_contract_equals_service() -> None:
    plates = (services.PlateForm("web", 138, 4, 4.0), services.PlateForm("flange", 88, 4, 4.0))
    form = services.DeformationForm(
        services.GeometryForm(kind=services.GeometryKind.PLATES, plates=plates), OMEGA, NU
    )
    model = CSMBilinearModel(services.build_material(services.MaterialForm("1.4404", E)))
    result = services.run_deformation_capacity(model, form)
    api = client.post(
        f"{V1}/deformation-capacity",
        json=deformation_body(
            "1.4404",
            kind="plates",
            plates=[plate_input("web", 138, 4), plate_input("flange", 88, 4)],
        ),
    ).json()
    assert api["slenderness"]["value"] == result.slenderness.slenderness
    assert api["strain_limit"]["strain_ratio"] == result.capacity.strain_ratio
    assert [step["symbol"] for step in api["trace"]] == [s.symbol for s in result.trace]
    assert all(step["latex"] for step in api["trace"])


# --- B.6.2 -------------------------------------------------------------------------------


def compression_body(designation: str = "1.4307", **changes: object) -> dict[str, object]:
    body: dict[str, object] = {
        **deformation_body(designation, kind="plates", plates=[plate_input()]),
        "area": 1000,
        "gamma_m0": GAMMA_M0,
    }
    return {**body, **changes}


def test_compression_stocky_plate_uses_b16() -> None:
    r = client.post(f"{V1}/compression", json=compression_body())
    assert r.status_code == 200
    out = r.json()
    assert out["formula"] == "b16"
    assert out["formula_label"] == "B.16"
    assert out["family"] == "flat_plates"
    assert out["slenderness"]["value"] == pytest.approx(0.3408, rel=1e-3)
    assert out["strain_ratio"] == pytest.approx(12.03, rel=1e-2)
    assert out["strain_limit"]["strain_ratio"] == out["strain_ratio"]
    assert out["design_stress"] == pytest.approx(246.6, rel=2e-3)
    assert out["resistance"] == pytest.approx(1000 * out["design_stress"] / GAMMA_M0)
    assert not {"utilisation", "passes", "verdict", "classic_resistance", "gain"} & set(out)


def test_compression_slender_plate_uses_b15_and_has_no_f_csm() -> None:
    body = compression_body(geometry={"kind": "plates", "plates": [plate_input("web", 250, 3)]})
    out = client.post(f"{V1}/compression", json=body).json()
    assert out["formula"] == "b15"
    assert out["design_stress"] is None
    assert out["resistance"] == pytest.approx(out["strain_ratio"] * 1000 * 210 / GAMMA_M0)
    assert any("B.17" in note and "not used" in note for note in out["notes"])


def test_compression_chs() -> None:
    body = compression_body(geometry={"kind": "chs", "d": 100, "t": 3})
    out = client.post(f"{V1}/compression", json=body).json()
    assert out["family"] == "circular_hollow"
    assert out["formula"] == "b16"


def test_compression_returns_both_charts_in_both_views() -> None:
    for view, word in (("schematic", "not to scale"), ("true_scale", "true scale")):
        out = client.post(f"{V1}/compression", json=compression_body(graph_view=view)).json()
        assert word in out["point_figure"]["layout"]["xaxis"]["title"]["text"]
        names = [t.get("name") for t in out["capacity_figure"]["data"]]
        assert "Your section" in names
        assert any("B.15" in str(n) for n in names) and any("B.16" in str(n) for n in names)
        assert any(t.get("name") == "CSM bilinear (B.4)" for t in out["point_figure"]["data"])


def test_compression_beyond_the_limit_is_a_clear_422() -> None:
    body = compression_body(geometry={"kind": "plates", "plates": [plate_input("thin", 400, 2)]})
    r = client.post(f"{V1}/compression", json=body)
    assert r.status_code == 422
    assert r.json()["error_type"] == "NotApplicableError"
    assert "too slender" in r.json()["detail"]
    assert "1.6" in r.json()["detail"]


def test_compression_bad_inputs_are_422s() -> None:
    r = client.post(f"{V1}/compression", json=compression_body(area=0))
    assert r.status_code == 422
    assert "Area" in r.json()["detail"]
    r = client.post(f"{V1}/compression", json=compression_body(gamma_m0=0))
    assert r.status_code == 422
    assert "γM0" in r.json()["detail"]
    r = client.post(
        f"{V1}/compression",
        json=compression_body(geometry={"kind": "chs", "d": 100}),
    )
    assert r.status_code == 422
    assert r.json()["error_type"] == "InvalidSectionError"


def test_compression_inputs_from_outside_annex_b_are_required() -> None:
    for name in ("area", "gamma_m0", "omega"):
        body = compression_body()
        del body[name]
        response = client.post(f"{V1}/compression", json=body)
        assert response.status_code == 422, name
        assert name in response.text


def test_compression_has_no_holes_input() -> None:
    schema = client.get("/openapi.json").json()["components"]["schemas"]["CompressionRequest"]
    assert "has_holes" not in schema["properties"]


def test_compression_contract_equals_service() -> None:
    plates = (services.PlateForm("web", 138, 4, 4.0), services.PlateForm("flange", 88, 4, 4.0))
    form = services.CompressionForm(
        services.DeformationForm(
            services.GeometryForm(kind=services.GeometryKind.PLATES, plates=plates), OMEGA, NU
        ),
        1234.5,
        GAMMA_M0,
    )
    model = CSMBilinearModel(services.build_material(services.MaterialForm("1.4404", E)))
    outcome = services.run_compression(model, form)
    body = compression_body(
        "1.4404",
        geometry={
            "kind": "plates",
            "plates": [plate_input("web", 138, 4), plate_input("flange", 88, 4)],
        },
        area=1234.5,
    )
    api = client.post(f"{V1}/compression", json=body).json()
    assert api["resistance"] == outcome.result.resistance
    assert api["design_stress"] == outcome.result.design_stress
    assert api["strain_ratio"] == outcome.result.strain_ratio
    assert api["formula_label"] == outcome.result.formula.value
    assert api["slenderness"]["value"] == outcome.deformation.slenderness.slenderness
    assert [step["symbol"] for step in api["trace"]] == [s.symbol for s in outcome.trace]
    assert all(step["latex"] for step in api["trace"])


@pytest.mark.parametrize("designation", GradeRepository.load_default().designations())
def test_compression_contract_for_every_grade(designation: str) -> None:
    body = compression_body(designation, geometry={"kind": "chs", "d": 100, "t": 3})
    api = client.post(f"{V1}/compression", json=body).json()
    model = CSMBilinearModel(services.build_material(services.MaterialForm(designation, E)))
    form = services.CompressionForm(
        services.DeformationForm(
            services.GeometryForm(services.GeometryKind.CHS, d=100, t=3), OMEGA, NU
        ),
        1000.0,
        GAMMA_M0,
    )
    outcome = services.run_compression(model, form)
    assert api["resistance"] == outcome.result.resistance
    assert api["strain_ratio"] == outcome.result.strain_ratio
    assert api["design_stress"] == outcome.result.design_stress


def test_no_emoji_in_the_compression_response() -> None:
    from test_no_emoji import EMOJI

    assert not EMOJI.search(client.post(f"{V1}/compression", json=compression_body()).text)


# --- B.6.3.1(1), B.6.3.2: bending about an axis of symmetry -------------------------------


def bending_body(designation: str = "1.4307", **changes: object) -> dict[str, object]:
    """One plate 100 x 5, bending k_σ 8 (stocky: B.20), an I-section about its major axis."""
    body: dict[str, object] = {
        **deformation_body(designation, kind="plates", plates=[plate_input(k=8.0)]),
        "section_type": "I-section",
        "axis": "major",
        "w_el": 194_318,
        "w_pl": 220_640,
        "gamma_m0": GAMMA_M0,
        "lambda_lt": 0.15,
    }
    return {**body, **changes}


def test_bending_stocky_plate_uses_b20() -> None:
    r = client.post(f"{V1}/bending", json=bending_body())
    assert r.status_code == 200
    out = r.json()
    assert out["formula"] == "b20"
    assert out["formula_label"] == "B.20"
    assert out["alpha"] == 2.0
    assert out["strain_ratio"] >= 1
    assert out["resistance"] > out["elastic_moment"]
    assert out["elastic_moment"] == pytest.approx(194_318 * 210 / GAMMA_M0)
    assert out["plastic_moment"] == pytest.approx(220_640 * 210 / GAMMA_M0)
    assert [step["clause"] for step in out["trace"]][-1] == "B.6.3.2"


def test_bending_slender_plate_uses_b19() -> None:
    body = bending_body(geometry={"kind": "plates", "plates": [plate_input("web", 250, 3, 8.0)]})
    out = client.post(f"{V1}/bending", json=body).json()
    assert out["formula"] == "b19"
    assert out["strain_ratio"] < 1
    assert out["resistance"] == pytest.approx(out["strain_ratio"] * out["elastic_moment"])


def test_bending_reports_table_b2_with_the_used_row_marked() -> None:
    out = client.post(f"{V1}/bending", json=bending_body(axis="minor")).json()
    assert len(out["table_b2"]) == 13
    selected = [row for row in out["table_b2"] if row["selected"]]
    assert len(selected) == 1
    assert (selected[0]["section"], selected[0]["axis"], selected[0]["alpha"]) == (
        "I-section",
        "minor",
        1.2,
    )
    assert out["alpha"] == 1.2


def test_bending_returns_both_charts_in_kn_m() -> None:
    out = client.post(f"{V1}/bending", json=bending_body()).json()
    assert out["moment_figure"]["data"] and out["blocks_figure"]["data"]
    assert "kN m" in out["moment_figure"]["layout"]["yaxis"]["title"]["text"]


def test_bending_chs_needs_no_axis() -> None:
    body = bending_body(
        section_type="circular hollow section", geometry={"kind": "chs", "d": 100, "t": 3}
    )
    del body["axis"]
    out = client.post(f"{V1}/bending", json=body).json()
    assert out["alpha"] == 2.0
    assert out["family"] == "circular_hollow"


def test_bending_template_uses_the_bending_k_sigma() -> None:
    body = bending_body(
        "1.4301",
        geometry={**i_template(), "k_sigma": {"web": 23.9, "flange": 0.43}},
        w_el=194_300,
        w_pl=220_600,
    )
    compression = compression_body(
        "1.4301", geometry={**i_template(), "k_sigma": {"web": 4.0, "flange": 0.43}}
    )
    bending = client.post(f"{V1}/bending", json=body).json()
    comp = client.post(f"{V1}/compression", json=compression).json()
    assert bending["slenderness"]["plates"][0]["k_sigma"] == 23.9
    assert comp["slenderness"]["plates"][0]["k_sigma"] == 4.0
    assert bending["slenderness"]["plates"][0]["width"] == pytest.approx(159.0)


def test_bending_lambda_lt_above_0_4_is_refused_with_the_8_2_4_message() -> None:
    r = client.post(f"{V1}/bending", json=bending_body(lambda_lt=0.5))
    assert r.status_code == 422
    assert r.json()["error_type"] == "NotApplicableError"
    assert "B.6.3.1 does not apply; use 8.2.4" in r.json()["detail"]


NEUTRAL_AXIS = {"depth": 100, "elastic_axis": 60, "plastic_axis": 50, "method": "midway"}


def t_template(**changes: object) -> dict[str, object]:
    """A rolled T 100 x 100 x 10 x 10 with sharp corners: stocky (B.5.1 gives ε_csm/ε_y > 1)."""
    return {
        "kind": "template",
        "shape": "T-section",
        "fabrication": "rolled",
        "h": 100,
        "b": 100,
        "t_w": 10,
        "t_f": 10,
        "r": 0,
        "c_stem": 90,
        "k_sigma": {"flange": 0.43, "stem": 0.43},
        **changes,
    }


def t_body(**changes: object) -> dict[str, object]:
    base = bending_body(
        geometry=t_template(), section_type="T-section", axis="major", neutral_axis=NEUTRAL_AXIS
    )
    return {**base, **changes}


def test_bending_symmetric_response_has_no_b633_result() -> None:
    out = client.post(f"{V1}/bending", json=bending_body()).json()
    assert out["max_strain"] is None
    assert out["design_strain_ratio"] == out["strain_ratio"]


@pytest.mark.parametrize(
    "changes",
    [
        {"section_type": "channel", "axis": "minor"},
        {"section_type": "angle", "axis": "major"},
        {"section_type": "T-section", "axis": "major"},
    ],
)
def test_bending_b633_shapes_need_the_typed_neutral_axis(changes: dict[str, str | float]) -> None:
    r = client.post(f"{V1}/bending", json={**bending_body(), **changes})
    assert r.status_code == 422
    assert r.json()["error_type"] == "InvalidSectionError"
    assert "B.6.3.3" in r.json()["detail"] and "elastic neutral axis" in r.json()["detail"]


# W_el and W_pl from the section properties (audit G6, B.6.3.3(1)).
# The T-section 100 x 100 x 10 x 10 with sharp corners: A = 1000 + 900 = 1900 mm².
# y_c from the stem tip = (900 × 45 + 1000 × 95) / 1900 = 71.3158 mm.
# I_y = 100 × 10³/12 + 1000 × 23.6842² + 10 × 90³/12 + 900 × 26.3158² = 1 800 043.86 mm⁴.
# The stem tip is the farther fibre (71.3158 against 28.6842): W_el = I / 71.3158 = 25 240.47 mm³
# (the fibre that yields first); the flange fibre gives 62 753.82. The equal-area axis (950 mm² a
# side) lies 9.5 mm below the top: W_pl = 950 × 47.8684 = 45 475 mm³.
T_W_EL, T_W_EL_FLANGE, T_W_PL = 25_240.467, 62_753.823, 45_475.0


def t_body_without_moduli(**changes: object) -> dict[str, object]:
    body = t_body()
    del body["w_el"], body["w_pl"]
    return {**body, **changes}


def test_bending_takes_w_el_of_the_first_yielding_fibre_and_w_pl_from_the_template() -> None:
    out = client.post(f"{V1}/bending", json=t_body_without_moduli()).json()
    assert out["w_el"] == pytest.approx(T_W_EL, rel=1e-6)
    assert out["w_pl"] == pytest.approx(T_W_PL, rel=1e-9)
    assert out["w_el_source"] == out["w_pl_source"] == "section properties"
    assert out["elastic_moment"] == pytest.approx(T_W_EL * 210 / GAMMA_M0)
    assert out["plastic_moment"] == pytest.approx(T_W_PL * 210 / GAMMA_M0)
    # the same numbers as the section-properties endpoint
    t_properties = properties_body(shape="T-section", h=100, b=100, t_w=10, t_f=10, r=0)
    props = client.post(f"{V1}/section-properties", json=t_properties).json()
    assert props["w_el_y"]["value"] == pytest.approx(out["w_el"], rel=1e-5)
    assert props["w_pl_y"] == pytest.approx(out["w_pl"], rel=1e-5)
    # the trace names the source of each value; the B.6.3.3 step says it is not typed
    steps = {s["symbol"]: s for s in out["trace"]}
    assert steps["W_el [section properties]"]["source"]["kind"] == "derived"
    assert "W_pl [section properties]" in steps
    assert "from the section properties" in steps["W_el"]["description"]
    assert steps["W_el"]["source"]["kind"] == "derived"
    assert any("hogging uses the same value" in n for n in out["notes"])


def test_bending_hogging_uses_the_same_first_yielding_modulus() -> None:
    sagging = client.post(f"{V1}/bending", json=t_body_without_moduli()).json()
    hogging = client.post(f"{V1}/bending", json=t_body_without_moduli(hogging=True)).json()
    assert hogging["w_el"] == sagging["w_el"] == pytest.approx(T_W_EL, rel=1e-6)


def test_bending_a_typed_modulus_wins_over_the_section_properties() -> None:
    typed = client.post(f"{V1}/bending", json=t_body_without_moduli(w_el=20_000)).json()
    assert typed["w_el"] == 20_000 and typed["w_el_source"] == "typed"
    assert typed["w_pl"] == pytest.approx(T_W_PL, rel=1e-9)
    assert typed["w_pl_source"] == "section properties"
    steps = {s["symbol"]: s for s in typed["trace"]}
    assert "W_el [section properties]" not in steps
    assert steps["W_el"]["source"]["kind"] == "input"
    both = client.post(f"{V1}/bending", json=t_body(w_el=20_000, w_pl=40_000)).json()
    assert (both["w_el_source"], both["w_pl_source"]) == ("typed", "typed")
    assert not any("[section properties]" in s["symbol"] for s in both["trace"])


def test_bending_minor_axis_takes_the_z_moduli() -> None:
    # I-section 200 × 100 × 5.6 × 8.5, rolled: the minor axis is z-z, symmetric: both sides agree
    body = bending_body(geometry=i_template(), axis="minor")
    del body["w_el"], body["w_pl"]
    out = client.post(f"{V1}/bending", json=body).json()
    props = client.post(f"{V1}/section-properties", json=properties_body()).json()
    assert out["w_el"] == pytest.approx(props["w_el_z"]["value"], rel=1e-5)
    assert out["w_pl"] == pytest.approx(props["w_pl_z"], rel=1e-5)


def test_bending_moduli_of_a_custom_section_come_from_its_drawing() -> None:
    body = custom_bending_body()
    del body["w_el"], body["w_pl"]
    out = client.post(f"{V1}/bending", json=body).json()
    props = client.post(
        f"{V1}/section-properties/custom", json={"nodes": CUSTOM_NODES, "links": CUSTOM_LINKS}
    ).json()
    rows = {row["key"]: row["value"] for row in props["rows"]}
    # the I with unequal flanges is not symmetric about y-y: the smaller W_el is the first to yield
    assert out["w_el"] == pytest.approx(props["w_el_y"]["value"], rel=1e-5)
    assert out["w_pl"] == pytest.approx(props["w_pl_y"], rel=1e-5)
    assert out["w_el_source"] == "section properties"
    assert out["w_el"] < max(rows["W_el_y_top"], rows["W_el_y_bottom"])


def test_bending_moduli_of_a_tube_come_from_its_diameter_and_thickness() -> None:
    body = bending_body(
        geometry={"kind": "chs", "d": 100, "t": 3}, section_type="circular hollow section"
    )
    body.pop("axis")
    del body["w_el"], body["w_pl"]
    out = client.post(f"{V1}/bending", json=body).json()
    # I = π (100⁴ − 94⁴) / 64 = 2.9566e6 mm⁴ → W_el = I / 50 ≈ 59 132 mm³ (checked against the
    # section-properties endpoint for the same tube)
    props = client.post(
        f"{V1}/section-properties", json={"shape": "circular hollow section", "d": 100, "t": 3}
    ).json()
    assert out["w_el"] == pytest.approx(props["w_el_y"]["value"], rel=1e-5)
    assert out["w_pl"] == pytest.approx(props["w_pl_y"], rel=1e-5)


ANGLE_100_75 = {
    "kind": "template",
    "shape": "angle",
    "h": 100,
    "b": 75,
    "t": 8,
    "r": 10,
    "k_sigma": {"leg": 0.43},
}


def angle_principal() -> dict[str, dict[str, float]]:
    """The principal axes of the 100 x 75 x 8 angle from the section-properties endpoint."""
    body = properties_body(shape="angle", h=100, b=75, t=8, r=10)
    out: dict[str, dict[str, float]] = client.post(f"{V1}/section-properties", json=body).json()[
        "principal"
    ]
    return out


@pytest.mark.parametrize(("axis", "key"), [("major", "about_u"), ("minor", "about_v")])
def test_bending_moduli_of_an_angle_are_about_its_principal_axes(axis: str, key: str) -> None:
    about = angle_principal()[key]
    na = {"depth": about["depth"], "elastic_axis": about["elastic_axis"], "method": "equilibrium"}
    body = bending_body(geometry=ANGLE_100_75, section_type="angle", axis=axis, neutral_axis=na)
    del body["w_el"], body["w_pl"]
    out = client.post(f"{V1}/bending", json=body).json()
    assert out["w_el"] == pytest.approx(about["w_el"], rel=1e-6)
    assert out["w_pl"] == pytest.approx(about["w_pl"], rel=1e-6)
    assert out["w_el_source"] == out["w_pl_source"] == "section properties"
    name = "u-u" if axis == "major" else "v-v"
    assert any(name in n for n in out["notes"])


def test_bending_b633_equilibrium_for_an_angle_is_found_across_the_principal_axis() -> None:
    # bending about v, the axis with the heel on one side and the leg tips on the other: the
    # equilibrium axis moves from the centroid toward the equal-area line as the section yields
    about = angle_principal()["about_v"]
    na = {"depth": about["depth"], "elastic_axis": about["elastic_axis"], "method": "equilibrium"}
    body = bending_body(geometry=ANGLE_100_75, section_type="angle", axis="minor", neutral_axis=na)
    r = client.post(f"{V1}/bending", json=body)
    assert r.status_code == 200, r.text
    m = r.json()["max_strain"]
    assert m["method"] == "equilibrium" and m["recalculated"] is True
    low, high = sorted((about["elastic_axis"], about["plastic_axis"]))
    assert low < m["design_axis"] < high
    # the depth must be the one across the principal axis, not the leg length
    wrong = {**na, "depth": 100}
    r = client.post(f"{V1}/bending", json={**body, "neutral_axis": wrong})
    assert r.status_code == 422 and "outline" in r.json()["detail"]


def test_bending_b633_midway_returns_epsilon_csm_max_and_the_design_axis() -> None:
    # a stocky T template (ε_csm/ε_y from B.5.1 = strain_ratio), a T-section about its major
    # axis: elastic axis z = 60 (d_t 60, d_c 40) gives ε_csm,t = ratio × 1.5; with ratio > 1 the
    # axis is recalculated at (60 + 50)/2 = 55 (d_t 55, d_c 45): ε_csm,t = ratio × 55 / 45.
    out = client.post(f"{V1}/bending", json=t_body()).json()
    ratio = out["strain_ratio"]
    assert ratio > 1
    m = out["max_strain"]
    assert m["compression_ratio"] == pytest.approx(ratio)
    assert m["elastic_tension_ratio"] == pytest.approx(ratio * 60 / 40)
    assert m["recalculated"] is True and m["design_axis"] == pytest.approx(55.0)
    assert m["tension_ratio"] == pytest.approx(ratio * 55 / 45)
    assert m["max_ratio"] == pytest.approx(max(ratio, ratio * 55 / 45))
    assert m["method"] == "midway" and m["depth"] == 100 and m["plastic_axis"] == 50
    assert out["design_strain_ratio"] == pytest.approx(m["max_ratio"])
    symbols = {s["symbol"] for s in out["trace"]}
    assert {"h_b", "z_el", "z_pl", "z_d", "ε_csm,max [design]", "M_csm,c,Rd"} <= symbols


def test_bending_b633_no_recalculation_below_yield() -> None:
    # a slender T (flange outstand 3 mm thick): ε_csm/ε_y = 0.755 < 1, elastic axis z = 30 gives
    # ε_csm,t/ε_y = 0.755 × 30 / 70 = 0.324 < 0.755, so ε_csm,max = ε_csm and nothing is
    # recalculated; B.19: M = ε_csm/ε_y × W_el f_y / γM0
    slender = t_template(t_w=3, t_f=3, b=60, c_stem=60)
    neutral = {"depth": 100, "elastic_axis": 30, "method": "equilibrium"}
    body = bending_body(
        geometry=slender, section_type="T-section", axis="major", neutral_axis=neutral
    )
    out = client.post(f"{V1}/bending", json=body).json()
    ratio = out["strain_ratio"]
    assert ratio < 1
    m = out["max_strain"]
    assert m["recalculated"] is False and m["design_axis"] == 30
    assert m["elastic_tension_ratio"] == pytest.approx(ratio * 30 / 70)
    assert m["plastic_axis"] is None and m["method"] == "equilibrium"
    assert out["formula"] == "b19"
    assert out["resistance"] == pytest.approx(ratio * 194_318 * 210 / GAMMA_M0)


def test_bending_b633_equilibrium_on_a_template_uses_the_outline() -> None:
    na = {"depth": 100, "elastic_axis": 79, "method": "equilibrium"}
    out = client.post(f"{V1}/bending", json=t_body(neutral_axis=na)).json()
    m = out["max_strain"]
    assert m["recalculated"] is True and 79 < m["design_axis"] < 100
    step = next(s for s in out["trace"] if s["symbol"] == "z_d")
    assert step["source"]["kind"] == "textbook" and "Section 10.7" in step["source"]["citation"]
    # plates typed one by one have no outline: the equilibrium method says what it needs
    plates = bending_body(section_type="T-section", axis="major", neutral_axis=na)
    r = client.post(f"{V1}/bending", json=plates)
    assert r.status_code == 422 and "outline" in r.json()["detail"]


def test_bending_b633_i_section_with_unequal_flanges_is_not_symmetric() -> None:
    body = bending_body(
        geometry=i_template(),
        w_el=194_300,
        w_pl=220_600,
        symmetric_about_axis=False,
    )
    r = client.post(f"{V1}/bending", json=body)
    assert r.status_code == 422 and "B.6.3.3" in r.json()["detail"]
    na = {"depth": 200, "elastic_axis": 90, "plastic_axis": 100, "method": "midway"}
    out = client.post(f"{V1}/bending", json={**body, "neutral_axis": na}).json()
    assert out["max_strain"] is not None and out["alpha"] == 2.0
    symmetric = client.post(f"{V1}/bending", json={**body, "symmetric_about_axis": None}).json()
    assert symmetric["max_strain"] is None  # omitted: the type table keeps the I-section symmetric


@pytest.mark.parametrize(
    ("neutral_axis", "fragment"),
    [
        ({"depth": 100, "elastic_axis": 100, "plastic_axis": 50, "method": "midway"}, "inside"),
        ({"depth": 100, "elastic_axis": 140, "plastic_axis": 50, "method": "midway"}, "inside"),
        ({"depth": 0, "elastic_axis": 40, "plastic_axis": 50, "method": "midway"}, "depth"),
        ({"depth": 100, "elastic_axis": 60, "method": "midway"}, "plastic neutral axis"),
    ],
)
def test_bending_b633_invalid_axis_positions_are_422s(
    neutral_axis: dict[str, object], fragment: str
) -> None:
    r = client.post(f"{V1}/bending", json=t_body(neutral_axis=neutral_axis))
    assert r.status_code == 422
    assert r.json()["error_type"] == "InvalidSectionError"
    assert fragment in r.json()["detail"]


def test_bending_b633_the_method_is_required_not_defaulted() -> None:
    na = {"depth": 100, "elastic_axis": 60, "plastic_axis": 50}
    assert client.post(f"{V1}/bending", json=t_body(neutral_axis=na)).status_code == 422
    na_bad = {**NEUTRAL_AXIS, "method": "average"}
    assert client.post(f"{V1}/bending", json=t_body(neutral_axis=na_bad)).status_code == 422


def test_bending_b633_goes_through_b18_at_lambda_lt_0_3() -> None:
    body = t_body()
    m_csm = client.post(f"{V1}/bending", json=body).json()["resistance"]
    r = client.post(f"{V1}/bending", json={**body, "lambda_lt": 0.3, "m_c_rd": 0.8 * m_csm})
    assert r.status_code == 200
    out = r.json()
    assert out["resistance"] == pytest.approx(m_csm)
    assert out["interpolated_resistance"] == pytest.approx(0.8 * m_csm + 0.2 * m_csm * 0.5)
    assert out["design_resistance"] == out["interpolated_resistance"]
    assert out["max_strain"] is not None


def test_bending_b18_range_interpolates_with_m_c_rd() -> None:
    base = client.post(f"{V1}/bending", json=bending_body()).json()
    m_csm = base["resistance"]
    assert base["m_c_rd"] is None and base["interpolated_resistance"] is None
    assert base["design_resistance"] == m_csm
    m_c = 0.8 * m_csm
    r = client.post(f"{V1}/bending", json=bending_body(lambda_lt=0.3, m_c_rd=m_c))
    assert r.status_code == 200
    body = r.json()
    assert body["resistance"] == pytest.approx(m_csm)
    assert body["m_c_rd"] == m_c
    expected = m_c + (m_csm - m_c) * 0.5
    assert body["interpolated_resistance"] == pytest.approx(expected)
    assert body["design_resistance"] == body["interpolated_resistance"]
    assert {"M_c,Rd", "M_csm,int,Rd"} <= {s["symbol"] for s in body["trace"]}


def test_bending_b18_without_m_c_rd_is_a_422() -> None:
    r = client.post(f"{V1}/bending", json=bending_body(lambda_lt=0.3))
    assert r.status_code == 422
    assert r.json()["error_type"] == "InvalidSectionError"
    assert "M_c,Rd" in r.json()["detail"]


def test_bending_b18_with_a_larger_m_c_rd_is_not_applicable() -> None:
    m_csm = client.post(f"{V1}/bending", json=bending_body()).json()["resistance"]
    r = client.post(f"{V1}/bending", json=bending_body(lambda_lt=0.3, m_c_rd=2 * m_csm))
    assert r.status_code == 422
    assert r.json()["error_type"] == "NotApplicableError"
    assert "8.2.4" in r.json()["detail"]


def test_bending_beyond_the_b5_limit_is_a_clear_422() -> None:
    body = bending_body(geometry={"kind": "plates", "plates": [plate_input("thin", 400, 2, 8.0)]})
    r = client.post(f"{V1}/bending", json=body)
    assert r.status_code == 422
    assert r.json()["error_type"] == "NotApplicableError"
    assert "too slender" in r.json()["detail"]


def test_bending_bad_inputs_are_422s() -> None:
    assert client.post(f"{V1}/bending", json=bending_body(w_el=0)).status_code == 422
    assert client.post(f"{V1}/bending", json=bending_body(gamma_m0=0)).status_code == 422
    swapped = client.post(f"{V1}/bending", json=bending_body(w_el=220_640, w_pl=194_318))
    assert swapped.status_code == 422 and "less than W_el" in swapped.json()["detail"]
    no_axis = bending_body()
    del no_axis["axis"]
    r = client.post(f"{V1}/bending", json=no_axis)
    assert r.status_code == 422 and "axis of bending" in r.json()["detail"]
    mismatch = bending_body(section_type="circular hollow section")
    r = client.post(f"{V1}/bending", json=mismatch)
    assert r.status_code == 422 and "do not match" in r.json()["detail"]


def test_bending_inputs_from_outside_annex_b_are_required() -> None:
    for name in ("lambda_lt", "gamma_m0", "omega", "section_type"):
        body = bending_body()
        del body[name]
        response = client.post(f"{V1}/bending", json=body)
        assert response.status_code == 422, name
        assert name in response.text, name
    # W_el and W_pl may be left out only where the section's own properties can give them (plates
    # typed one by one have none): then the answer says what to give
    for name in ("w_el", "w_pl"):
        body = bending_body()
        del body[name]
        response = client.post(f"{V1}/bending", json=body)
        assert response.status_code == 422, name
        assert "W_el and W_pl" in response.text, name


def test_bending_has_no_default_for_a_bending_k_sigma() -> None:
    plate = {"label": "a", "width": 100, "thickness": 5}
    body = bending_body(geometry={"kind": "plates", "plates": [plate]})
    response = client.post(f"{V1}/bending", json=body)
    assert response.status_code == 422
    assert "k_sigma" in response.text


def test_bending_contract_equals_service() -> None:
    from stainless_csm.csm.bending import BendingAxis

    plates = (services.PlateForm("web", 138, 4, 8.0), services.PlateForm("flange", 88, 4, 0.43))
    form = services.BendingForm(
        services.DeformationForm(
            services.GeometryForm(kind=services.GeometryKind.PLATES, plates=plates), OMEGA, NU
        ),
        SectionType.I_SECTION,
        BendingAxis.MINOR,
        12_345.0,
        20_000.0,
        GAMMA_M0,
        0.1,
    )
    model = CSMBilinearModel(services.build_material(services.MaterialForm("1.4404", E)))
    outcome = services.run_bending(model, form)
    body = bending_body(
        "1.4404",
        geometry={
            "kind": "plates",
            "plates": [plate_input("web", 138, 4, 8.0), plate_input("flange", 88, 4, 0.43)],
        },
        axis="minor",
        w_el=12_345,
        w_pl=20_000,
        lambda_lt=0.1,
    )
    api = client.post(f"{V1}/bending", json=body).json()
    assert api["resistance"] == outcome.result.resistance
    assert api["strain_ratio"] == outcome.result.strain_ratio
    assert api["formula_label"] == outcome.result.formula.value
    assert api["alpha"] == outcome.result.alpha
    assert api["elastic_moment"] == outcome.result.elastic_moment
    assert api["plastic_moment"] == outcome.result.plastic_moment
    assert api["slenderness"]["value"] == outcome.deformation.slenderness.slenderness
    assert [step["symbol"] for step in api["trace"]] == [s.symbol for s in outcome.trace]
    assert [step["value"] for step in api["trace"]] == [s.value for s in outcome.trace]
    assert all(step["latex"] for step in api["trace"])


@pytest.mark.parametrize("designation", GradeRepository.load_default().designations())
def test_bending_contract_for_every_grade(designation: str) -> None:
    body = bending_body(
        designation,
        section_type="circular hollow section",
        geometry={"kind": "chs", "d": 100, "t": 3},
    )
    del body["axis"]
    api = client.post(f"{V1}/bending", json=body).json()
    model = CSMBilinearModel(services.build_material(services.MaterialForm(designation, E)))
    form = services.BendingForm(
        services.DeformationForm(
            services.GeometryForm(services.GeometryKind.CHS, d=100, t=3), OMEGA, NU
        ),
        SectionType.CHS,
        None,
        194_318.0,
        220_640.0,
        GAMMA_M0,
        0.15,
    )
    outcome = services.run_bending(model, form)
    assert api["resistance"] == outcome.result.resistance
    assert api["strain_ratio"] == outcome.result.strain_ratio


def test_no_emoji_in_the_bending_response() -> None:
    from test_no_emoji import EMOJI

    assert not EMOJI.search(client.post(f"{V1}/bending", json=bending_body()).text)


# --- nothing outside Annex B is assumed ---------------------------------------------------


def test_every_value_from_outside_annex_b_is_a_required_input() -> None:
    """No hidden defaults: leaving any of these out is a 422, not a silent assumption."""
    no_e = client.post(f"{V1}/material-model", json={"material": {"designation": "1.4307"}})
    assert no_e.status_code == 422
    assert "elastic_modulus" in no_e.text

    tension = tension_body()
    del tension["tension"]["gamma_m0"]  # type: ignore[attr-defined]
    no_gamma = client.post(f"{V1}/tension", json=tension)
    assert no_gamma.status_code == 422
    assert "gamma_m0" in no_gamma.text

    no_omega = deformation_body(kind="chs", d=100, t=3)
    del no_omega["omega"]
    response = client.post(f"{V1}/deformation-capacity", json=no_omega)
    assert response.status_code == 422
    assert "omega" in response.text

    no_nu = deformation_body(kind="chs", d=100, t=3)
    del no_nu["poisson_ratio"]
    response = client.post(f"{V1}/deformation-capacity", json=no_nu)
    assert response.status_code == 422
    assert "ν" in response.text

    no_k = deformation_body(kind="plates", plates=[{"label": "a", "width": 100, "thickness": 5}])
    response = client.post(f"{V1}/deformation-capacity", json=no_k)
    assert response.status_code == 422
    assert "k_sigma" in response.text


def test_there_are_no_section_presets() -> None:
    kinds = client.get("/openapi.json").json()["components"]["schemas"]["GeometryKindKey"]["enum"]
    assert kinds == ["chs", "plates", "sigma_cr", "template"]


# --- section templates (8.2.2(5), Tables 7.2 to 7.4) ---------------------------------------


def i_template(**changes: object) -> dict[str, object]:
    """The rolled I-section of plan.md 4c: c_w = 159.0, c_f = 35.2."""
    geometry: dict[str, object] = {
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
    geometry.update(changes)
    return geometry


def rhs_template(**changes: object) -> dict[str, object]:
    geometry: dict[str, object] = {
        "kind": "template",
        "shape": "rectangular hollow section",
        "h": 100,
        "b": 50,
        "t": 4,
        "k_sigma": {"web": 4.0, "flange": 4.0},
    }
    geometry.update(changes)
    return geometry


def test_template_b5_reports_c_k_sigma_type_and_source_per_plate() -> None:
    r = client.post(f"{V1}/deformation-capacity", json=deformation_body(**i_template()))
    assert r.status_code == 200
    out = r.json()
    web, flange = out["slenderness"]["plates"]
    assert (web["role"], web["plate_type"], web["width"], web["k_sigma"]) == (
        "web",
        "internal",
        pytest.approx(159.0),
        4.0,
    )
    assert (flange["role"], flange["plate_type"], flange["width"]) == (
        "flange",
        "outstand",
        pytest.approx(35.2),
    )
    assert "Table 7.2" in web["c_source"] and "Table 7.3" in flange["c_source"]
    assert web["governing"] is True and out["slenderness"]["governing_label"] == "web"
    assert out["slenderness"]["value"] == pytest.approx(0.48388, rel=1e-4)
    assert [s["symbol"] for s in out["trace"]][:2] == ["c_w", "c_f"]
    assert out["trace"][0]["clause"] == "8.2.2(5)" and out["trace"][0]["latex"]


def test_manual_plates_carry_no_template_fields() -> None:
    out = client.post(
        f"{V1}/deformation-capacity", json=deformation_body(kind="plates", plates=[plate_input()])
    ).json()
    plate = out["slenderness"]["plates"][0]
    assert plate["role"] is None and plate["plate_type"] is None and plate["c_source"] is None


def test_template_rhs_and_chs() -> None:
    rhs = client.post(f"{V1}/deformation-capacity", json=deformation_body(**rhs_template())).json()
    assert [p["width"] for p in rhs["slenderness"]["plates"]] == [
        pytest.approx(88.0),
        pytest.approx(38.0),
    ]
    assert rhs["strain_limit"]["strain_ratio"] == pytest.approx(8.545, rel=1e-3)
    chs = client.post(
        f"{V1}/deformation-capacity",
        json=deformation_body(kind="template", shape="circular hollow section", d=100, t=3),
    ).json()
    assert chs["family"] == "circular_hollow" and chs["slenderness"]["plates"] == []


@pytest.mark.parametrize(
    ("changes", "words"),
    [
        ({"t_f": 100}, "2 t_f"),
        ({"r": 95}, "c_w"),
        ({"fabrication": None}, "fabrication"),
        ({"r": None}, "r"),
        ({"k_sigma": {"web": 4.0}}, "k_σ of the flange"),
        ({"shape": None}, "section type"),
    ],
)
def test_template_impossible_or_incomplete_geometry_is_a_422(
    changes: dict[str, object], words: str
) -> None:
    r = client.post(f"{V1}/deformation-capacity", json=deformation_body(**i_template(**changes)))
    assert r.status_code == 422
    assert r.json()["error_type"] == "InvalidSectionError"
    assert words in r.json()["detail"]


def test_template_rhs_too_thick_is_a_422() -> None:
    r = client.post(f"{V1}/deformation-capacity", json=deformation_body(**rhs_template(t=25)))
    assert r.status_code == 422 and "too thick" in r.json()["detail"]


def test_template_is_accepted_by_compression() -> None:
    body = {**deformation_body(**i_template()), "area": 2848, "gamma_m0": GAMMA_M0}
    r = client.post(f"{V1}/compression", json=body)
    assert r.status_code == 200
    out = r.json()
    assert out["formula_label"] == "B.16"
    assert out["slenderness"]["plates"][0]["c_source"].startswith("c as drawn in Table 7.2")
    assert [s["symbol"] for s in out["trace"] if s["symbol"].startswith("c_")] == ["c_w", "c_f"]
    body["geometry"] = i_template(r=95)
    assert client.post(f"{V1}/compression", json=body).status_code == 422


def test_template_contract_b5_equals_service() -> None:
    from stainless_csm.sections.templates import Fabrication, PlateRole

    geometry = services.GeometryForm(
        services.GeometryKind.TEMPLATE,
        shape=SectionType.I_SECTION,
        fabrication=Fabrication.ROLLED,
        h=200, b=100, tw=5.6, tf=8.5, r=12,
        k_sigma={PlateRole.WEB: 4.0, PlateRole.FLANGE: 0.43},
    )  # fmt: skip
    model = CSMBilinearModel(services.build_material(services.MaterialForm("1.4404", E)))
    form = services.DeformationForm(geometry, OMEGA, NU)
    outcome = services.run_deformation_capacity(model, form)
    api = client.post(
        f"{V1}/deformation-capacity", json=deformation_body("1.4404", **i_template())
    ).json()
    assert api["slenderness"]["value"] == outcome.slenderness.slenderness
    assert api["strain_limit"]["strain_ratio"] == outcome.capacity.strain_ratio
    assert [p["width"] for p in api["slenderness"]["plates"]] == [
        p.c for p in outcome.template_plates
    ]
    assert [s["symbol"] for s in api["trace"]] == [s.symbol for s in outcome.trace]
    comp = services.run_compression(model, services.CompressionForm(form, 2848.0, GAMMA_M0))
    body = {**deformation_body("1.4404", **i_template()), "area": 2848, "gamma_m0": GAMMA_M0}
    c_api = client.post(f"{V1}/compression", json=body).json()
    assert c_api["resistance"] == comp.result.resistance
    assert c_api["strain_ratio"] == comp.result.strain_ratio
    assert [s["symbol"] for s in c_api["trace"]] == [s.symbol for s in comp.trace]


def test_template_comparison_contract_and_governing_plate() -> None:
    body = deformation_body(**rhs_template())
    api = client.post(f"{V1}/section-comparison", json=body)
    assert api.status_code == 200
    out = api.json()
    assert len(out["points"]) > 50
    assert all(p["governing_label"] in {"web", "flange"} for p in out["points"])
    from stainless_csm.sections.templates import PlateRole

    geometry = services.GeometryForm(
        services.GeometryKind.TEMPLATE,
        shape=SectionType.RHS,
        h=100, b=50, t=4,
        k_sigma={PlateRole.WEB: 4.0, PlateRole.FLANGE: 4.0},
    )  # fmt: skip
    model = CSMBilinearModel(services.build_material(services.MaterialForm("1.4307", E)))
    comparison = services.run_comparison(model, services.DeformationForm(geometry, OMEGA, NU))
    assert [p["factor"] for p in out["points"]] == [p.factor for p in comparison.points]
    assert [p["slenderness"] for p in out["points"]] == [p.slenderness for p in comparison.points]


def test_template_comparison_impossible_geometry_is_a_422() -> None:
    body = deformation_body(**rhs_template(t=25))
    assert client.post(f"{V1}/section-comparison", json=body).status_code == 422


def test_there_are_no_template_presets_or_hidden_k_sigma() -> None:
    schemas = client.get("/openapi.json").json()["components"]["schemas"]
    geometry = schemas["GeometryInput"]["properties"]
    for key in ("h", "b", "t_w", "t_f", "r", "s", "c_stem", "fabrication", "shape", "k_sigma"):
        assert "default" not in geometry[key] or geometry[key]["default"] is None
    # no k_sigma default for any role
    assert all(
        prop.get("default") is None for prop in schemas["KSigmaInput"]["properties"].values()
    )


# --- section properties (plan.md 4d): reference values from the template dimensions -------------


def properties_body(**changes: object) -> dict[str, object]:
    """The rolled I-section of plan.md 4d."""
    body: dict[str, object] = {
        "shape": "I-section",
        "fabrication": "rolled",
        "h": 200,
        "b": 100,
        "t_w": 5.6,
        "t_f": 8.5,
        "r": 12,
    }
    body.update(changes)
    return body


def test_section_properties_of_the_rolled_i_section() -> None:
    r = client.post(f"{V1}/section-properties", json=properties_body())
    assert r.status_code == 200
    out = r.json()
    assert out["area"] == pytest.approx(2848.0, rel=0.005)
    assert out["i_y"] == pytest.approx(1943e4, rel=0.005)
    assert out["w_el_y"]["value"] == pytest.approx(194.3e3, rel=0.005)
    assert out["w_pl_y"] == pytest.approx(220.6e3, rel=0.005)
    assert out["centroid"] == {"y": pytest.approx(50.0), "z": pytest.approx(100.0)}
    assert out["principal"] is None
    assert out["label"] == "computed from your dimensions: geometry, not a rule of EN 1993-1-4"
    assert out["shear_centre"]["label"] == "thin-walled approximation"
    rows = {row["key"]: row for row in out["rows"]}
    assert rows["A"]["value"] == pytest.approx(2848.42, rel=1e-6) and rows["A"]["unit"] == "mm²"
    assert rows["W_pl_y"]["unit"] == "mm³" and rows["I_y"]["unit"] == "mm⁴"
    assert "thin-walled approximation" in rows["y_s"]["note"]
    assert "W_el_y_top" not in rows  # the two sides are equal for an I-section


def test_section_properties_of_an_angle_report_the_principal_axes() -> None:
    body = {"shape": "angle", "h": 100, "b": 75, "t": 8, "r": 0}
    out = client.post(f"{V1}/section-properties", json=body).json()
    assert out["area"] == pytest.approx(1336.0)
    assert out["principal"]["i_u"] > out["principal"]["i_v"]
    assert 0 < out["principal"]["angle_deg"] < 45
    keys = [row["key"] for row in out["rows"]]
    assert {"theta_u", "I_u", "I_v", "I_yz"} <= set(keys)
    assert {"W_el_y_top", "W_el_y_bottom", "W_el_z_left", "W_el_z_right"} <= set(keys)
    rows = {row["key"]: row for row in out["rows"]}
    assert "smaller" in rows["W_el_y"]["note"]


def test_section_properties_of_the_other_shapes() -> None:
    rhs = {"shape": "rectangular hollow section", "h": 100, "b": 50, "t": 4, "r_o": 0}
    out = client.post(f"{V1}/section-properties", json=rhs).json()
    assert out["area"] == pytest.approx(1136.0) and out["w_pl_y"] == pytest.approx(36128.0)
    chs = {"shape": "circular hollow section", "d": 100, "t": 5}
    out = client.post(f"{V1}/section-properties", json=chs).json()
    assert out["area"] == pytest.approx(1492.26, rel=1e-4)
    t = properties_body(shape="T-section", h=100, b=100, t_w=6, t_f=8, r=0)  # no c_stem needed
    assert client.post(f"{V1}/section-properties", json=t).status_code == 200
    channel = properties_body(shape="channel", h=200, b=75, t_w=8.5, t_f=11.5, r=11.5)
    out = client.post(f"{V1}/section-properties", json=channel).json()
    assert out["shear_centre"]["point"]["y"] < 0  # outside the web, away from the flanges


@pytest.mark.parametrize(
    ("body", "words"),
    [
        (properties_body(t_f=100), "2 t_f"),
        (properties_body(r=95), "c_w"),
        (properties_body(r=None), "please give r"),
        (properties_body(fabrication=None), "fabrication"),
        (properties_body(h=None), "h"),
        ({"shape": "rectangular hollow section", "h": 100, "b": 50, "t": 4}, "r_o"),
        ({"shape": "rectangular hollow section", "h": 100, "b": 50, "t": 4, "r_o": 30}, "r_o"),
        ({"shape": "rectangular hollow section", "h": 100, "b": 50, "t": 25, "r_o": 0}, "thick"),
        ({"shape": "angle", "h": 100, "b": 75, "t": 8}, "root radius"),
        ({"shape": "angle", "h": 100, "b": 75, "t": 8, "r": 70}, "root radius"),
        ({"shape": "circular hollow section", "d": 100, "t": 50}, "half the diameter"),
    ],
)
def test_section_properties_impossible_or_incomplete_geometry_is_a_422(
    body: dict[str, object], words: str
) -> None:
    r = client.post(f"{V1}/section-properties", json=body)
    assert r.status_code == 422
    assert r.json()["error_type"] == "InvalidSectionError"
    assert words in r.json()["detail"]


def test_section_properties_need_a_shape() -> None:
    assert client.post(f"{V1}/section-properties", json={"h": 100}).status_code == 422


def test_section_properties_contract_service_equals_api() -> None:
    from stainless_csm.sections.templates import Fabrication

    geometry = services.GeometryForm(
        services.GeometryKind.TEMPLATE,
        shape=SectionType.I_SECTION,
        fabrication=Fabrication.ROLLED,
        h=200, b=100, tw=5.6, tf=8.5, r=12,
    )  # fmt: skip
    p = services.run_section_properties(geometry)
    api = client.post(f"{V1}/section-properties", json=properties_body()).json()
    assert api["area"] == p.area
    assert (api["centroid"]["y"], api["centroid"]["z"]) == (p.y_c, p.z_c)
    assert (api["i_y"], api["i_z"], api["i_yz"]) == (p.i_y, p.i_z, p.i_yz)
    assert api["w_el_y"]["value"] == p.w_el_y and api["w_el_z"]["value"] == p.w_el_z
    assert (api["w_pl_y"], api["w_pl_z"]) == (p.w_pl_y, p.w_pl_z)
    assert (api["plastic_axis_y"], api["plastic_axis_z"]) == (p.plastic_axis_y, p.plastic_axis_z)
    assert (api["shear_centre"]["point"]["y"], api["shear_centre"]["point"]["z"]) == (
        p.shear_centre_y,
        p.shear_centre_z,
    )
    rows = {row["key"]: row["value"] for row in api["rows"]}
    assert rows["A"] == float(f"{p.area:.6g}") and rows["W_pl_y"] == float(f"{p.w_pl_y:.6g}")
    assert rows["I_y"] == float(f"{p.i_y:.6g}")


def test_section_properties_contract_for_an_angle() -> None:
    geometry = services.GeometryForm(
        services.GeometryKind.TEMPLATE, shape=SectionType.ANGLE, h=100, b=75, t=8, r=10
    )
    p = services.run_section_properties(geometry)
    api = client.post(
        f"{V1}/section-properties", json={"shape": "angle", "h": 100, "b": 75, "t": 8, "r": 10}
    ).json()
    assert p.principal is not None

    def bending(about: PrincipalBending) -> dict[str, object]:
        return {
            "normal": {"y": about.normal[0], "z": about.normal[1]},
            "depth": about.depth,
            "elastic_axis": about.elastic_axis,
            "plastic_axis": about.plastic_axis,
            "w_el_low": about.w_el_low,
            "w_el_high": about.w_el_high,
            "w_el": about.w_el,
            "w_pl": about.w_pl,
        }

    assert api["principal"] == {
        "angle_deg": p.principal.angle_deg,
        "i_u": p.principal.i_u,
        "i_v": p.principal.i_v,
        "about_u": bending(p.principal.about_u),
        "about_v": bending(p.principal.about_v),
    }
    rows = {row["key"]: row["value"] for row in api["rows"]}
    assert rows["W_el_u"] == float(f"{p.principal.about_u.w_el:.6g}")
    assert rows["W_pl_v"] == float(f"{p.principal.about_v.w_pl:.6g}")
    assert api["area"] == p.area


def test_every_property_row_symbol_is_in_the_glossary() -> None:
    from stainless_csm.symbols import load_symbols

    known = {entry.symbol for entry in load_symbols()}
    bodies = [
        properties_body(shape="T-section", h=100, b=100, t_w=6, t_f=8, r=0),
        {"shape": "angle", "h": 100, "b": 75, "t": 8, "r": 0},
        properties_body(shape="channel", h=200, b=75, t_w=8.5, t_f=11.5, r=11.5),
    ]
    for body in bodies:
        rows = client.post(f"{V1}/section-properties", json=body).json()["rows"]
        assert {row["symbol"] for row in rows} <= known


def test_section_properties_do_not_feed_any_calculation_on_their_own() -> None:
    # B.5 and B.6.2 take A, c and k_sigma from their own request fields: the properties endpoint
    # is a separate reference, and r_o has no default
    schemas = client.get("/openapi.json").json()["components"]["schemas"]
    request = schemas["SectionPropertiesRequest"]["properties"]
    for key in ("r", "r_o", "h", "b", "t", "d", "s"):
        assert request[key].get("default") is None
    assert "r_o" in schemas["GeometryInput"]["properties"]


# --- the Section Stage frames (csm/stage.py) ----------------------------------------------


def api_frames(frames: dict[str, object]) -> list[dict[str, object]]:
    listed = frames["frames"]
    assert isinstance(listed, list)
    return listed


def test_tension_frames_contract_equals_service() -> None:
    api = client.post(f"{V1}/tension", json=tension_body("1.4404")).json()
    model = CSMBilinearModel(services.build_material(services.MaterialForm("1.4404", E)))
    result = services.run_tension(
        model, services.TensionForm(1000.0, SectionType.I_SECTION, GAMMA_M0)
    )
    frames = api["frames"]
    assert frames["load_case"] == "tension"
    assert frames["yield_strain"] == result.frames.yield_strain
    assert frames["yield_stress"] == result.frames.yield_stress
    assert frames["source"]["kind"] == "code"
    assert "B.4" in frames["source"]["citation"]
    listed = api_frames(frames)
    assert len(listed) == len(result.frames.frames)
    for out, frame in zip(listed, result.frames.frames, strict=True):
        assert out["ratio"] == frame.ratio
        assert out["stress"] == frame.stress
        assert out["stress_over_yield"] == frame.stress_over_yield
        assert out["strain_profile"] == list(frame.strain_profile)
        assert out["stress_profile"] == list(frame.stress_profile)
        assert out["resistance"] is None
        assert out["marks"] == [m.value for m in frame.marks]
    assert listed[-1]["ratio"] == api["strain_ratio"]
    assert listed[-1]["stress"] == api["design_stress"]
    assert api["yield_resistance"] == result.yield_resistance
    assert api["above_yield"] == result.above_yield


def test_compression_frames_contract_equals_service() -> None:
    api = client.post(f"{V1}/compression", json=compression_body()).json()
    listed = api_frames(api["frames"])
    assert api["frames"]["load_case"] == "compression"
    assert listed[0]["marks"] == ["unloaded"]
    assert listed[-1]["marks"] == ["limit"]
    assert listed[-1]["ratio"] == api["strain_ratio"]
    assert listed[-1]["stress"] == api["design_stress"]  # B.16: the stress f_csm of B.17
    assert api["above_yield"] == api["resistance"] / api["yield_resistance"] - 1
    assert api["yield_resistance"] == pytest.approx(1000 * 210 / GAMMA_M0)
    ratios = [f["ratio"] for f in listed]
    assert ratios == sorted(ratios)
    assert any(f["marks"] == ["first_yield"] and f["stress"] == 210 for f in listed)


def test_compression_slender_frames_end_below_yield() -> None:
    api = client.post(
        f"{V1}/compression", json=compression_body(geometry=slender_plate_geometry())
    ).json()
    assert api["formula"] == "b15"
    listed = api_frames(api["frames"])
    assert listed[-1]["ratio"] < 1
    assert listed[-1]["stress_over_yield"] is None
    assert not any("first_yield" in f["marks"] for f in listed)
    assert api["above_yield"] < 0


def slender_plate_geometry() -> dict[str, object]:
    return {"kind": "plates", "plates": [plate_input(width=250)]}


def test_bending_frames_contract_equals_service() -> None:
    from stainless_csm.csm.bending import BendingAxis

    plates = (services.PlateForm("web", 138, 4, 8.0), services.PlateForm("flange", 88, 4, 0.43))
    form = services.BendingForm(
        services.DeformationForm(
            services.GeometryForm(kind=services.GeometryKind.PLATES, plates=plates), OMEGA, NU
        ),
        SectionType.I_SECTION,
        BendingAxis.MINOR,
        12_345.0,
        20_000.0,
        GAMMA_M0,
        0.1,
    )
    model = CSMBilinearModel(services.build_material(services.MaterialForm("1.4404", E)))
    result = services.run_bending(model, form).result
    body = bending_body(
        "1.4404",
        geometry={
            "kind": "plates",
            "plates": [plate_input("web", 138, 4, 8.0), plate_input("flange", 88, 4, 0.43)],
        },
        axis="minor",
        w_el=12_345,
        w_pl=20_000,
        lambda_lt=0.1,
    )
    api = client.post(f"{V1}/bending", json=body).json()
    frames = api["frames"]
    assert frames["load_case"] == "bending"
    assert frames["source"]["kind"] == "derived"
    assert "Gere & Timoshenko" in frames["source"]["citation"]
    listed = api_frames(frames)
    assert len(listed) == len(result.frames.frames)
    for out, frame in zip(listed, result.frames.frames, strict=True):
        assert out["ratio"] == frame.ratio
        assert out["depth"] == list(frame.depth)
        assert out["stress_profile"] == list(frame.stress_profile)
        assert out["resistance"] == frame.resistance
        assert out["marks"] == [m.value for m in frame.marks]
    assert listed[-1]["resistance"] == api["resistance"]  # the last frame is the reported result
    assert api["above_elastic"] == result.above_elastic
    assert api["above_plastic"] == result.above_plastic


def test_bending_frames_pass_first_yield_and_m_pl_exactly() -> None:
    api = client.post(f"{V1}/bending", json=bending_body()).json()
    assert api["formula"] == "b20"
    listed = api_frames(api["frames"])
    first_yield = next(f for f in listed if "first_yield" in f["marks"])
    assert first_yield["ratio"] == 1.0
    assert first_yield["stress"] == 210
    assert first_yield["resistance"] == pytest.approx(api["elastic_moment"], rel=1e-12)
    passes = next(f for f in listed if "passes_mpl" in f["marks"])
    assert passes["resistance"] == pytest.approx(api["plastic_moment"], rel=1e-9)
    assert first_yield["ratio"] < passes["ratio"] < listed[-1]["ratio"]
    assert api["above_plastic"] == api["resistance"] / api["plastic_moment"] - 1


def test_frames_have_no_emoji_and_no_verdict() -> None:
    from test_no_emoji import EMOJI

    for path, body in (
        ("tension", tension_body()),
        ("compression", compression_body()),
        ("bending", bending_body()),
    ):
        text = client.post(f"{V1}/{path}", json=body).text
        assert not EMOJI.search(text)
        out = json.loads(text)
        assert not {"utilisation", "passes", "verdict", "gain"} & set(out)


# --- the forces of the stress block (plan.md 4i, textbook) ----------------------------------


def template_bending_body(**changes: object) -> dict[str, object]:
    return bending_body(
        "1.4301",
        geometry={**i_template(), "k_sigma": {"web": 23.9, "flange": 0.43}},
        w_el=194_317.7,
        w_pl=220_639.6,
        gamma_m0=1.0,
        **changes,
    )


def test_bending_template_frames_carry_the_forces_of_the_stress_block() -> None:
    api = client.post(f"{V1}/bending", json=template_bending_body()).json()
    listed = api_frames(api["frames"])
    assert all(f["resultants"] is not None for f in listed)
    last = listed[-1]["resultants"]
    assert last["force_compression"] == pytest.approx(last["force_tension"], rel=1e-9)
    assert last["moment"] == pytest.approx(last["force_compression"] * last["lever_arm"], rel=1e-9)
    assert last["balance"] < 1e-9
    assert listed[0]["resultants"]["force_compression"] == 0.0
    assert "Gere & Timoshenko" in api["frames"]["source"]["citation"]
    working = api["frames"]["resultants_working"]
    assert [step["symbol"] for step in working] == ["F_c", "F_t", "d_c + d_t", "M_block"]
    assert all(step["source"]["kind"] == "textbook" for step in working)
    assert working[0]["value"] == last["force_compression"]


def test_bending_forces_of_the_block_at_first_yield_are_the_elastic_ones() -> None:
    """At ε/ε_y = 1 the block is the elastic one: moment = f_y W_el (Gere eq. 10-5)."""
    api = client.post(f"{V1}/bending", json=template_bending_body()).json()
    first = next(f for f in api_frames(api["frames"]) if "first_yield" in f["marks"])
    fy = api["frames"]["yield_stress"]
    assert first["resultants"]["moment"] == pytest.approx(fy * 194_317.7, rel=1e-4)


def test_bending_without_an_outline_has_no_forces() -> None:
    api = client.post(f"{V1}/bending", json=bending_body()).json()
    assert all(f["resultants"] is None for f in api_frames(api["frames"]))
    assert api["frames"]["resultants_working"] == []


def test_bending_minor_axis_of_a_template_has_forces_too() -> None:
    api = client.post(f"{V1}/bending", json=template_bending_body(axis="minor")).json()
    last = api_frames(api["frames"])[-1]["resultants"]
    assert last is not None
    assert last["force_compression"] == pytest.approx(last["force_tension"], rel=1e-9)


def test_tension_and_compression_frames_carry_one_force_sigma_a() -> None:
    tension = client.post(f"{V1}/tension", json=tension_body()).json()
    for f in api_frames(tension["frames"]):
        assert f["axial_force"] == pytest.approx(-f["stress"] * 1000, rel=1e-12)
    compression = client.post(f"{V1}/compression", json=compression_body()).json()
    for f in api_frames(compression["frames"]):
        assert f["axial_force"] == pytest.approx(f["stress"] * 1000, rel=1e-12)


# --- unsymmetric and custom sections: the neutral axis from equilibrium ----------------------


CUSTOM_NODES = [
    {"id": 1, "x": 0, "y": 0},
    {"id": 2, "x": 0, "y": 280},
    {"id": 3, "x": -47, "y": 280},
    {"id": 4, "x": 47, "y": 280},
    {"id": 5, "x": -97, "y": 0},
    {"id": 6, "x": 97, "y": 0},
]
CUSTOM_LINKS = [
    {"from_node": 1, "to_node": 2, "thickness": 6},
    {"from_node": 3, "to_node": 2, "thickness": 10},
    {"from_node": 2, "to_node": 4, "thickness": 10},
    {"from_node": 5, "to_node": 1, "thickness": 10},
    {"from_node": 1, "to_node": 6, "thickness": 10},
]


def custom_bending_body(**changes: object) -> dict[str, object]:
    """The unequal-flange example: the plates carry B.5, the nodes and links carry the outline."""
    body = bending_body(
        "1.4301",
        geometry={
            "kind": "plates",
            "plates": [plate_input("web", 280, 6, 23.9), plate_input("flange", 37, 10, 0.43)],
        },
        w_el=181_000,
        w_pl=222_000,
    )
    # the drawing is not symmetric about the major axis, so B.6.3.3 applies and its inputs are
    # typed: depth 290, the elastic axis 114.3 mm above the bottom (the tension edge, sagging)
    na = {"depth": 290, "elastic_axis": 114.3, "method": "equilibrium"}
    return {
        **body,
        "custom_section": {"nodes": CUSTOM_NODES, "links": CUSTOM_LINKS},
        "neutral_axis": na,
        **changes,
    }


def test_custom_section_frames_find_the_neutral_axis_and_the_forces_balance() -> None:
    r = client.post(f"{V1}/bending", json=custom_bending_body())
    assert r.status_code == 200
    api = r.json()
    listed = api_frames(api["frames"])
    assert "∫σ dA = 0" in api["frames"]["source"]["citation"]
    # the axis starts at the centroid, not at mid-depth, and the stress profile has no symmetry
    assert all(f["neutral_depth"] != 0.0 for f in listed[1:])
    last = listed[-1]
    assert last["resultants"] is not None
    assert last["resultants"]["balance"] < 1e-8
    assert last["strain_profile"][-1] == pytest.approx(last["ratio"])
    assert abs(last["strain_profile"][0]) != pytest.approx(
        last["ratio"]
    )  # the tension edge differs
    assert last["fibre_force"] is not None
    assert api["frames"]["resultants_working"]


def test_custom_section_hogging_turns_the_section_over() -> None:
    sagging = client.post(f"{V1}/bending", json=custom_bending_body()).json()
    flipped = {"depth": 290, "elastic_axis": 175.7, "method": "equilibrium"}  # from the top edge
    hogging = client.post(
        f"{V1}/bending", json=custom_bending_body(hogging=True, neutral_axis=flipped)
    ).json()
    a, b = api_frames(sagging["frames"])[-1], api_frames(hogging["frames"])[-1]
    # a different edge is compressed, so the strain at the other edge and the axis are different
    assert a["neutral_depth"] != pytest.approx(b["neutral_depth"], abs=1e-6)
    assert a["strain_profile"][0] != pytest.approx(b["strain_profile"][0])
    assert b["resultants"]["balance"] < 1e-8
    # both go through B.6.3.3, whose ε_csm,max follows the typed axis from the tension fibre
    assert sagging["max_strain"] is not None and hogging["max_strain"] is not None


def test_custom_section_with_a_broken_table_is_still_a_bending_result_without_forces() -> None:
    body = custom_bending_body(
        custom_section={
            "nodes": CUSTOM_NODES,
            "links": [{"from_node": 1, "to_node": 99, "thickness": 6}],
        }
    )
    api = client.post(f"{V1}/bending", json=body).json()
    assert all(f["resultants"] is None for f in api_frames(api["frames"]))


def test_a_symmetric_template_frames_are_unchanged_by_the_equilibrium() -> None:
    api = client.post(f"{V1}/bending", json=template_bending_body()).json()
    assert all(f["neutral_depth"] == 0.0 for f in api_frames(api["frames"]))
    last = api_frames(api["frames"])[-1]
    assert last["strain_profile"][0] == pytest.approx(-last["strain_profile"][-1])


# --- detection of the type and symmetry of a custom section ---------------------------------------


def test_custom_properties_carry_the_detected_section() -> None:
    r = client.post(
        f"{V1}/section-properties/custom", json={"nodes": CUSTOM_NODES, "links": CUSTOM_LINKS}
    )
    assert r.status_code == 200
    d = r.json()["detected"]
    assert d["shape"] == "I-section"
    assert d["description"] == "I-section with unequal flanges"
    assert d["reason"] is None
    assert "not a rule of EN 1993-1-4" in d["label"]
    assert d["symmetric_about_y"] is False and d["symmetric_about_z"] is True
    assert d["symmetric_about_diagonal"] is False and d["legs_equal"] is None
    assert d["major_axis"] == "y" and d["web_horizontal"] is False
    assert d["dimensions"]["t_w"] == 6 and d["dimensions"]["t_f"] == 10
    assert d["dimensions"]["b1"] == pytest.approx(194) and d["dimensions"]["b2"] == pytest.approx(
        94
    )
    assert d["plate_roles"] == ["internal", "outstand", "outstand", "outstand", "outstand"]
    assert d["plates"][0]["links"] == [1]
    assert d["plates"][0]["role"] == "internal" and d["plates"][0]["length"] == pytest.approx(280)
    assert d["tolerance"] > 0 and d["notes"]


def test_custom_properties_for_a_shape_outside_annex_b_say_why() -> None:
    cross_nodes = [
        {"id": 1, "x": 0, "y": 0},
        {"id": 2, "x": 50, "y": 0},
        {"id": 3, "x": -50, "y": 0},
        {"id": 4, "x": 0, "y": 50},
        {"id": 5, "x": 0, "y": -50},
    ]
    cross_links = [{"from_node": 1, "to_node": n, "thickness": 5} for n in (2, 3, 4, 5)]
    d = client.post(
        f"{V1}/section-properties/custom", json={"nodes": cross_nodes, "links": cross_links}
    ).json()["detected"]
    assert d["shape"] is None and "Annex B" in d["reason"]
    assert d["description"] == "not one of the Annex B shapes"
    assert d["symmetric_about_y"] is True and d["symmetric_about_z"] is True


def test_template_section_properties_have_no_detection() -> None:
    body = {"shape": "rectangular hollow section", "h": 100, "b": 50, "t": 4, "r_o": 6}
    r = client.post(f"{V1}/section-properties", json=body)
    assert r.status_code == 200
    assert r.json()["detected"] is None


def test_the_example_goes_through_b633_by_itself_and_asks_for_its_inputs() -> None:
    r = client.post(f"{V1}/bending", json=custom_bending_body(neutral_axis=None))
    assert r.status_code == 422  # B.6.3.3 needs the typed neutral-axis inputs
    assert "B.6.3.3" in r.text and "unequal flanges" in r.text
    ok = client.post(f"{V1}/bending", json=custom_bending_body())
    assert ok.status_code == 200
    out = ok.json()
    assert out["max_strain"] is not None
    assert out["symmetry_used"] is False
    assert out["symmetry_source"] == "detected from the drawing"
    assert out["section_type_matches"] is True
    assert out["detected_section"]["shape"] == "I-section"
    assert any("B.6.3.3 applies" in n for n in out["notes"])
    steps = {step["symbol"]: step for step in out["trace"]}
    assert steps["sym_axis"]["value"] == 0.0
    assert steps["sym_axis"]["source"]["kind"] == "derived"


def test_a_typed_symmetry_overrides_the_drawing_in_the_api() -> None:
    out = client.post(
        f"{V1}/bending", json=custom_bending_body(neutral_axis=None, symmetric_about_axis=True)
    ).json()
    assert out["max_strain"] is None
    assert out["symmetry_used"] is True and out["symmetry_source"] == "typed by you"
    assert out["detected_section"]["symmetric_about_y"] is False
    assert any("Your choice is used" in n for n in out["notes"])
    assert "sym_axis [your choice]" in {step["symbol"] for step in out["trace"]}


def test_a_typed_section_type_overrides_the_detected_shape_in_the_api() -> None:
    out = client.post(
        f"{V1}/bending", json=custom_bending_body(section_type="rectangular hollow section")
    ).json()
    assert out["section_type_matches"] is False
    assert out["detected_section"]["shape"] == "I-section"
    assert any("look like an I-section" in n for n in out["notes"])


def test_template_and_plain_bending_have_no_detection_fields() -> None:
    for body in (template_bending_body(), bending_body()):
        out = client.post(f"{V1}/bending", json=body).json()
        assert out["detected_section"] is None
        assert out["symmetry_used"] is None and out["symmetry_source"] is None
        assert out["section_type_matches"] is None


def test_compression_reports_the_detection_of_a_custom_section() -> None:
    body = compression_body(custom_section={"nodes": CUSTOM_NODES, "links": CUSTOM_LINKS})
    out = client.post(f"{V1}/compression", json=body).json()
    assert out["detected_section"]["shape"] == "I-section"
    assert any("Detected from your nodes and links" in n for n in out["notes"])
    plain = client.post(f"{V1}/compression", json=compression_body()).json()
    assert plain["detected_section"] is None
    assert plain["resistance"] == out["resistance"]  # the drawing is not an input


# --- B.6.4.1: combined bending and axial compression (rectangular hollow sections) -------------


def combined_geometry(k_web: float, k_flange: float, t: float = 6) -> dict[str, object]:
    return rhs_template(h=150, b=100, t=t, r_o=12, k_sigma={"web": k_web, "flange": k_flange})


def combined_body(designation: str = "1.4307", **changes: object) -> dict[str, object]:
    """RHS 150 x 100 x 6 (A typed 2800): compression k_σ 4, bending y k_σ web 23.9, z k_σ 4."""
    body: dict[str, object] = {
        "material": material(designation),
        "section_type": "rectangular hollow section",
        "geometry": combined_geometry(4.0, 4.0),
        "omega": OMEGA,
        "poisson_ratio": NU,
        "area": 2800,
        "gamma_m0": GAMMA_M0,
        "n_ed": 300_000,
        "m_y_ed": 10e6,
        "m_z_ed": 5e6,
        "bending_y": {
            "geometry": combined_geometry(23.9, 4.0),
            "w_el": 150_000,
            "w_pl": 190_000,
            "lambda_lt": 0.1,
        },
        "bending_z": {
            "geometry": combined_geometry(4.0, 4.0),
            "w_el": 100_000,
            "w_pl": 120_000,
            "lambda_lt": 0.1,
        },
    }
    return {**body, **changes}


def test_combined_biaxial_returns_b23_and_the_verdict_with_its_label() -> None:
    r = client.post(f"{V1}/combined", json=combined_body())
    assert r.status_code == 200
    out = r.json()
    assert (out["formula"], out["formula_label"]) == ("b23", "B.23")
    assert out["n_csm"] == pytest.approx(300_000 / out["compression"]["resistance"])
    assert out["a_w"] == 0.5 and out["a_f"] == pytest.approx(1000 / 2800)
    assert out["alpha_csm"] == pytest.approx(1.66 / (1 - 1.13 * out["n_csm"] ** 2))
    assert out["satisfied"] is (out["criterion"] <= 1)
    assert "Annex B criterion alone" in out["verdict_label"]
    assert out["lambda_p_cs"] == out["compression"]["slenderness"]["value"]
    assert (out["b"], out["h"], out["t"]) == (100, 150, 6)
    assert out["bending_y"]["formula_label"] == "B.20" and out["bending_z"]["resistance"] > 0
    assert out["trace"][-1]["symbol"] == "criterion (B.23)"
    assert all(step["source"] and step["latex"] for step in out["trace"])
    curves = out["curves"]
    assert curves["y_curve"][0] == {"x": 0.0, "y": 1.0} and curves["contour"] is not None
    assert {"x": 0.8, "y": pytest.approx(5.997109, abs=1e-5)} in curves["alpha_curve"]


def test_combined_uniaxial_needs_only_that_axis() -> None:
    body = combined_body(m_z_ed=0, bending_z=None)
    out = client.post(f"{V1}/combined", json=body).json()
    assert out["formula"] == "b21" and out["bending_z"] is None and out["m_n_z_rd"] is None
    body = combined_body(m_y_ed=0, bending_y=None)
    assert client.post(f"{V1}/combined", json=body).json()["formula"] == "b22"


def test_combined_n_csm_of_one_or_more_is_not_satisfied_with_a_reason_not_a_422() -> None:
    out = client.post(f"{V1}/combined", json=combined_body(n_ed=900_000)).json()
    assert out["n_csm"] > 1
    assert out["satisfied"] is False and out["criterion"] is None
    assert out["m_n_y_rd"] is None and "alone reaches" in out["reason"]


def test_combined_refusals_are_422_with_an_error_type() -> None:
    tension = client.post(f"{V1}/combined", json=combined_body(n_ed=-1000))
    assert tension.status_code == 422 and tension.json()["error_type"] == "NotApplicableError"
    for shape, error in (
        ("channel", "NotApplicableError"),
        ("T-section", "NotApplicableError"),
        ("angle", "NotApplicableError"),
    ):
        r = client.post(f"{V1}/combined", json=combined_body(section_type=shape))
        assert r.status_code == 422 and r.json()["error_type"] == error, shape
    missing = client.post(f"{V1}/combined", json=combined_body(bending_z=None))
    assert missing.status_code == 422 and "M_z,Ed is not zero" in missing.json()["detail"]


def test_combined_every_input_outside_annex_b_is_required() -> None:
    for name in ("area", "gamma_m0", "omega", "n_ed", "m_y_ed", "m_z_ed"):
        body = combined_body()
        del body[name]
        r = client.post(f"{V1}/combined", json=body)
        assert r.status_code == 422 and name in r.text, name


def test_combined_contract_equals_service() -> None:
    from stainless_csm.sections.templates import PlateRole

    def geometry(kw: float, kf: float) -> services.GeometryForm:
        return services.GeometryForm(
            services.GeometryKind.TEMPLATE,
            shape=SectionType.RHS,
            h=150,
            b=100,
            t=6,
            r_o=12,
            k_sigma={PlateRole.WEB: kw, PlateRole.FLANGE: kf},
        )

    form = services.CombinedForm(
        SectionType.RHS,
        services.DeformationForm(geometry(4.0, 4.0), OMEGA, NU),
        2800.0,
        GAMMA_M0,
        300_000.0,
        10e6,
        5e6,
        services.CombinedAxisForm(geometry(23.9, 4.0), 150_000.0, 190_000.0, 0.1),
        services.CombinedAxisForm(geometry(4.0, 4.0), 100_000.0, 120_000.0, 0.1),
    )
    model = CSMBilinearModel(services.build_material(services.MaterialForm("1.4307", E)))
    outcome = services.run_combined(model, form)
    result = outcome.result
    api = client.post(f"{V1}/combined", json=combined_body()).json()
    assert api["n_csm"] == result.n_csm
    assert api["criterion"] == result.criterion
    assert api["satisfied"] == result.satisfied
    assert api["m_n_y_rd"] == result.m_n_y_rd and api["m_n_z_rd"] == result.m_n_z_rd
    assert api["alpha_csm"] == result.alpha
    assert api["compression"]["resistance"] == outcome.compression.result.resistance
    assert [step["symbol"] for step in api["trace"]] == [s.symbol for s in outcome.trace]
    assert [step["value"] for step in api["trace"]] == [s.value for s in outcome.trace]


def test_no_emoji_in_the_combined_response() -> None:
    text = client.post(f"{V1}/combined", json=combined_body()).text
    assert not any(ord(ch) > 0x1F000 for ch in text)


# --- B.6.4.2: combined loading, I-sections --------------------------------------------------


def combined_i_body(**changes: object) -> dict[str, object]:
    """Rolled I 200 x 100 x 5.6 x 8.5, r 12, 1.4301 (A typed 2848 mm2); k_sigma values are typed."""

    def axis(k_web: float, w_el: float, w_pl: float) -> dict[str, object]:
        return {
            "geometry": i_template(k_sigma={"web": k_web, "flange": 0.43}),
            "w_el": w_el,
            "w_pl": w_pl,
            "lambda_lt": 0.1,
        }

    body: dict[str, object] = {
        "material": material("1.4301"),
        "section_type": "I-section",
        "geometry": i_template(),
        "omega": OMEGA,
        "poisson_ratio": NU,
        "area": 2848,
        "gamma_m0": GAMMA_M0,
        "n_ed": 200_000,
        "m_y_ed": 10e6,
        "m_z_ed": 1e6,
        "bending_y": axis(23.9, 194_300, 220_600),
        "bending_z": axis(23.9, 28_387, 43_935),
    }
    return {**body, **changes}


def test_combined_i_section_biaxial_b23_with_i_section_exponents() -> None:
    r = client.post(f"{V1}/combined", json=combined_i_body())
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["formula"] == "b23"
    # a = (2848 - 2 x 100 x 8.5) / 2848 = 1148 / 2848 = 0.403090 (below the cap)
    assert out["a"] == pytest.approx(1148 / 2848) and out["a_w"] is None and out["a_f"] is None
    assert out["alpha_csm"] == 2.0
    assert out["alpha_csm_z"] == pytest.approx(max(5 * out["n_csm"], 1.0))
    assert (out["b"], out["h"], out["t"]) == (100, None, 8.5)
    assert "Annex B criterion alone" in out["verdict_label"]
    assert out["trace"][-1]["symbol"] == "criterion (B.23)"
    assert out["curves"]["z_curve"] is not None and out["curves"]["contour"] is not None


def test_combined_i_section_uniaxial_formulas() -> None:
    y = client.post(f"{V1}/combined", json=combined_i_body(m_z_ed=0, bending_z=None)).json()
    assert y["formula"] == "b25"
    low = combined_i_body(m_y_ed=0, bending_y=None, n_ed=100_000)
    assert client.post(f"{V1}/combined", json=low).json()["formula"] == "b26"
    high = combined_i_body(m_y_ed=0, bending_y=None, n_ed=400_000)
    assert client.post(f"{V1}/combined", json=high).json()["formula"] == "b27"


def test_combined_i_section_n_csm_of_one_or_more_is_not_satisfied() -> None:
    out = client.post(f"{V1}/combined", json=combined_i_body(n_ed=900_000)).json()
    assert (
        out["satisfied"] is False and out["criterion"] is None and "alone reaches" in out["reason"]
    )


def test_combined_i_section_typed_flange_values_win_and_are_needed_without_a_template() -> None:
    out = client.post(f"{V1}/combined", json=combined_i_body(i_t_f=9.0)).json()
    assert out["t"] == 9.0 and any("Your value is used" in n for n in out["notes"])
    plates = {
        "kind": "plates",
        "plates": [{"label": "web", "role": "web", "width": 159, "thickness": 5.6, "k_sigma": 4.0}],
    }
    r = client.post(f"{V1}/combined", json=combined_i_body(geometry=plates))
    assert r.status_code == 422 and "please give b, t_f" in r.json()["detail"]


# --- B.6.4.3: combined loading, circular hollow sections ------------------------------------


def combined_chs_body(d: float = 100, t: float = 2.5, **changes: object) -> dict[str, object]:
    """CHS d x t, 1.4307 (A = pi d t typed, W_el 30e3 and W_pl 40e3 typed); M_Ed as one moment."""
    geometry = {"kind": "chs", "d": d, "t": t}
    body: dict[str, object] = {
        "material": material("1.4307"),
        "section_type": "circular hollow section",
        "geometry": geometry,
        "omega": OMEGA,
        "poisson_ratio": NU,
        "area": math.pi * d * t,
        "gamma_m0": GAMMA_M0,
        "n_ed": 100_000,
        "m_ed": 3e6,
        "bending": {"geometry": geometry, "w_el": 30_000, "w_pl": 40_000, "lambda_lt": 0.1},
    }
    return {**body, **changes}


def test_combined_chs_b28_with_the_curves_and_the_verdict_label() -> None:
    # hand values in tests/test_combined.py (stocky, lambda_c,cs = 0.18627): n = 0.595883,
    # M_csm,c,Rd = 8 293 126, M_N = 4 853 652, criterion 0.618091
    r = client.post(f"{V1}/combined", json=combined_chs_body())
    assert r.status_code == 200, r.text
    out = r.json()
    assert out["formula"] == "b28" and out["formula_label"] == "B.28"
    assert out["lambda_p_cs"] == pytest.approx(0.18627, abs=1e-5)
    assert out["n_csm"] == pytest.approx(0.595883, abs=1e-6)
    assert out["m_n_rd"] == pytest.approx(4_853_652, rel=1e-6)
    assert out["criterion"] == pytest.approx(0.618091, abs=1e-6) and out["satisfied"] is True
    assert out["m_ed"] == 3e6 and out["m_y_ed"] is None and out["m_z_ed"] is None
    assert out["b"] is None and out["h"] is None and out["t"] is None
    assert out["bending"]["resistance"] == pytest.approx(8_293_126.1, rel=1e-6)
    assert out["bending_y"] is None and out["bending_z"] is None
    assert "Annex B criterion alone" in out["verdict_label"]
    curves = out["curves"]
    assert curves["chs_b28"][0] == {"x": 0.0, "y": 1.0} and curves["chs_b29"][-1] == {
        "x": 1.0,
        "y": 0.0,
    }
    assert curves["alpha_curve"] == [] and curves["y_curve"] is None
    assert [s["symbol"] for s in out["trace"]][-1] == "criterion (B.28)"


def test_combined_chs_b29_for_a_slender_tube_and_the_resultant_of_two_moments() -> None:
    # d 150, t 1: lambda_c,cs = 0.36072 > 0.27: B.29;
    # 40 000 / 87 024.44 + 2e6 / 5 540 148.2 = 0.820642
    single = client.post(
        f"{V1}/combined", json=combined_chs_body(150, 1.0, n_ed=40_000, m_ed=2e6)
    ).json()
    assert single["formula"] == "b29" and single["criterion"] == pytest.approx(0.820642, abs=1e-6)
    pair = client.post(
        f"{V1}/combined",
        json=combined_chs_body(150, 1.0, n_ed=40_000, m_ed=None, m_y_ed=1.2e6, m_z_ed=1.6e6),
    ).json()
    assert pair["criterion"] == pytest.approx(single["criterion"]) and pair["m_ed"] == 2e6
    assert pair["m_y_ed"] == 1.2e6
    assert any("rotational symmetry" in n for n in pair["notes"])
    derived = [s for s in pair["trace"] if s["symbol"] == "M_Ed"]
    assert derived and derived[0]["source"]["kind"] == "derived"


def test_combined_chs_n_csm_of_one_or_more_is_not_satisfied_with_a_reason() -> None:
    out = client.post(f"{V1}/combined", json=combined_chs_body(n_ed=900_000)).json()
    assert out["formula"] == "b28" and out["satisfied"] is False
    assert out["criterion"] is None and out["m_n_rd"] is None and "alone reaches" in out["reason"]


def test_combined_chs_refusals_are_422() -> None:
    both = client.post(f"{V1}/combined", json=combined_chs_body(m_y_ed=1e6, m_z_ed=0))
    assert both.status_code == 422 and both.json()["error_type"] == "InvalidSectionError"
    assert "not both" in both.json()["detail"]
    neither = combined_chs_body()
    del neither["m_ed"]
    assert client.post(f"{V1}/combined", json=neither).status_code == 422
    tension = client.post(f"{V1}/combined", json=combined_chs_body(n_ed=-1))
    assert tension.json()["error_type"] == "NotApplicableError"
    no_bending = client.post(f"{V1}/combined", json=combined_chs_body(bending=None))
    assert no_bending.status_code == 422 and "bending inputs" in no_bending.json()["detail"]
    # the other sections still need both moments
    rhs = combined_body()
    del rhs["m_y_ed"]
    r = client.post(f"{V1}/combined", json=rhs)
    assert r.status_code == 422 and "m_y_ed" in r.text


def test_combined_chs_contract_equals_service() -> None:
    geometry = services.GeometryForm(services.GeometryKind.CHS, d=100, t=2.5)
    form = services.CombinedForm(
        SectionType.CHS,
        services.DeformationForm(geometry, OMEGA, NU),
        math.pi * 100 * 2.5,
        GAMMA_M0,
        100_000.0,
        None,
        None,
        m_ed=3e6,
        bending=services.CombinedAxisForm(geometry, 30_000.0, 40_000.0, 0.1),
    )
    model = CSMBilinearModel(services.build_material(services.MaterialForm("1.4307", E)))
    outcome = services.run_combined(model, form)
    api = client.post(f"{V1}/combined", json=combined_chs_body()).json()
    assert api["n_csm"] == outcome.result.n_csm
    assert api["criterion"] == outcome.result.criterion
    assert api["m_n_rd"] == outcome.result.m_n_rd
    assert outcome.bending is not None
    assert api["bending"]["resistance"] == outcome.bending.result.design_resistance
    assert [step["symbol"] for step in api["trace"]] == [s.symbol for s in outcome.trace]
    assert [step["value"] for step in api["trace"]] == [s.value for s in outcome.trace]
    assert not any(ord(ch) > 0x1F000 for ch in json.dumps(api, ensure_ascii=False))


# --- B.1 to B.3: the decision path on every result, the summary, Table 8.3 --------------------


def without_material(body: dict[str, object]) -> dict[str, object]:
    return {k: v for k, v in body.items() if k not in ("material", "graph_view")}


def test_every_result_endpoint_carries_the_decision_path() -> None:
    cases = {
        "tension": tension_body(),
        "compression": compression_body(),
        "bending": bending_body(),
        "combined": combined_body(),
    }
    for name, body in cases.items():
        out = client.post(f"{V1}/{name}", json=body).json()
        path = out["decision_path"]
        assert len(path) >= 2, name
        for step in path:
            assert set(step) == {"question", "answer", "clause", "source"}
            assert step["question"] and step["answer"] and step["clause"]
            assert step["source"]["kind"] == "code"
            assert step["source"]["citation"].startswith("EN 1993-1-4:2025")


def test_the_decision_path_names_the_branch_the_engine_took() -> None:
    tension = client.post(f"{V1}/tension", json=tension_body()).json()
    assert tension["decision_path"][1]["clause"] == "B.6.1(1), B.14"
    assert tension["decision_path"][1]["answer"].startswith("The fixed limit 15")
    comp = client.post(f"{V1}/compression", json=compression_body()).json()
    assert comp["formula_label"] == "B.16"
    assert comp["decision_path"][-1]["clause"] == "B.6.2(1), B.16"
    slender = client.post(
        f"{V1}/compression",
        json=compression_body(geometry={"kind": "plates", "plates": [plate_input("web", 250, 3)]}),
    ).json()
    assert slender["decision_path"][-1]["clause"] == "B.6.2(1), B.15"
    b18 = client.post(f"{V1}/bending", json=bending_body(lambda_lt=0.3, m_c_rd=30e6)).json()
    clauses = [step["clause"] for step in b18["decision_path"]]
    assert "B.6.3.1(2), B.18" in clauses
    combined = client.post(f"{V1}/combined", json=combined_body()).json()
    assert combined["formula_label"] == "B.23"
    assert combined["decision_path"][0]["question"].startswith("In compression: ")
    assert combined["decision_path"][-1]["clause"] == "B.23"


def summary_body(**changes: object) -> dict[str, object]:
    body: dict[str, object] = {
        "material": material(),
        "tension": tension_body()["tension"],
        "compression": without_material(compression_body()),
        "bending": [without_material(bending_body())],
        "combined": without_material(combined_body()),
        "member_type": "cold_formed_rhs",
        "member_lambda_major": 0.25,
        "member_lambda_minor": 0.25,
    }
    return {**body, **changes}


def test_summary_every_case_computed_and_named_per_b3() -> None:
    r = client.post(f"{V1}/summary", json=summary_body())
    assert r.status_code == 200
    out = r.json()
    assert set(out) == {"material", "cases", "scope", "notes"}
    cases = {c["key"]: c for c in out["cases"]}
    assert list(cases) == ["tension", "compression", "bending-major", "combined"]
    assert {c["status"] for c in cases.values()} == {"computed"}
    names = {
        key: [(x["replaces"], x["equals"], x["formula"]) for x in c["resistances"]]
        for key, c in cases.items()
    }
    assert names["tension"] == [("N_t,Rd", "N_csm,t,Rd", "B.1")]
    assert names["compression"] == [("N_c,Rd", "N_csm,c,Rd", "B.2")]
    assert names["bending-major"] == [("M_c,Rd", "M_csm,c,Rd", "B.3")]
    assert names["combined"] == []
    # the numbers are the endpoints' own
    assert cases["tension"]["resistances"][0]["value"] == pytest.approx(
        client.post(f"{V1}/tension", json=tension_body()).json()["resistance"]
    )
    assert cases["compression"]["resistances"][0]["value"] == pytest.approx(
        client.post(f"{V1}/compression", json=compression_body()).json()["resistance"]
    )
    assert cases["bending-major"]["resistances"][0]["unit"] == "N mm"
    verdict = cases["combined"]["verdict"]
    direct = client.post(f"{V1}/combined", json=combined_body()).json()
    assert verdict["formula"] == direct["formula_label"] == "B.23"
    assert verdict["satisfied"] is direct["satisfied"]
    assert verdict["clause"] == "B.6.4.1" and "Annex B criterion alone" in verdict["verdict_label"]
    assert all(c["decision_path"] for c in cases.values())


def test_summary_contract_shape_of_a_case_and_of_the_scope() -> None:
    out = client.post(f"{V1}/summary", json=summary_body()).json()
    case = out["cases"][0]
    assert set(case) == {
        "key",
        "label",
        "status",
        "reason",
        "missing",
        "resistances",
        "verdict",
        "decision_path",
        "notes",
    }
    assert set(case["resistances"][0]) == {
        "replaces",
        "equals",
        "formula",
        "clause",
        "value",
        "unit",
    }
    scope = out["scope"]
    assert set(scope) == {"status", "checks", "notes", "trace"}
    assert set(scope["checks"][0]) == {"name", "status", "reason", "clause", "case"}
    assert scope["status"] == "not_checked"  # tension slenderness is never checked
    assert {c["status"] for c in scope["checks"]} <= {"satisfied", "not_satisfied", "not_checked"}
    assert scope["trace"] and scope["trace"][0]["source"]["kind"] == "code"


def test_summary_with_partial_inputs_waits_and_says_what_for() -> None:
    r = client.post(
        f"{V1}/summary", json={"material": material(), "tension": tension_body()["tension"]}
    )
    assert r.status_code == 200
    cases = {c["key"]: c for c in r.json()["cases"]}
    assert cases["tension"]["status"] == "computed"
    for key in ("compression", "bending", "combined"):
        assert cases[key]["status"] == "waiting", key
        assert cases[key]["missing"] and cases[key]["resistances"] == []
    assert "W_el" in cases["bending"]["missing"]
    assert r.json()["scope"]["status"] == "not_checked"


def test_summary_a_gap_inside_a_case_is_waiting_not_an_error() -> None:
    body = summary_body(bending=[without_material(bending_body(lambda_lt=0.3))])
    out = client.post(f"{V1}/summary", json=body).json()
    case = next(c for c in out["cases"] if c["key"] == "bending-major")
    assert case["status"] == "waiting" and case["missing"] == ["M_c,Rd"]


def test_summary_refusals_are_cases_not_errors() -> None:
    body = summary_body(
        tension={**tension_body()["tension"], "has_holes": True},  # type: ignore[dict-item]
        bending=[without_material(bending_body(lambda_lt=0.5))],
    )
    r = client.post(f"{V1}/summary", json=body)
    assert r.status_code == 200
    out = r.json()
    cases = {c["key"]: c for c in out["cases"]}
    assert (
        cases["tension"]["status"] == "not_applicable" and "B.6.1(1)" in cases["tension"]["reason"]
    )
    assert cases["bending-major"]["status"] == "not_applicable"
    assert cases["compression"]["status"] == "computed"
    assert out["scope"]["status"] == "not_satisfied"
    ltb = next(c for c in out["scope"]["checks"] if c["name"].startswith("Lateral-torsional"))
    assert ltb["status"] == "not_satisfied" and ltb["case"] == "bending-major"
    assert "8.3.3.1(3)" in ltb["clause"]


def test_summary_member_limits_follow_table_8_3_and_the_steel_family() -> None:
    # cold-formed RHS: λ̄0 = 0.3 austenitic (1.4307), 0.3 duplex, 0.2 ferritic
    body = summary_body(member_lambda_major=0.25, member_lambda_minor=0.35)
    out = client.post(f"{V1}/summary", json=body).json()
    member = [c for c in out["scope"]["checks"] if c["clause"] == "8.3.2.1(3), Table 8.3"]
    assert [c["status"] for c in member] == ["satisfied", "not_satisfied"]
    ferritic = client.post(
        f"{V1}/summary",
        json=summary_body(
            material={
                "family": "ferritic",
                "fy": 280,
                "fu": 450,
                "elastic_modulus": E,
            },
            member_lambda_minor=0.25,
        ),
    ).json()
    member = [c for c in ferritic["scope"]["checks"] if c["clause"] == "8.3.2.1(3), Table 8.3"]
    assert [c["status"] for c in member] == ["not_satisfied", "not_satisfied"]  # 0.25 > 0.2


def test_summary_without_the_member_inputs_is_not_checked() -> None:
    out = client.post(
        f"{V1}/summary",
        json=summary_body(member_type=None, member_lambda_major=None, member_lambda_minor=None),
    ).json()
    member = [c for c in out["scope"]["checks"] if c["clause"] == "8.3.2.1(3), Table 8.3"]
    assert [c["status"] for c in member] == ["not_checked", "not_checked"]
    assert "member type" in member[0]["reason"]


def test_summary_notes_the_enhanced_strengths() -> None:
    body = summary_body(
        material={
            "family": "austenitic",
            "fy": 260,
            "fu": 540,
            "elastic_modulus": E,
            "enhanced": True,
        }
    )
    out = client.post(f"{V1}/summary", json=body).json()
    assert out["scope"]["notes"][0].startswith("B.3(3)")


def test_summary_rejects_an_unknown_member_type_and_a_missing_material() -> None:
    assert client.post(f"{V1}/summary", json=summary_body(member_type="plastic")).status_code == 422
    assert client.post(f"{V1}/summary", json={"tension": None}).status_code == 422


def test_member_types_are_table_8_3() -> None:
    rows = {r["key"]: r for r in client.get(f"{V1}/member-types").json()}
    assert len(rows) == 8
    i = rows["hot_rolled_welded_i"]
    assert [(x["axis"], x["austenitic"], x["duplex"], x["ferritic"]) for x in i["limits"]] == [
        ("major", 0.2, 0.3, 0.2),
        ("minor", 0.2, 0.3, 0.2),
    ]
    rhs = rows["cold_formed_rhs"]
    assert rhs["label"] == "Cold-formed rectangular hollow sections"
    assert [(x["axis"], x["austenitic"], x["duplex"], x["ferritic"]) for x in rhs["limits"]] == [
        ("any", 0.3, 0.3, 0.2)
    ]


def test_a_missing_input_is_still_the_invalid_section_error_type_of_the_api() -> None:
    r = client.post(f"{V1}/deformation-capacity", json=deformation_body(kind="chs", d=100))
    assert r.status_code == 422 and r.json()["error_type"] == "InvalidSectionError"
