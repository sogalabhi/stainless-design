"""Independent hand check 1 of the CSM engine: B.5 slenderness, B.6.1 tension, B.6.2 compression
(EN 1993-1-4:2025, Annex B). The numbers below were computed by hand from the standard's text and
the plain section dimensions (docs/csm-independent-check-1.md, Step 1) before the engine was
opened. gamma_M0 = 1.10, E = 200 000 MPa, nu = 0.30, Omega = 15 unless a test says otherwise.

Tolerance: 1e-4 relative. The hand values are carried to nine significant figures, so the only
difference that can appear is arithmetic noise; a larger gap would be a real disagreement. (The
brief allows 0.5 %.)

Cases C1 to C17: see the markdown file for the readings (R1 to R14). C1 to C15 and C17 go through
the plate route (typed flat widths and k_sigma) and through the section-template route (flat widths
derived by the engine from the dimensions); C16 is the cold-formed SHS with f_ya, f_ua from 5.1.2.3.
"""

from typing import Any

import pytest

from stainless_csm import services as S
from stainless_csm.core.enums import SectionType
from stainless_csm.core.errors import NotApplicableError
from stainless_csm.csm.deformation_capacity import SectionFamily
from stainless_csm.material_models.csm_bilinear import CSMBilinearModel
from stainless_csm.materials.cold_formed import ColdFormedProduct
from stainless_csm.sections.templates import Fabrication, PlateRole

E, NU, GAMMA, OMEGA = 200_000.0, 0.3, 1.1, 15.0
REL = 1e-4

