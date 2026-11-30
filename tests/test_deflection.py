"""9.1 and 9.2: the secant modulus (Formulae 9.1, 9.2, Table 9.1) and the 9.1(3) stress limits.

Hand calculations, E = 200 000 N/mm² (an input).

1.4301 (austenitic): f_y = 210, n = 7 (Table 9.1).
  σ_1 = 100: (100/210)^7 = 0.0055522; 0,002 × (200000/100) × 0.0055522 = 0.022209;
             E_s,1 = 200000 / 1.022209 = 195 654.7
  σ_2 = 150: (150/210)^7 = 0.094865; 0,002 × (200000/150) × 0.094865 = 0.252972;
             E_s,2 = 200000 / 1.252972 = 159 620.5
  E_s,ser = (195 654.7 + 159 620.5) / 2 = 177 637.6; E_s,ser/E = 0.88819

1.4462 (duplex): f_y = 450, n = 8.
  σ_1 = 200: (200/450)^8 = 0.0015224; 0,002 × 1000 × 0.0015224 = 0.0030449;
             E_s,1 = 200000 / 1.0030449 = 199 392.9
  σ_2 = 300: (300/450)^8 = 0.039018; 0,002 × (200000/300) × 0.039018 = 0.052025;
             E_s,2 = 200000 / 1.052025 = 190 109.6
  E_s,ser = (199 392.9 + 190 109.6) / 2 = 194 751.2; E_s,ser/E = 0.97376
"""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from helpers import grade_material
from stainless_csm.api.main import create_app
from stainless_csm.core.errors import InvalidSectionError
from stainless_csm.core.trace import source_of
from stainless_csm.csm.deflection import (
    CONSERVATIVE_NOTE,
    CSMDeflection,
    DeflectionInput,
    DeflectionResult,
    secant_modulus,
)


def run(designation: str, s1: float, s2: float, **kw: Any) -> DeflectionResult:
    return CSMDeflection(DeflectionInput(grade_material(designation), s1, s2, **kw)).calculate()


def test_formula_9_2_for_1_4301() -> None:
    assert secant_modulus(100, 210, 200_000, 7) == pytest.approx(195_654.7, rel=1e-6)
    assert secant_modulus(150, 210, 200_000, 7) == pytest.approx(159_620.5, rel=1e-6)


def test_formulae_9_1_and_9_2_for_1_4301() -> None:
    r = run("1.4301", 100, 150)
    assert r.n == 7  # Table 9.1, austenitic
    assert r.e_s_1 == pytest.approx(195_654.7, rel=1e-6)
    assert r.e_s_2 == pytest.approx(159_620.5, rel=1e-6)
    assert r.e_s_ser == pytest.approx(177_637.6, rel=1e-6)
    assert r.ratio == pytest.approx(0.88819, rel=1e-4)
    assert r.deflection is None
    assert r.local_check is None and r.distortional_check is None


def test_formulae_9_1_and_9_2_for_1_4462() -> None:
    r = run("1.4462", 200, 300)
    assert r.n == 8  # Table 9.1, duplex
    assert r.e_s_1 == pytest.approx(199_392.9, rel=1e-6)
    assert r.e_s_2 == pytest.approx(190_109.6, rel=1e-6)
    assert r.e_s_ser == pytest.approx(194_751.2, rel=1e-6)
    assert r.ratio == pytest.approx(0.97376, rel=1e-4)


def test_zero_stress_gives_e_and_a_zero_stress_member_has_ratio_one() -> None:
    # the limit of Formula (9.2) as σ tends to 0 is E
    r = run("1.4301", 0, 0)
    assert r.e_s_1 == r.e_s_2 == r.e_s_ser == 200_000
    assert r.ratio == 1.0


def test_trace_names_each_formula_and_every_step_has_a_source() -> None:
    r = run("1.4301", 100, 150, deflection_e=10)
    steps = {s.symbol: s for s in r.trace}
    for symbol in ("n", "σ_1,Ed,ser", "σ_2,Ed,ser", "E_s,1", "E_s,2", "E_s,ser", "δ_Es"):
        assert symbol in steps
    assert "Formula (9.2)" in source_of(steps["E_s,1"]).citation
    assert "Formula (9.1)" in source_of(steps["E_s,ser"]).citation
    assert "Table 9.1" in source_of(steps["n"]).citation
    assert source_of(steps["δ_Es"]).kind.value == "derived"
    assert source_of(steps["σ_1,Ed,ser"]).kind.value == "input"


def test_deflection_is_the_typed_one_scaled_by_e_over_e_s_ser() -> None:
    # 10 mm × 200000 / 177 637.6 = 11.2589 mm; marked as derived, not printed in the standard
    r = run("1.4301", 100, 150, deflection_e=10)
    assert r.deflection == pytest.approx(11.2589, rel=1e-4)
    assert any("not printed in the standard" in note for note in r.notes)


def test_stresses_above_0_65_fy_carry_the_note_of_9_2() -> None:
    # 0,65 × 210 = 136.5: σ_2 = 150 is above it, σ_1 = 100 is not
    r = run("1.4301", 100, 150)
    note = next(n for n in r.notes if "0,65" in n)
    assert "σ_2,Ed,ser" in note and "σ_1,Ed,ser" not in note
    assert CONSERVATIVE_NOTE in note
    # duplex: 0,65 × 450 = 292.5, so σ_2 = 300 is above it, σ_1 = 200 is not
    r = run("1.4462", 200, 300)
    assert any("0,65" in n for n in r.notes)
    # both below: no such note
    assert not any("0,65" in n for n in run("1.4462", 200, 250).notes)


