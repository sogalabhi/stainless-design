"""5.1.2.3, Tables 5.3 and 5.4: f_ya and f_ua of cold-formed sections, for B.3(3).

Hand calculation (E = 200 000, custom basic material, see the formulas of Table 5.3):

  press braked, austenitic f_y 210, f_u 500, t 3, r 6, n_c 2, A 800, elongation 0,45:
    eps_p0.2 = 0,002 + 210/200000 = 0,00305; eps_u = min(1 - 210/500; 0,45) = 0,45 (cap binds)
    n_p = ln(0,42) / ln(0,00305/0,45) = 0,173705
    eps_c = 3 / (2 (12 + 3)) = 0,1; f_yc = 0,85 x 210 x (0,1/0,00305 + 1)^0,173705 = 328,995
    A_c = 2 pi (3/4) (12 + 3) = 70,6858; f_ya = (328,995 A_c + 210 (800 - A_c)) / 800 = 220,514
    f_ua = f_ya / (0,2 + 185 f_ya / E) = 545,860
  RHS duplex f_y 450, f_u 650, t 4, r 8, b 50, h 100, A 1100, elongation 0,20 -> f_ya 501,654
  CHS austenitic d 100, t 3 -> f_yCHS 244,165; ferritic f_y 250, f_u 450, d 60, t 2 -> 276,348
"""

import pytest

from stainless_csm import services
from stainless_csm.core.enums import StainlessFamily
from stainless_csm.core.errors import InvalidMaterialError, MissingInputError
from stainless_csm.data.repository import cold_formed_parameters
from stainless_csm.material_models.csm_bilinear import CSMBilinearModel
from stainless_csm.materials.cold_formed import ColdFormedProduct as Product

E200 = 200_000.0


def cold(product: Product, **fields: object) -> services.ColdFormedForm:
    return services.ColdFormedForm(product, **fields)  # type: ignore[arg-type]


def build(
    family: StainlessFamily, fy: float, fu: float, form: services.ColdFormedForm
) -> services.Material:
    return services.build_material(services.MaterialForm(None, E200, family, fy, fu, False, form))


def press(**changes: object) -> services.ColdFormedForm:
    fields: dict[str, object] = {
        "thickness": 3.0,
        "elongation_after_fracture": 0.45,
        "area": 800.0,
        "corner_radius": 6.0,
        "corners": 2,
    }
    fields.update(changes)
    return cold(Product.PRESS_BRAKED, **fields)


def step(material: services.Material, symbol: str) -> float:
    return next(s.value for s in material.derivation if s.symbol == symbol)


def test_the_table_parameters_are_data() -> None:
    p = cold_formed_parameters()
    assert (p.enhancement_factor, p.proof_strain_offset) == (0.85, 0.002)
    assert p.flat_strain_thickness_divisor == 900
    assert (p.fua_constant[StainlessFamily.FERRITIC], p.fua_slope[StainlessFamily.FERRITIC]) == (
        0.46,
        145,
    )


def test_press_braked_austenitic_by_hand() -> None:
    m = build(StainlessFamily.AUSTENITIC, 210.0, 500.0, press())
    assert step(m, "ε_p0.2") == pytest.approx(0.00305)
    assert step(m, "ε_u,cf") == pytest.approx(0.45)
    assert step(m, "n_p") == pytest.approx(0.173705, abs=1e-6)
    assert step(m, "ε_c") == pytest.approx(0.1)
    assert step(m, "f_yc") == pytest.approx(328.995, abs=1e-3)
    assert step(m, "A_c") == pytest.approx(70.6858, abs=1e-4)
    assert step(m, "f_yf") == pytest.approx(210.0)
    assert m.fy == pytest.approx(220.514, abs=1e-3)
    assert m.fu == pytest.approx(545.860, abs=1e-3)
    assert m.cold_formed is not None and (m.cold_formed.basic_fy, m.cold_formed.basic_fu) == (
        210.0,
        500.0,
    )
    assert "5.1.2.3" in m.source


def test_the_working_heads_the_model_trace() -> None:
    m = build(StainlessFamily.AUSTENITIC, 210.0, 500.0, press())
    trace = list(CSMBilinearModel(m).trace)
    symbols = [s.symbol for s in trace]
    assert symbols[:2] == ["f_y [basic]", "f_u [basic]"]
    assert symbols.index("f_ya") < symbols.index("f_ua") < len(symbols) - 1
    assert len(symbols) == len(set(symbols))
    assert next(s for s in trace if s.symbol == "f_ua").source.citation.endswith("Table 5.4")


def test_rhs_duplex_by_hand() -> None:
    form = cold(
        Product.RHS,
        thickness=4.0,
        elongation_after_fracture=0.20,
        area=1100.0,
        corner_radius=8.0,
        b=50.0,
        h=100.0,
    )
    m = build(StainlessFamily.DUPLEX, 450.0, 650.0, form)
    assert step(m, "ε_u,cf") == pytest.approx(0.20)  # 1 - 450/650 = 0,308 is capped
    assert step(m, "f_yc") == pytest.approx(519.178, abs=1e-3)
    assert step(m, "ε_f") == pytest.approx(0.048692, abs=1e-6)
    assert step(m, "f_yf") == pytest.approx(486.653, abs=1e-3)
    assert step(m, "A_c") == pytest.approx(507.327, abs=1e-3)
    assert m.fy == pytest.approx(501.654, abs=1e-3)
    assert m.fu == pytest.approx(755.469, abs=1e-3)