# C1..C15 and C17: fields are the Step 1 hand numbers.
# plates = (label, k_sigma, b_bar, t, sigma_cr,p)
CASES: list[dict[str, Any]] = [
    dict(
        name="C1",
        shape="I (welded)",
        grade="1.4301",
        dims={"h": 300, "b": 150, "tf": 10, "tw": 6},
        area=4680.0,
        plates=[("flange", 0.43, 72.0, 10, 1499.376036), ("web", 4, 280, 6, 332.01181)],
        fy=210.0,
        fu=500.0,
        eps_u=0.58,
        e_sh=3160.76294,
        sigma_cr=332.01181,
        lam=0.795303477,
        t_ratio=15.0,
        t_stress=256.463215,
        n_t=1091.13441,
        refuse=False,
        raw=0.912748101,
        cap=None,
        ratio=0.912748101,
        formula="B.15",
        f_csm=None,
        n_c=815.49894,
    ),
    dict(
        name="C2",
        shape="SHS",
        grade="1.4301",
        dims={"B": 100, "t": 6},
        area=2256.0,
        plates=[("wall", 4, 82, 6, 3871.166849)],
        fy=210.0,
        fu=500.0,
        eps_u=0.58,
        e_sh=3160.76294,
        sigma_cr=3871.16685,
        lam=0.232910304,
        t_ratio=15.0,
        t_stress=256.463215,
        n_t=525.98274,
        refuse=False,
        raw=47.4308252,
        cap=15.0,
        ratio=15.0,
        formula="B.16",
        f_csm=256.463215,
        n_c=525.98274,
    ),
    dict(
        name="C3",
        shape="SHS",
        grade="1.4301",
        dims={"B": 150, "t": 6},
        area=3456.0,
        plates=[("wall", 4, 132, 6, 1493.900706)],
        fy=210.0,
        fu=500.0,
        eps_u=0.58,
        e_sh=3160.76294,
        sigma_cr=1493.90071,
        lam=0.374928782,
        t_ratio=15.0,
        t_stress=256.463215,
        n_t=805.760793,
        refuse=False,
        raw=8.54524259,
        cap=15.0,
        ratio=8.54524259,
        formula="B.16",
        f_csm=235.041159,
        n_c=738.456588,
    ),
    dict(
        name="C4",
        shape="SHS",
        grade="1.4301",
        dims={"B": 200, "t": 4},
        area=3136.0,
        plates=[("wall", 4, 188, 4, 327.319122)],
        fy=210.0,
        fu=500.0,
        eps_u=0.58,
        e_sh=3160.76294,
        sigma_cr=327.319122,
        lam=0.800984216,
        t_ratio=15.0,
        t_stress=256.463215,
        n_t=731.153312,
        refuse=False,
        raw=0.908606129,
        cap=None,
        ratio=0.908606129,
        formula="B.15",
        f_csm=None,
        n_c=543.974229,
    ),
    dict(
        name="C5",
        shape="SHS",
        grade="1.4462",
        dims={"B": 100, "t": 10},
        area=3600.0,
        plates=[("wall", 4, 70, 10, 14756.080438)],
        fy=450.0,
        fu=650.0,
        eps_u=0.307692308,
        e_sh=4257.06099,
        sigma_cr=14756.0804,
        lam=0.174630762,
        t_ratio=13.6752137,
        t_stress=571.408105,
        n_t=1870.06289,
        refuse=False,
        raw=133.753547,
        cap=13.6752137,
        ratio=13.6752137,
        formula="B.16",
        f_csm=571.408105,
        n_c=1870.06289,
    ),
    dict(
        name="C6",
        shape="SHS",
        grade="1.4462",
        dims={"B": 180, "t": 4},
        area=2816.0,
        plates=[("wall", 4, 168, 4, 409.891123)],
        fy=450.0,
        fu=650.0,
        eps_u=0.307692308,
        e_sh=4257.06099,
        sigma_cr=409.891123,
        lam=1.04778457,
        t_ratio=13.6752137,
        t_stress=571.408105,
        n_t=1462.80475,
        refuse=False,
        raw=0.750898529,
        cap=None,
        ratio=0.750898529,
        formula="B.15",
        f_csm=None,
        n_c=865.035106,
    ),
    dict(
        name="C7",
        shape="CHS",
        grade="1.4301",
        dims={"d": 100, "t": 2},
        area=615.75216,
        plates=[],
        fy=210.0,
        fu=500.0,
        eps_u=0.58,
        e_sh=3160.76294,
        sigma_cr=4841.82026,
        lam=0.208259737,
        t_ratio=15.0,
        t_stress=256.463215,
        n_t=143.561617,
        refuse=False,
        raw=5.17200635,
        cap=15.0,
        ratio=5.17200635,
        formula="B.16",
        f_csm=223.846059,
        n_c=125.303359,
    ),
    dict(
        name="C8",
        shape="CHS",
        grade="1.4462",
        dims={"d": 219, "t": 2},
        area=1363.45121,
        plates=[],
        fy=450.0,
        fu=650.0,
        eps_u=0.307692308,
        e_sh=4257.06099,
        sigma_cr=2210.87683,
        lam=0.451153138,
        t_ratio=13.6752137,
        t_stress=571.408105,
        n_t=708.260975,
        refuse=False,
        raw=0.926776754,
        cap=None,
        ratio=0.926776754,
        formula="B.15",
        f_csm=None,
        n_c=516.933363,
    ),
    dict(
        name="C9",
        shape="CHS",
        grade="1.4462",
        dims={"d": 300, "t": 1},
        area=939.336203,
        plates=[],
        fy=450.0,
        fu=650.0,
        eps_u=0.307692308,
        e_sh=4257.06099,
        sigma_cr=806.970044,
        lam=0.746753988,
        t_ratio=13.6752137,
        t_stress=571.408105,
        n_t=487.949382,
        refuse=True,
    ),
    dict(
        name="C10",
        shape="Channel (welded)",
        grade="1.4462",
        dims={"h": 200, "b": 75, "tf": 8, "tw": 6},
        area=2304.0,
        plates=[("flange", 0.43, 69, 8, 1044.858189), ("web", 4, 184, 6, 768.836422)],
        fy=450.0,
        fu=650.0,
        eps_u=0.307692308,
        e_sh=4257.06099,
        sigma_cr=768.836422,
        lam=0.765049054,
        t_ratio=13.6752137,
        t_stress=571.408105,
        n_t=1196.84025,
        refuse=False,
        raw=0.93513867,
        cap=None,
        ratio=0.93513867,
        formula="B.15",
        f_csm=None,
        n_c=881.410703,
    ),
    dict(
        name="C11",
        shape="T (welded)",
        grade="1.4301",
        dims={"h": 110, "b": 120, "tf": 8, "tw": 6},
        area=1572.0,
        plates=[("flange", 0.43, 57.0, 8, 1531.107983), ("stem", 0.43, 102, 6, 268.953819)],
        fy=210.0,
        fu=500.0,
        eps_u=0.58,
        e_sh=3160.76294,
        sigma_cr=268.953819,
        lam=0.883630687,
        t_ratio=15.0,
        t_stress=256.463215,
        n_t=366.509249,
        refuse=False,
        raw=0.850854665,
        cap=None,
        ratio=0.850854665,
        formula="B.15",
        f_csm=None,
        n_c=255.34922,
    ),
    dict(
        name="C12",
        shape="Equal angle",
        grade="1.4301",
        dims={"L": 100, "t": 6},
        area=1164.0,
        plates=[("leg", 0.43, 100, 6, 279.819553)],
        fy=210.0,
        fu=500.0,
        eps_u=0.58,
        e_sh=3160.76294,
        sigma_cr=279.819553,
        lam=0.866304595,
        t_ratio=15.0,
        t_stress=256.463215,
        n_t=271.384711,
        refuse=False,
        raw=0.862556312,
        cap=None,
        ratio=0.862556312,
        formula="B.15",
        f_csm=None,
        n_c=191.675695,
    ),
    dict(
        name="C13",
        shape="SHS",
        grade="1.4003",
        dims={"B": 120, "t": 4},
        area=1856.0,
        plates=[("wall", 4, 108, 4, 991.835311)],
        fy=250.0,
        fu=450.0,
        eps_u=0.266666667,
        e_sh=1684.21053,
        sigma_cr=991.835311,
        lam=0.502053757,
        t_ratio=15.0,
        t_stress=279.473684,
        n_t=471.548325,
        refuse=False,
        raw=2.98702743,
        cap=15.0,
        ratio=2.98702743,
        formula="B.16",
        f_csm=254.183216,
        n_c=428.876407,
    ),
    dict(
        name="C14",
        shape="I (welded) slender",
        grade="1.4301",
        dims={"h": 400, "b": 300, "tf": 3, "tw": 3},
        area=2982.0,
        plates=[("flange", 0.43, 148.5, 3, 31.722336), ("web", 4, 394, 3, 41.919603)],
        fy=210.0,
        fu=500.0,
        eps_u=0.58,
        e_sh=3160.76294,
        sigma_cr=31.722336,
        lam=2.57292465,
        t_ratio=15.0,
        t_stress=256.463215,
        n_t=695.248462,
        refuse=True,
    ),
    dict(
        name="C15",
        shape="SHS",
        grade="1.4301",
        dims={"B": 400, "t": 3},
        area=4764.0,
        plates=[("wall", 4, 391, 3, 42.565338)],
        fy=210.0,
        fu=500.0,
        eps_u=0.58,
        e_sh=3160.76294,
        sigma_cr=42.5653382,
        lam=2.221169,
        t_ratio=15.0,
        t_stress=256.463215,
        n_t=1110.71887,
        refuse=True,
    ),
    dict(
        name="C16",
        shape="SHS cold-formed",
        grade="1.4301",
        dims={"B": 100, "t": 4, "r": 8},
        area=1536.0,
        plates=[("wall", 4, 88, 4, 1493.900706)],
        fy=288.597908,
        fu=618.044788,
        eps_u=0.533046935,
        e_sh=3929.25954,
        sigma_cr=1493.90071,
        lam=0.439527167,
        t_ratio=15.0,
        t_stress=367.976234,
        n_t=513.828633,
        refuse=False,
        raw=4.82160251,
        cap=15.0,
        ratio=4.82160251,
        formula="B.16",
        f_csm=310.265938,
        n_c=433.244073,
    ),
    dict(
        name="C17",
        shape="I rolled",
        grade="1.4301",
        dims={"h": 200, "b": 100, "tw": 5.6, "tf": 8.5, "r": 12},
        area=2724.8,
        plates=[("flange", 0.43, 35.2, 8.5, 4532.398454), ("web", 4, 159.0, 5.6, 896.910069)],
        fy=210.0,
        fu=500.0,
        eps_u=0.58,
        e_sh=3160.76294,
        sigma_cr=896.910069,
        lam=0.483877243,
        t_ratio=15.0,
        t_stress=256.463215,
        n_t=635.282699,
        refuse=False,
        raw=3.41109093,
        cap=15.0,
        ratio=3.41109093,
        formula="B.16",
        f_csm=218.001931,
        n_c=540.010602,
    ),
]

