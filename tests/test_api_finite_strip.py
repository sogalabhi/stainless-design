"""The finite strip route of B.5.2(2) through the services and the API (sigma_cr_method)."""

import math

import pytest
from fastapi.testclient import TestClient

from stainless_csm.api.main import create_app

pytestmark = [
    pytest.mark.slow,
    pytest.mark.filterwarnings(
        "ignore:Conversion of an array with ndim > 0 to a scalar:DeprecationWarning"
    ),
]

client = TestClient(create_app())
V1 = "/api/v1"
MATERIAL = {"designation": "1.4307", "elastic_modulus": 200_000}  # f_y = 210 (Table 5.1)


def i_300(**changes: object) -> dict[str, object]:
    """The I-section 300 x 200 x 4 x 6 of the pyCUFSM spike: sigma_cr,cs = 209.2 N/mm2 in
    compression (CUFSM), against 139.5 by B.9 for the web with k_sigma = 4."""
    return {
        "kind": "template",
        "shape": "I-section",
        "fabrication": "rolled",
        "h": 300,
        "b": 200,
        "t_w": 4,
        "t_f": 6,
        "r": 0,
        "sigma_cr_method": "finite_strip",
        **changes,
    }


def compression(geometry: dict[str, object]) -> dict[str, object]:
    return {
        "material": MATERIAL,
        "geometry": geometry,
        "omega": 15,
        "poisson_ratio": 0.3,
        "area": 2_976,
        "gamma_m0": 1.1,
    }


def bending(geometry: dict[str, object], axis: str = "major") -> dict[str, object]:
    return {
        "material": MATERIAL,
        "geometry": geometry,
        "omega": 15,
        "poisson_ratio": 0.3,
        "section_type": "I-section",
        "axis": axis,
        "w_el": 300_000,
        "w_pl": 340_000,
        "gamma_m0": 1.1,
        "lambda_lt": 0.15,
    }


def test_compression_takes_sigma_cr_cs_from_the_signature_curve_without_k_sigma() -> None:
    r = client.post(f"{V1}/compression", json=compression(i_300()))
    assert r.status_code == 200, r.text
    slender = r.json()["slenderness"]
    assert slender["source"] == "finite_strip"
    assert slender["sigma_cr_cs"] == pytest.approx(209.2, rel=0.01)
    assert slender["value"] == pytest.approx(math.sqrt(210 / slender["sigma_cr_cs"]), rel=1e-9)
    assert slender["plates"] == []
    curve = slender["signature"]
    assert curve["load_case"] == "compression"
    assert len(curve["half_wavelengths"]) == len(curve["critical_stresses"]) > 10
    used = [m for m in curve["minima"] if m["used"]]
    assert len(used) == 1 and used[0]["critical_stress"] == slender["sigma_cr_cs"]
    assert used[0]["half_wavelength"] <= curve["local_scale_limit"]
    # the working names the method and the limit of no mode split
    trace = {step["symbol"]: step for step in r.json()["trace"]}
    assert "ℓ_cr,cs" in trace and "finite strip" in trace["σ_cr,cs"]["description"]
    assert any("No split into global" in note for note in r.json()["notes"])


def test_bending_buckles_the_section_under_bending_stresses() -> None:
    squeezed = client.post(f"{V1}/compression", json=compression(i_300())).json()
    bent = client.post(f"{V1}/bending", json=bending(i_300()))
    assert bent.status_code == 200, bent.text
    slender = bent.json()["slenderness"]
    assert slender["signature"]["load_case"] == "bending, major axis"
    # half the web is in tension, so the web holds a higher stress than in compression
    assert slender["sigma_cr_cs"] > squeezed["slenderness"]["sigma_cr_cs"]


def test_the_plate_route_is_unchanged_by_default() -> None:
    plates = i_300(sigma_cr_method="plates", k_sigma={"web": 4.0, "flange": 0.43})
    out = client.post(f"{V1}/compression", json=compression(plates)).json()
    assert out["slenderness"]["source"] == "plate_b9"
    assert out["slenderness"]["signature"] is None
    assert out["slenderness"]["sigma_cr_cs"] == pytest.approx(139.5, rel=0.01)


def test_the_finite_strip_says_what_it_does_not_cover() -> None:
    channel = {
        "kind": "template",
        "shape": "channel",
        "fabrication": "rolled",
        "h": 200,
        "b": 80,
        "t_w": 6,
        "t_f": 8,
        "r": 0,
        "sigma_cr_method": "finite_strip",
    }
    body = {
        **bending(channel, axis="minor"),
        "section_type": "channel",
        "neutral_axis": {"depth": 80, "elastic_axis": 60, "plastic_axis": 70, "method": "midway"},
    }
    r = client.post(f"{V1}/bending", json=body)
    assert r.status_code == 422 and "not an axis of symmetry" in r.json()["detail"]
    plates = {
        "kind": "plates",
        "plates": [{"label": "web", "width": 100, "thickness": 5, "k_sigma": 4}],
        "sigma_cr_method": "finite_strip",
    }
    r = client.post(f"{V1}/compression", json=compression(plates))
    assert r.status_code == 422 and "section template" in r.json()["detail"]