def test_chs_austenitic_and_ferritic_by_hand() -> None:
    aus = build(
        StainlessFamily.AUSTENITIC,
        210.0,
        500.0,
        cold(Product.CHS, thickness=3.0, elongation_after_fracture=0.45, d=100.0),
    )
    assert step(aus, "ε_CHS") == pytest.approx(0.0154639, abs=1e-7)
    assert step(aus, "f_yCHS") == pytest.approx(244.165, abs=1e-3)
    assert (aus.fy, aus.fu) == (pytest.approx(244.165, abs=1e-3), pytest.approx(573.356, abs=1e-3))
    fer = build(
        StainlessFamily.FERRITIC,
        250.0,
        450.0,
        cold(Product.CHS, thickness=2.0, elongation_after_fracture=0.20, d=60.0),
    )
    assert step(fer, "ε_u,cf") == pytest.approx(0.2)  # 0,6 (1 - 250/450) = 0,267 is capped
    assert fer.fy == pytest.approx(276.348, abs=1e-3)
    assert fer.fu == pytest.approx(418.486, abs=1e-3)  # constants 0,46 and 145 of Table 5.4


def test_the_limit_f_y_c_not_above_f_u_is_applied_and_said() -> None:
    m = build(
        StainlessFamily.AUSTENITIC,
        210.0,
        500.0,
        press(corner_radius=0.0, elongation_after_fracture=0.2),
    )
    # the formula gives 514,589 for f_yc; it is limited to f_u = 500
    assert step(m, "f_yc") == pytest.approx(500.0)
    fyc = next(s for s in m.derivation if s.symbol == "f_yc")
    assert "limited" in fyc.description and "514.589" in fyc.substituted
    assert m.fy == pytest.approx(215.125, abs=1e-3)
    assert m.fu == pytest.approx(539.173, abs=1e-3)


def test_nothing_is_assumed() -> None:
    def missing(form: services.ColdFormedForm) -> tuple[str, ...]:
        with pytest.raises(MissingInputError) as error:
            build(StainlessFamily.AUSTENITIC, 210.0, 500.0, form)
        return error.value.missing

    assert missing(press(elongation_after_fracture=None))[0].startswith("the elongation")
    assert missing(press(area=None)) == ("the gross area A",)
    assert missing(press(corner_radius=None)) == ("r",)
    assert missing(press(corners=None)) == ("n_c",)
    assert missing(
        cold(
            Product.RHS, thickness=4.0, elongation_after_fracture=0.2, area=900.0, corner_radius=8.0
        )
    ) == ("b", "h")
    assert missing(cold(Product.CHS, thickness=3.0, elongation_after_fracture=0.45)) == ("d",)


def test_the_radius_two_t_is_an_explicit_choice() -> None:
    chosen = build(
        StainlessFamily.AUSTENITIC,
        210.0,
        500.0,
        press(corner_radius=None, bend_radius_as_2t=True),
    )
    typed = build(StainlessFamily.AUSTENITIC, 210.0, 500.0, press(corner_radius=6.0))
    assert chosen.fy == pytest.approx(typed.fy)  # 2 t = 6
    assert "2 t" in next(s for s in chosen.derivation if s.symbol == "r").description


def test_a_grade_gives_the_basic_values_and_both_ways_together_are_refused() -> None:
    m = services.build_material(
        services.MaterialForm("1.4301", E200, cold_formed=press(elongation_after_fracture=0.45))
    )
    basic = services.GradeRepository.load_default().get("1.4301")
    assert step(m, "f_y [basic]") == basic.fy and step(m, "f_u [basic]") == basic.fu
    assert next(s for s in m.derivation if s.symbol == "f_y [basic]").source.citation.endswith(
        "1.4301"
    )
    assert m.family is basic.family and m.fy > basic.fy
    with pytest.raises(InvalidMaterialError, match="not both"):
        services.build_material(
            services.MaterialForm(
                None, E200, StainlessFamily.AUSTENITIC, 210.0, 500.0, True, press()
            )
        )


def test_the_summary_note_says_computed() -> None:
    form = services.MaterialForm(
        None, E200, StainlessFamily.AUSTENITIC, 210.0, 500.0, False, press()
    )
    material = services.build_material(form)
    out = services.run_summary(CSMBilinearModel(material), services.SummaryForm(form))
    notes = out.scope.notes
    assert notes[0].startswith("B.3(3):") and "computed from 5.1.2.3" in notes[0]
    assert "220.5" in notes[0] and "545.9" in notes[0]
    assert any("heat" in n for n in notes) and not any("Annex B does not check" in n for n in notes)


def test_api_round_trip() -> None:
    from fastapi.testclient import TestClient

    from stainless_csm.api.main import app

    client = TestClient(app)
    material = {
        "family": "austenitic",
        "fy": 210.0,
        "fu": 500.0,
        "elastic_modulus": E200,
        "cold_formed": {
            "product": "press_braked",
            "thickness": 3.0,
            "elongation_after_fracture": 0.45,
            "area": 800.0,
            "corner_radius": 6.0,
            "corners": 2,
        },
    }
    out = client.post("/api/v1/material-model", json={"material": material})
    assert out.status_code == 200, out.text
    body = out.json()
    assert body["material"]["fy"] == pytest.approx(220.514, abs=1e-3)
    assert body["material"]["fu"] == pytest.approx(545.860, abs=1e-3)
    assert body["material"]["basic_fy"] == 210.0
    assert body["material"]["cold_formed_product"] == "press braked section"
    assert any(s["symbol"] == "f_ya" for s in body["trace"])
    gap = {**material, "cold_formed": {**material["cold_formed"], "area": None}}
    bad = client.post("/api/v1/material-model", json={"material": gap})
    assert bad.status_code >= 400 and "gross area" in bad.text
    both = {**material, "enhanced": True}
    assert client.post("/api/v1/material-model", json={"material": both}).status_code >= 400