PLATE_CASES = [c for c in CASES if c["name"] != "C16"]
ALLOWED = [c for c in PLATE_CASES if not c["refuse"]]
REFUSED = [c for c in PLATE_CASES if c["refuse"]]
BY_NAME = {c["name"]: c for c in CASES}


def _model(case: dict[str, Any]) -> CSMBilinearModel:
    if case["name"] == "C16":
        cold = S.ColdFormedForm(
            product=ColdFormedProduct.RHS,
            thickness=4.0,
            elongation_after_fracture=1.0,  # no cap: the hand reading R11 ignores eps_u <= eps_f
            area=case["area"],
            corner_radius=8.0,  # r = 2 t
            corners=4,
            b=100.0,
            h=100.0,
        )
        form = S.MaterialForm(designation="1.4301", elastic_modulus=E, cold_formed=cold)
    else:
        form = S.MaterialForm(designation=case["grade"], elastic_modulus=E)
    return CSMBilinearModel(S.build_material(form))


def _plates_geometry(case: dict[str, Any]) -> S.GeometryForm:
    if case["shape"] == "CHS":
        return S.GeometryForm(
            kind=S.GeometryKind.CHS, d=float(case["dims"]["d"]), t=float(case["dims"]["t"])
        )
    plates = tuple(
        S.PlateForm(label=lab, width=float(b), thickness=float(t), k_sigma=float(k))
        for lab, k, b, t, _ in case["plates"]
    )
    return S.GeometryForm(kind=S.GeometryKind.PLATES, plates=plates)