def test_visual_distortion_local_limit_9_1_3() -> None:
    r = run("1.4301", 100, 150, sigma_com=150, sigma_cr_cs=180, sigma_cr_cs_label="typed")
    # 150 / 180 = 0.8333
    assert r.local_check is not None
    assert r.local_check.ratio == pytest.approx(0.83333, rel=1e-4)
    assert r.local_check.satisfied
    assert r.distortional_check is None
    assert any("σ_cr,dist was not given" in n for n in r.notes)
    r = run("1.4301", 100, 150, sigma_com=150, sigma_cr_cs=140, sigma_cr_cs_label="typed")
    assert r.local_check is not None and not r.local_check.satisfied  # 150/140 = 1.0714


def test_visual_distortion_distortional_limit() -> None:
    # 150 / 140 = 1.0714: above 1
    r = run(
        "1.4301", 100, 150, sigma_com=150, sigma_cr_cs=180, sigma_cr_cs_label="typed",
        sigma_cr_dist=140,
    )  # fmt: skip
    assert r.distortional_check is not None
    assert r.distortional_check.ratio == pytest.approx(1.07143, rel=1e-4)
    assert not r.distortional_check.satisfied
    assert r.local_check is not None and r.local_check.satisfied


@pytest.mark.parametrize(
    "kwargs",
    [
        {"s1": -1, "s2": 10},
        {"s1": 10, "s2": float("nan")},
        {"s1": 10, "s2": 10, "deflection_e": -1.0},
        {"s1": 10, "s2": 10, "sigma_com": 100.0},  # no σ_cr,cs
        {"s1": 10, "s2": 10, "sigma_cr_dist": 100.0},  # no σ_com
    ],
)
def test_bad_inputs_are_refused(kwargs: dict[str, Any]) -> None:
    s1, s2 = kwargs.pop("s1"), kwargs.pop("s2")
    with pytest.raises(InvalidSectionError):
        run("1.4301", s1, s2, **kwargs)


# --- API ------------------------------------------------------------------------------------

client = TestClient(create_app())
URL = "/api/v1/deflection"


def body(designation: str = "1.4301", **changes: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "material": {"designation": designation, "elastic_modulus": 200_000},
        "sigma_1": 100,
        "sigma_2": 150,
    }
    return {**base, **changes}


def test_api_secant_modulus() -> None:
    r = client.post(URL, json=body())
    assert r.status_code == 200
    out = r.json()
    assert out["n"] == 7
    assert out["e_s_ser"] == pytest.approx(177_637.6, rel=1e-6)
    assert out["ratio"] == pytest.approx(0.88819, rel=1e-4)
    assert out["deflection"] is None
    assert out["local_check"] is None
    assert {s["symbol"] for s in out["trace"]} >= {"E_s,1", "E_s,2", "E_s,ser"}
    assert out["decision_path"]


def test_api_duplex_with_deflection() -> None:
    out = client.post(URL, json=body("1.4462", sigma_1=200, sigma_2=300, deflection_e=8)).json()
    assert out["n"] == 8
    # 8 × 200000 / 194 751.2 = 8.2159
    assert out["deflection"] == pytest.approx(8.2159, rel=1e-4)


def test_api_visual_distortion_with_most_slender_plate_b9() -> None:
    # 9.1(4): σ_cr = 4 π² 200000 × 3² / (12 × 0.91 × 250²) = 104.12 N/mm² (plate 250 × 3, k = 4)
    geometry = {
        "kind": "plates",
        "plates": [{"label": "web", "width": 250, "thickness": 3, "k_sigma": 4.0}],
    }
    out = client.post(
        URL, json=body(sigma_com=100, geometry=geometry, poisson_ratio=0.3, sigma_cr_dist=200)
    ).json()
    assert out["slenderness"]["sigma_cr_cs"] == pytest.approx(104.12, rel=1e-4)
    assert out["local_check"]["ratio"] == pytest.approx(0.96044, rel=1e-4)  # 100 / 104.12
    assert out["local_check"]["satisfied"] is True
    assert out["distortional_check"]["ratio"] == pytest.approx(0.5)  # 100 / 200
    assert any("most slender plate" in n for n in out["notes"])


def test_api_visual_distortion_with_typed_sigma_cr() -> None:
    geometry = {"kind": "sigma_cr", "sigma_cr_cs": 120, "family": "flat_plates"}
    out = client.post(URL, json=body(sigma_com=150, geometry=geometry)).json()
    assert out["local_check"]["ratio"] == pytest.approx(1.25)
    assert out["local_check"]["satisfied"] is False


def test_api_visual_distortion_without_a_section_is_422() -> None:
    r = client.post(URL, json=body(sigma_com=100))
    assert r.status_code == 422
    assert r.json()["error_type"] == "InvalidSectionError"


def test_api_negative_stress_is_422() -> None:
    r = client.post(URL, json=body(sigma_1=-5))
    assert r.status_code == 422
    assert r.json()["error_type"] == "InvalidSectionError"