def _template_geometry(case: dict[str, Any]) -> S.GeometryForm:
    d, shape = case["dims"], case["shape"]
    web_flange = {PlateRole.WEB: 4.0, PlateRole.FLANGE: 0.43}
    if shape.startswith("I"):
        kw: dict[str, Any] = dict(
            shape=SectionType.I_SECTION, h=d["h"], b=d["b"], tw=d["tw"], tf=d["tf"]
        )
        if "r" in d:
            kw.update(fabrication=Fabrication.ROLLED, r=d["r"])
        else:
            kw.update(fabrication=Fabrication.WELDED, s=0.0)  # no weld leg: c as the hand reading
        return S.GeometryForm(kind=S.GeometryKind.TEMPLATE, k_sigma=web_flange, **kw)
    if shape.startswith("Channel"):
        return S.GeometryForm(
            kind=S.GeometryKind.TEMPLATE,
            shape=SectionType.CHANNEL,
            fabrication=Fabrication.WELDED,
            h=d["h"], b=d["b"], tw=d["tw"], tf=d["tf"], s=0.0,
            k_sigma=web_flange,
        )  # fmt: skip
    if shape.startswith("T"):
        return S.GeometryForm(
            kind=S.GeometryKind.TEMPLATE,
            shape=SectionType.T_SECTION,
            fabrication=Fabrication.WELDED,
            h=d["h"], b=d["b"], tw=d["tw"], tf=d["tf"], s=0.0,
            c_stem=d["h"] - d["tf"],
            k_sigma={PlateRole.FLANGE: 0.43, PlateRole.STEM: 0.43},
        )  # fmt: skip
    if shape.startswith("Equal"):
        return S.GeometryForm(
            kind=S.GeometryKind.TEMPLATE,
            shape=SectionType.ANGLE,
            h=d["L"], b=d["L"], t=d["t"],
            k_sigma={PlateRole.LEG: 0.43},
        )  # fmt: skip
    if shape == "SHS":
        return S.GeometryForm(
            kind=S.GeometryKind.TEMPLATE,
            shape=SectionType.RHS,
            h=d["B"], b=d["B"], t=d["t"],
            k_sigma={PlateRole.WEB: 4.0, PlateRole.FLANGE: 4.0},
        )  # fmt: skip
    return S.GeometryForm(kind=S.GeometryKind.TEMPLATE, shape=SectionType.CHS, d=d["d"], t=d["t"])


def _compress(
    case: dict[str, Any], geometry: S.GeometryForm, omega: float = OMEGA
) -> S.CompressionOutcome:
    form = S.CompressionForm(
        deformation=S.DeformationForm(geometry=geometry, omega=omega, poisson_ratio=NU),
        area=case["area"],
        gamma_m0=GAMMA,
    )
    return S.run_compression(_model(case), form)


def _ids(cases: list[dict[str, Any]]) -> list[str]:
    return [f"{c['name']}-{c['shape'].split()[0]}-{c['grade']}" for c in cases]


# --- the material model (B.4, B.5) -----------------------------------------------------------


@pytest.mark.parametrize("case", CASES, ids=_ids(CASES))
def test_material_model_b4_b5(case: dict[str, Any]) -> None:
    model = _model(case)
    assert model.material.fy == pytest.approx(case["fy"], rel=REL)
    assert model.material.fu == pytest.approx(case["fu"], rel=REL)
    assert model.ultimate_strain == pytest.approx(case["eps_u"], rel=REL)  # B.5
    assert model.strain_hardening_modulus == pytest.approx(case["e_sh"], rel=REL)  # B.4


# --- B.5.2: sigma_cr,p of each plate, sigma_cr,cs and the relative slenderness --------------------


@pytest.mark.parametrize("case", PLATE_CASES, ids=_ids(PLATE_CASES))
def test_slenderness_b9_b11_plate_route(case: dict[str, Any]) -> None:
    outcome = S.run_deformation_capacity(
        _model(case),
        S.DeformationForm(geometry=_plates_geometry(case), omega=OMEGA, poisson_ratio=NU),
    )
    sl = outcome.slenderness
    assert sl.sigma_cr_cs == pytest.approx(case["sigma_cr"], rel=REL)  # B.9 or B.11, least plate
    assert sl.slenderness == pytest.approx(case["lam"], rel=REL)  # B.8 or B.10
    if case["plates"]:
        for check, (label, _, _, _, hand_sigma) in zip(sl.plates, case["plates"], strict=True):
            assert check.plate.label == label
            assert check.sigma_cr == pytest.approx(hand_sigma, rel=REL)


@pytest.mark.parametrize("case", PLATE_CASES, ids=_ids(PLATE_CASES))
def test_slenderness_template_route_derives_the_same_flat_widths(case: dict[str, Any]) -> None:
    """The engine derives c from the dimensions (8.2.2(5), Tables 7.2 to 7.4); the hand c values
    (no weld leg, no root radius, except C17 where c is clear of the root radius) must come out."""
    outcome = S.run_deformation_capacity(
        _model(case),
        S.DeformationForm(geometry=_template_geometry(case), omega=OMEGA, poisson_ratio=NU),
    )
    assert outcome.slenderness.sigma_cr_cs == pytest.approx(case["sigma_cr"], rel=REL)
    assert outcome.slenderness.slenderness == pytest.approx(case["lam"], rel=REL)
    widths = {p.label: p.c for p in outcome.template_plates}
    for label, _, b_bar, _, _ in case["plates"]:
        # the engine labels the SHS walls web and flange; the I, channel and T roles are the same
        key = label if label in widths else "web"
        assert widths[key] == pytest.approx(b_bar, rel=REL), (label, widths)


# --- B.5.1: base curve, B.6.2 compression ---------------------------------------------------------


def _check_compression(case: dict[str, Any], outcome: S.CompressionOutcome) -> None:
    cap = outcome.deformation.capacity
    assert cap.raw_ratio == pytest.approx(case["raw"], rel=REL)  # B.6 / B.7 before the cap
    if (
        case["cap"] is not None
    ):  # min(Omega, C1 eps_u/eps_y), stated only where the base curve uses it
        assert cap.cap == pytest.approx(case["cap"], rel=REL)
    assert cap.strain_ratio == pytest.approx(case["ratio"], rel=REL)
    assert outcome.result.formula.value == case["formula"]  # B.15 or B.16
    if case["f_csm"] is None:
        assert outcome.result.design_stress is None
    else:
        assert outcome.result.design_stress == pytest.approx(case["f_csm"], rel=REL)  # B.17
    assert outcome.result.resistance / 1e3 == pytest.approx(case["n_c"], rel=REL)  # kN


@pytest.mark.parametrize("case", ALLOWED, ids=_ids(ALLOWED))
def test_compression_b6_b15_b16_plate_route(case: dict[str, Any]) -> None:
    _check_compression(case, _compress(case, _plates_geometry(case)))


@pytest.mark.parametrize("case", ALLOWED, ids=_ids(ALLOWED))
def test_compression_b6_b15_b16_template_route(case: dict[str, Any]) -> None:
    _check_compression(case, _compress(case, _template_geometry(case)))


def test_c16_cold_formed_shs_with_enhanced_strengths() -> None:
    case = BY_NAME["C16"]
    _check_compression(case, _compress(case, _plates_geometry(case)))


# --- slender sections: the engine must refuse (B.2, B.5.1) ---------------------------------------


@pytest.mark.parametrize("case", REFUSED, ids=_ids(REFUSED))
def test_compression_refused_above_the_b5_slenderness_limit(case: dict[str, Any]) -> None:
    limit = "0.6" if case["shape"] == "CHS" else "1.6"
    for geometry in (_plates_geometry(case), _template_geometry(case)):
        with pytest.raises(NotApplicableError, match=f"above the limit {limit}"):
            _compress(case, geometry)
    outcome = S.run_deformation_capacity(
        _model(case),
        S.DeformationForm(geometry=_plates_geometry(case), omega=OMEGA, poisson_ratio=NU),
    )
    assert not outcome.capacity.allowed  # reported, not computed
    assert outcome.capacity.strain_ratio is None


# --- B.6.1 tension: B.12 to B.14 -----------------------------------------------------------------


@pytest.mark.parametrize("case", [*CASES], ids=_ids(CASES))
def test_tension_b12_b13_b14(case: dict[str, Any]) -> None:
    result = S.run_tension(
        _model(case), S.TensionForm(area=case["area"], section_type=None, gamma_m0=GAMMA)
    )
    assert result.strain_ratio == pytest.approx(case["t_ratio"], rel=REL)  # B.14
    assert result.design_stress == pytest.approx(case["t_stress"], rel=REL)  # B.13
    assert result.resistance / 1e3 == pytest.approx(case["n_t"], rel=REL)  # B.12


# --- base curve at the branch limits and with another Omega ----------------------------------
# Hand values: lambda is imposed through sigma_cr,cs = f_y / lambda^2 (B.5.2(2)); from B.6, B.7.

FLAT, CIRC = SectionFamily.FLAT_PLATES, SectionFamily.CIRCULAR_HOLLOW
# (grade, family, lambda, strain ratio, f_csm or None, formula)
BASE_CURVE = [
    ("1.4301", FLAT, 0.68, 1.002092757, 210.006945, "B.16"),
    ("1.4301", FLAT, 0.6801, 1.000162261, 210.000539, "B.16"),
    ("1.4301", FLAT, 1.00, 0.778, None, "B.15"),
    ("1.4301", FLAT, 1.60, 0.527746387, None, "B.15"),
    ("1.4301", FLAT, 0.32, 15.0, 256.463215, "B.16"),  # raw 15.11, Omega 15 just governs
    ("1.4462", FLAT, 0.30, 13.67521368, 571.408105, "B.16"),  # C1 eps_u/eps_y governs
    ("1.4462", FLAT, 0.33, 13.52975166, 570.014813, "B.16"),  # formula just below the cap
    ("1.4301", CIRC, 0.30, 1.000777019, 210.002579, "B.16"),
    ("1.4301", CIRC, 0.3001, 0.999030416, None, "B.15"),
    ("1.4301", CIRC, 0.45, 0.927249907, None, "B.15"),
    ("1.4301", CIRC, 0.60, 0.873209744, None, "B.15"),
    ("1.4462", CIRC, 0.20, 6.205088638, 499.856355, "B.16"),
    ("1.4462", CIRC, 0.10, 13.67521368, 571.408105, "B.16"),  # raw 140, capped by C1 eps_u/eps_y
]


def _sigma_cr_form(
    grade: str, family: SectionFamily, lam: float, omega: float
) -> tuple[CSMBilinearModel, S.CompressionForm]:
    model = CSMBilinearModel(S.build_material(S.MaterialForm(designation=grade, elastic_modulus=E)))
    geometry = S.GeometryForm(
        kind=S.GeometryKind.SIGMA_CR, sigma_cr_cs=model.material.fy / lam**2, family=family
    )
    deformation = S.DeformationForm(geometry=geometry, omega=omega, poisson_ratio=None)
    return model, S.CompressionForm(deformation=deformation, area=1000.0, gamma_m0=GAMMA)


@pytest.mark.parametrize(
    ("grade", "family", "lam", "ratio", "f_csm", "formula"),
    BASE_CURVE,
    ids=[f"{g}-{f.name}-{lam}" for g, f, lam, *_ in BASE_CURVE],
)
def test_base_curve_at_the_branch_limits(
    grade: str, family: SectionFamily, lam: float, ratio: float, f_csm: float | None, formula: str
) -> None:
    model, form = _sigma_cr_form(grade, family, lam, OMEGA)
    out = S.run_compression(model, form)
    assert out.deformation.capacity.strain_ratio == pytest.approx(ratio, rel=REL)
    assert out.result.formula.value == formula
    if f_csm is None:
        assert out.result.design_stress is None
    else:
        assert out.result.design_stress == pytest.approx(f_csm, rel=REL)


@pytest.mark.parametrize(
    ("family", "lam"), [(FLAT, 1.6001), (CIRC, 0.6001), (FLAT, 2.0), (CIRC, 0.9)]
)
def test_base_curve_refuses_just_above_the_limits(family: SectionFamily, lam: float) -> None:
    model, form = _sigma_cr_form("1.4301", family, lam, OMEGA)
    with pytest.raises(NotApplicableError):
        S.run_compression(model, form)


def test_omega_20_governs_a_stocky_austenitic_shs_but_not_the_duplex() -> None:
    # hand: ratio min(47.43, 20, 55.24) = 20; f_csm = 210 + 3160.763 x 0.00105 x 19 = 273.0572;
    # N = 2256 x 273.0572 / 1.1 = 560.0155 kN. Duplex C5: C1 eps_u/eps_y = 13.675 < 20, unchanged.
    c2 = BY_NAME["C2"]
    out = _compress(c2, _plates_geometry(c2), omega=20.0)
    assert out.deformation.capacity.strain_ratio == pytest.approx(20.0, rel=REL)
    assert out.result.resistance / 1e3 == pytest.approx(560.0155363, rel=REL)
    c5 = BY_NAME["C5"]
    out5 = _compress(c5, _plates_geometry(c5), omega=20.0)
    assert out5.result.resistance / 1e3 == pytest.approx(1870.062888, rel=REL)


def test_omega_5_governs_compression_but_not_tension() -> None:
    # hand: ratio 5, f_csm = 210 + 3160.763 x 0.00105 x 4 = 223.2752,
    # N = 2256 x 223.2752 / 1.1 = 457.9171 kN
    c2 = BY_NAME["C2"]
    out = _compress(c2, _plates_geometry(c2), omega=5.0)
    assert out.deformation.capacity.strain_ratio == pytest.approx(5.0, rel=REL)
    assert out.result.resistance / 1e3 == pytest.approx(457.9171464, rel=REL)
    # B.14 has the constant 15, not Omega (reading R9): tension stays at the C2 value
    t = S.run_tension(_model(c2), S.TensionForm(area=c2["area"], section_type=None, gamma_m0=GAMMA))
    assert t.strain_ratio == pytest.approx(15.0, rel=REL)


# --- cold-formed: f_ya, f_ua of Tables 5.3 and 5.4 (B.3(3)) --------------------------------------


def test_cold_formed_shs_fya_fua_and_the_elongation_cap() -> None:
    # hand, SHS 100x100x4, r = 2t = 8, n_c = 4, A = 1536 (sharp corners), 1.4301 fy 210 fu 500:
    # eps_p0.2 = 0.00305, eps_u = 0.58, n_p = 0.1653047, eps_c = 0.1, eps_f(flat) = 0.0371694,
    # f_yc = 319.4093, f_yf = 273.4021, A_c = 507.3274, f_ya = 288.5979, f_ua = 618.0448.
    c16 = BY_NAME["C16"]
    material = _model(c16).material
    assert material.fy == pytest.approx(288.597908, rel=REL)
    assert material.fu == pytest.approx(618.044788, rel=REL)
    # with the product-standard elongation 0.40 the Table 5.3 cap eps_u <= eps_f bites:
    # eps_u = 0.40,
    # n_p = 0.1779006, f_yc = 333.8900, f_yf = 282.4301, f_ya = 299.4268, f_ua = 627.7689
    cold = S.ColdFormedForm(
        product=ColdFormedProduct.RHS,
        thickness=4.0,
        elongation_after_fracture=0.40,
        area=1536.0,
        corner_radius=8.0,
        corners=4,
        b=100.0,
        h=100.0,
    )
    capped = S.build_material(
        S.MaterialForm(designation="1.4301", elastic_modulus=E, cold_formed=cold)
    )
    assert capped.fy == pytest.approx(299.426824, rel=REL)
    assert capped.fu == pytest.approx(627.768921, rel=REL)


def test_cold_formed_r_equal_2t_switch_gives_the_same_strengths_as_r_8() -> None:
    cold = S.ColdFormedForm(
        product=ColdFormedProduct.RHS,
        thickness=4.0,
        elongation_after_fracture=1.0,
        area=1536.0,
        bend_radius_as_2t=True,
        corners=4,
        b=100.0,
        h=100.0,
    )
    material = S.build_material(
        S.MaterialForm(designation="1.4301", elastic_modulus=E, cold_formed=cold)
    )
    assert material.fy == pytest.approx(288.597908, rel=REL)
    assert material.fu == pytest.approx(618.044788, rel=REL)
