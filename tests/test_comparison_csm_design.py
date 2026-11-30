"""CSM designs of the comparison study (EN 1993-1-4:2025, Annex B), cross-section level.

Hand calculations (N, mm; gamma_M0 = 1.10; E = 200 000; Omega = 15; Table B.1 for austenitic and
duplex steel C1 = 0.1, C2 = 0.16, C3 = 1.0; f_y, f_u from Table 5.1 of the grade):

    eps_y = f_y / E,  eps_u = C3 (1 - f_y/f_u),  E_sh = (f_u - f_y) / (C2 eps_u - eps_y)
    cap = min(Omega, C1 eps_u / eps_y)

1.4301 (210 / 500): eps_y = 0.00105, eps_u = 0.58, C1 eps_u/eps_y = 55.2, so the cap is Omega = 15;
    E_sh = 290 / (0.0928 - 0.00105) = 3160.5 N/mm2, E_sh/E = 0.015802.
1.4462 (450 / 650): eps_y = 0.00225, eps_u = 0.307692, C1 eps_u/eps_y = 13.675, so the material
    ductility sets the cap (13.675 < 15); E_sh = 200 / (0.049231 - 0.00225) = 4257.0,
    E_sh/E = 0.021285.

ISMB 300 (SP 6(1)): h = 300, b = 140, tw = 7.5, tf = 12.4, r1 = 14, A = 5626 mm2 (printed), W_el =
573 600 mm3 (printed), W_pl = 641 276.8 mm3 (idealised). Flat widths (8.2.2(5)): web c = 300 - 2 x
12.4 - 2 x 14 = 247.2, outstand c = (140 - 7.5)/2 - 14 = 52.25.

Bending (case B), SCI Tables 5.3/5.4 k_sigma: web 23.9, flange outstand 0.43. B.9 with E = 200000,
nu = 0.3: web sigma_cr,p = 23.9 x 9.8696 x 200000 x 56.25 / (10.92 x 247.2^2) = 3977 N/mm2; outstand
0.43 x 9.8696 x 200000 x 153.76 / (10.92 x 52.25^2) = 4377 N/mm2; the web governs (B.5.2(3)).
  1.4301: lambda_p,cs = sqrt(210/3977) = 0.2298, stocky branch of B.6, 0.25 / 0.2298^3.6 = 48.8,
          held by the cap: eps_csm/eps_y = 15.
  1.4462: lambda_p,cs = sqrt(450/3977) = 0.3364, 0.25 / 0.3364^3.6 = 12.63 < cap 13.675: not capped.
Table B.2, I-section, major axis: alpha = 2. Formula (B.20) with W_el/W_pl = 0.894467:

  1.4301: M_csm = (W_pl f_y / g) [1 + 0.015802 x 0.894467 x 14 - 0.105533 / 15^2]
        = 122.426e6 x [1 + 0.197884 - 0.000469] = 122.426e6 x 1.197415 = 146.60 kN m
    against W_pl f_y / g = 641276.8 x 210 / 1.1 = 122.43 kN m (Class 1 or 2): +19.7 %.
  1.4462: M_csm = (641276.8 x 450 / 1.1) [1 + 0.021285 x 0.894467 x 11.627 - 0.105533 / 12.627^2]
        = 262.34e6 x [1 + 0.221369 - 0.000662] = 262.34e6 x 1.220707 = 320.24 kN m
    against 262.34 kN m: +22.1 %.

Compression (case A), ISMB 300, 1.4301: sigma_cr,p of the web (k = 4): 4 x 9.8696 x 200000 x 56.25 /
(10.92 x 247.2^2) = 665.6 N/mm2 (lambda 0.562); of the outstand (k = 0.43, t = 12.4): 4377 N/mm2.
The web governs, lambda_p,cs = sqrt(210/665.6) = 0.5617; B.6 stocky: 0.25 / 0.5617^3.6 = 1.994.
B.16/B.17: f_csm = 210 + 3160.5 x 0.00105 x 0.994 = 213.30, N_csm,Rd = 5626 x 213.30 / 1.1 =
1.0909 MN against A f_y / g = 1.0741 MN (Class 3 or better): +1.57 %.

Tension (case C), 1.4301: eps_csm,t/eps_y = min(15, 55.2) = 15, f_csm,t = 210 + 3160.5 x 0.00105
x 14 = 256.46, +22.1 % on A f_y / g; 1.4462: ratio 13.675, f_csm,t = 450 + 4257.0 x 0.00225 x
12.675 = 571.4 (+27.0 %), below f_u = 650.

Full grid (4 cases x 5 levels x 4 stainless grades, catalogue and plate box, normal method and CSM
searches both): about 50 s on the development machine (limit asserted: 180 s).
"""

import math
import time
from collections import Counter

import pytest

from stainless_csm import services
from stainless_csm.comparison import csm_design as c
from stainless_csm.comparison import design as d
from stainless_csm.comparison.sections import load_catalogue
from stainless_csm.core.errors import InvalidSectionError

S1 = d.stainless("1.4301")
S4 = d.stainless("1.4462")
CATALOGUE = {s.designation: s for s in load_catalogue()}
HOLLOW = {s.designation: s for s in d._catalogue(("SHS", "RHS"))}
ISMB300 = CATALOGUE["ISMB 300"]
G = 1.10
E = 200_000.0


def _hand_material(fy: float, fu: float) -> tuple[float, float, float, float]:
    """(eps_y, E_sh/E, cap, E_sh) by B.4 and B.5.1 with Table B.1 C1 = 0.1, C2 = 0.16, C3 = 1.0."""
    eps_y = fy / E
    eps_u = 1.0 * (1 - fy / fu)
    e_sh = (fu - fy) / (0.16 * eps_u - eps_y)
    cap = min(15.0, 0.1 * eps_u / eps_y)
    return eps_y, e_sh / E, cap, e_sh


def _sigma_cr(k: float, t: float, width: float) -> float:
    """Formula (B.9): k pi^2 E t^2 / (12 (1 - nu^2) b^2), nu = 0.3."""
    return k * math.pi**2 * E * t**2 / (12 * (1 - 0.3**2) * width**2)


def _b20(
    w_el: float, w_pl: float, fy: float, e_sh_over_e: float, ratio: float, alpha: float
) -> float:
    shape = w_el / w_pl
    bracket = 1 + e_sh_over_e * shape * (ratio - 1) - (1 - shape) / ratio**alpha
    return w_pl * fy / G * bracket


# ---------------------------------------------------------------------------------------------
# Refusals and inputs
# ---------------------------------------------------------------------------------------------


def test_mild_steel_is_not_applicable() -> None:
    with pytest.raises(ValueError, match="stainless steel only"):
        c.evaluate_csm(ISMB300, d.mild_steel(), d.Requirement("B", 100))


def test_unsupported_shape_is_refused() -> None:
    channel = next(s for s in load_catalogue(("channel",)))
    with pytest.raises(ValueError, match="rolled I, SHS, RHS"):
        c.evaluate_csm(channel, S1, d.Requirement("B", 25))


def test_named_inputs_and_notes() -> None:
    assert c.OMEGA_NOTE_VALUE == 15.0  # 7.4.3.5(3) NOTE
    assert c.ELASTIC_MODULUS == 200_000.0 and c.POISSON == 0.3  # 5.1.5(1)
    assert (c.K_INTERNAL_UNIFORM, c.K_INTERNAL_BENDING, c.K_OUTSTAND_UNIFORM) == (4.0, 23.9, 0.43)
    r = c.evaluate_csm(ISMB300, S1, d.Requirement("B", 100))
    text = " ".join(r.notes)
    assert "Omega = 15" in text and "7.4.3.5(3) NOTE" in text and "5.1.5(1)" in text
    assert "B.2(b)" in text  # member limits not checked
    assert r.standard.startswith("EN 1993-1-4:2025, Annex B")
    assert r.method == "csm" and not r.fell_back and r.welded is None
    assert r.mass_per_m == pytest.approx(44.2 * 7900.0 / 7850.0)


# ---------------------------------------------------------------------------------------------
# Hand-checked gains
# ---------------------------------------------------------------------------------------------


def test_bending_gain_1_4301_hand_check() -> None:
    eps_y, esh_over_e, cap, _ = _hand_material(210.0, 500.0)
    assert cap == 15.0 and eps_y == pytest.approx(0.00105)
    sig = min(_sigma_cr(23.9, 7.5, 247.2), _sigma_cr(0.43, 12.4, 52.25))
    assert sig == pytest.approx(3977, abs=1)  # the web governs
    lam = math.sqrt(210.0 / sig)
    assert lam == pytest.approx(0.2298, abs=1e-4) and 0.25 / lam**3.6 > 15.0  # held by the cap
    hand = _b20(573_600.0, 641_276.8, 210.0, esh_over_e, 15.0, 2.0)
    assert hand / 1e6 == pytest.approx(146.60, abs=0.01)  # kN m, hand value above
    r = c.evaluate_csm(ISMB300, S1, d.Requirement("B", 100))
    assert r.m_rd == pytest.approx(hand, rel=1e-6)
    assert r.strain_ratio == pytest.approx(15.0) and r.capped and r.cap == pytest.approx(15.0)
    assert r.utilisation == pytest.approx(100e6 / hand)
    # normal method: Class 1 or 2, W_pl f_y / g
    assert r.normal_m_rd == pytest.approx(641_276.8 * 210.0 / G)
    assert r.normal_m_rd / 1e6 == pytest.approx(122.43, abs=0.01)
    assert r.gain_pct == pytest.approx((hand / (641_276.8 * 210.0 / G) - 1) * 100)
    assert r.gain_pct == pytest.approx(19.7, abs=0.05)
    assert any("held by the cap" in n for n in r.notes)
    assert any("exceeds" in n for n in r.notes)


def test_bending_gain_1_4462_hand_check() -> None:
    _, esh_over_e, cap, _ = _hand_material(450.0, 650.0)
    assert cap == pytest.approx(13.675, abs=0.001)  # C1 eps_u/eps_y < Omega
    lam = math.sqrt(450.0 / _sigma_cr(23.9, 7.5, 247.2))
    ratio = 0.25 / lam**3.6  # B.6 stocky branch
    assert lam == pytest.approx(0.3364, abs=1e-4) and ratio == pytest.approx(12.63, abs=0.01)
    assert ratio < cap  # not capped here
    hand = _b20(573_600.0, 641_276.8, 450.0, esh_over_e, ratio, 2.0)
    assert hand / 1e6 == pytest.approx(320.24, abs=0.01)
    r = c.evaluate_csm(ISMB300, S4, d.Requirement("B", 100))
    assert r.m_rd == pytest.approx(hand, rel=1e-9)
    assert r.cap == pytest.approx(cap) and not r.capped  # the cap value is the material ductility
    assert r.normal_m_rd == pytest.approx(641_276.8 * 450.0 / G)
    assert r.gain_pct == pytest.approx(22.1, abs=0.1)


def test_compression_gain_equals_the_b5_value() -> None:
    eps_y, _, _, e_sh = _hand_material(210.0, 500.0)
    # lambda_p,cs: the web (k = 4, c = 247.2, t = 7.5) governs over the outstand (k = 0.43)
    s_web, s_flange = _sigma_cr(4.0, 7.5, 247.2), _sigma_cr(0.43, 12.4, 52.25)
    assert s_web == pytest.approx(665.6, abs=0.5) and s_flange == pytest.approx(4377, abs=2)
    lam = math.sqrt(210.0 / min(s_web, s_flange))
    ratio = 0.25 / lam**3.6  # B.6, stocky branch (lam <= 0.68), below the cap of 15
    f_csm = 210.0 + e_sh * eps_y * (ratio - 1)  # B.17 (ratio >= 1: Formula B.16)
    n_hand = 5626.0 * f_csm / G
    r = c.evaluate_csm(ISMB300, S1, d.Requirement("A", 500))
    assert r.lambda_p_cs == pytest.approx(lam, rel=1e-9) and lam == pytest.approx(0.5617, abs=1e-3)
    assert r.strain_ratio == pytest.approx(ratio, rel=1e-9) and ratio == pytest.approx(
        1.994, abs=1e-3
    )
    assert r.n_rd == pytest.approx(n_hand, rel=1e-9)
    assert r.normal_n_rd == pytest.approx(5626.0 * 210.0 / G)
    assert r.gain_pct == pytest.approx((f_csm / 210.0 - 1) * 100) and r.gain_pct == pytest.approx(
        1.57, abs=0.01
    )
    assert not r.capped
    # the engine's own B.5 value, straight from services
    outcome = services.run_deformation_capacity(
        c._model("1.4301"), c._deformation(ISMB300, "compression")
    )
    assert outcome.capacity.strain_ratio == pytest.approx(r.strain_ratio)


def test_tension_gain_is_formula_b13() -> None:
    for grade, mat, fy, fu in (("1.4301", S1, 210.0, 500.0), ("1.4462", S4, 450.0, 650.0)):
        eps_y, _, cap, e_sh = _hand_material(fy, fu)
        f_csm_t = fy + e_sh * eps_y * (
            cap - 1
        )  # B.13 with eps_csm,t/eps_y = min(15, C1 eps_u/eps_y)
        r = c.evaluate_csm(ISMB300, mat, d.Requirement("C", 500))
        assert r.n_rd == pytest.approx(5626.0 * f_csm_t / G, rel=1e-9), grade
        assert r.gain_pct == pytest.approx((f_csm_t / fy - 1) * 100, rel=1e-9)
    assert c.evaluate_csm(ISMB300, S1, d.Requirement("C", 500)).gain_pct == pytest.approx(
        22.1, abs=0.05
    )
    assert c.evaluate_csm(ISMB300, S4, d.Requirement("C", 500)).gain_pct == pytest.approx(
        27.0, abs=0.1
    )
    assert c.evaluate_csm(ISMB300, S1, d.Requirement("C", 500)).section_class is None


# ---------------------------------------------------------------------------------------------
# Fall-back
# ---------------------------------------------------------------------------------------------


def test_slender_section_falls_back_with_the_clause() -> None:
    # 600 x 600 x 3: c = 600 - 9 = 591, sigma_cr,p = 4 pi^2 E 9 / (10.92 x 591^2) = 18.6 N/mm2,
    # lambda_p,cs = sqrt(210 / 18.6) = 3.36 > 1.60 (B.5.1)
    box = d.make_plate_box(600, 600, 3)
    for case, level in (("A", 20), ("B", 5), ("C", 20), ("D", 20)):
        req = d.Requirement(case, level)  # type: ignore[arg-type]
        r = c.evaluate_csm(box, S1, req)
        n = d.evaluate(box, S1, req)
        assert r.fell_back and r.method == "normal" and r.fallback_kind == "scope"
        assert r.fallback_clause == "B.2(1), B.5.1" and "1.6" in (r.fallback_reason or "")
        assert any("CSM FALL-BACK" in note for note in r.notes)
        assert r.utilisation == n.utilisation and r.n_rd == n.n_rd and r.m_rd == n.m_rd
        assert r.section_class == n.section_class and r.standard == n.standard
        assert r.gain_pct is None and r.csm_utilisation is None


def test_no_gain_fallback_is_flagged_and_raw_result_available() -> None:
    # 180 x 180 x 5 (IS 4923) in 1.4301 bending: lambda_p,cs = 0.562, eps_csm/eps_y = 1.985, B.20
    # with W_el/W_pl < 1 and E_sh/E = 0.0158 gives 0.98 W_pl f_y / g, below the normal method's
    # W_pl f_y / g of Class 1 or 2.
    box = HOLLOW["180 x 180 x 5"]
    req = d.Requirement("B", 25)
    raw = c.evaluate_csm(box, S1, req, better_of=False)
    n = d.evaluate(box, S1, req)
    assert raw.method == "csm" and not raw.fell_back and raw.gain_pct is not None
    assert raw.gain_pct < 0 and raw.utilisation > n.utilisation
    flagged = c.evaluate_csm(box, S1, req)
    assert flagged.fell_back and flagged.fallback_kind == "no_gain" and flagged.method == "normal"
    assert flagged.utilisation == n.utilisation
    assert flagged.csm_utilisation == pytest.approx(raw.utilisation)
    assert flagged.gain_pct == pytest.approx(raw.gain_pct)
    assert "better of the two" in (flagged.fallback_reason or "")


def test_moderately_slender_section_uses_the_slender_branch() -> None:
    # 250 x 250 x 3 in 1.4301, compression: c = 241, sigma_cr,p = 71.06e6 / (10.92 x 241^2) = 112.0,
    # lambda_p,cs = sqrt(210/112.0) = 1.369 in (0.68, 1.60]; B.6 slender branch:
    # (1 - 0.222/1.369^1.05)/1.369^1.05 = 0.605 (1.369^1.05 = 1.3917), below 1.
    box = d.make_plate_box(250, 250, 3)
    r = c.evaluate_csm(box, S1, d.Requirement("A", 20), better_of=False)
    assert not r.fell_back and r.method == "csm"
    assert r.lambda_p_cs == pytest.approx(1.369, abs=0.005)
    assert r.strain_ratio == pytest.approx((1 - 0.222 / 1.3917) / 1.3917, abs=0.005)
    assert r.strain_ratio is not None and r.strain_ratio < 1.0
    assert r.n_rd == pytest.approx(box.area_mm2 * 210.0 * r.strain_ratio / G, rel=1e-9)  # B.15


# ---------------------------------------------------------------------------------------------
# The fast path is the engine
# ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("section", "case", "level"),
    [
        (ISMB300, "B", 100),
        (ISMB300, "D", 500),
        (CATALOGUE["ISLB 200"], "D", 200),
        (HOLLOW["150.0 x 150.0 x 6.0"], "B", 50),
        (HOLLOW["150.0 x 150.0 x 6.0"], "D", 300),
        (d.make_plate_box(240, 120, 6), "D", 500),
    ],
)
def test_default_path_equals_full_engine_run(section: object, case: str, level: float) -> None:
    req = d.Requirement(case, level)  # type: ignore[arg-type]
    for mat in (S1, S4):
        fast = c.evaluate_csm(section, mat, req, better_of=False)  # type: ignore[arg-type]
        full = c.evaluate_csm(section, mat, req, better_of=False, full_trace=True)  # type: ignore[arg-type]
        assert fast.utilisation == pytest.approx(full.utilisation, rel=1e-12)
        assert fast.m_rd == pytest.approx(full.m_rd, rel=1e-12) if fast.m_rd else True
        assert fast.n_rd == pytest.approx(full.n_rd, rel=1e-12) if fast.n_rd else True
        assert fast.governing_clause == full.governing_clause
        assert full.trace and fast.trace
        if case == "B":  # the full run carries the B.19/B.20 working, the fast one does not
            assert any("B.6.3.2" in str(step.clause) for step in full.trace)


# ---------------------------------------------------------------------------------------------
# Searches
# ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize("mat", [S1, S4])
@pytest.mark.parametrize(("case", "level"), [("A", 500), ("B", 100), ("C", 500), ("D", 500)])
def test_search_never_heavier_and_results_are_csm_results(
    mat: d.Material, case: str, level: float
) -> None:
    req = d.Requirement(case, level)  # type: ignore[arg-type]
    n_cat = d.lightest_catalogue(mat, req)
    k_cat = c.lightest_catalogue_csm(mat, req)
    n_box = d.lightest_plate_box(mat, req)
    k_box = c.lightest_plate_box_csm(mat, req)
    for n, k in ((n_cat, k_cat), (n_box, k_box)):
        assert n.best is not None and k.best is not None
        assert k.best.mass_per_m <= n.best.mass_per_m + 1e-9
        assert k.best.passes and isinstance(k.best, c.CsmDesignResult)
    assert len(k_cat.candidates) == len(n_cat.candidates)  # same candidate list
    for cand in k_cat.candidates:
        assert isinstance(cand, c.CsmDesignResult) and cand.normal_utilisation is not None
        assert cand.utilisation <= cand.normal_utilisation + 1e-9  # never worse than the normal


def test_raw_csm_below_normal_only_where_explained() -> None:
    # better_of=False exposes the raw CSM. Where it is below the normal method the section is
    # either in compression/bending with lambda_p,cs above 0.68 (strain ratio < 1, B.15/B.19
    # below the Class 4 effective-width result) or in bending/combined with 0.2 < lambda <= 0.68
    # where B.20 stays under the normal method's plastic W_pl f_y / g (Class 1 or 2) or the linear
    # interaction is not the governing one; in tension the CSM is never below.
    for mat in (S1, S4):
        for case, level in (("A", 500), ("B", 100), ("C", 500)):
            res = c.lightest_catalogue_csm(mat, d.Requirement(case, level), better_of=False)  # type: ignore[arg-type]
            for k in res.candidates:
                assert isinstance(k, c.CsmDesignResult)
                assert k.csm_utilisation is not None and k.normal_utilisation is not None
                worse = k.csm_utilisation > k.normal_utilisation + 1e-9
                if case == "C":
                    assert not worse, k.designation
                if worse and case == "A":
                    assert k.lambda_p_cs is not None and k.lambda_p_cs > 0.68, k.designation
                if worse and case == "B":
                    assert (k.strain_ratio is not None and k.strain_ratio > 1.0) or (
                        k.lambda_p_cs is not None and k.lambda_p_cs > 0.68
                    ), k.designation


# ---------------------------------------------------------------------------------------------
# Gain table and the full grid
# ---------------------------------------------------------------------------------------------

REQUIREMENTS = [
    d.Requirement(case, level)  # type: ignore[arg-type]
    for case, levels in (
        ("A", d.LEVELS_KN),
        ("B", d.LEVELS_KNM),
        ("C", d.LEVELS_KN),
        ("D", d.LEVELS_KN),
    )
    for level in levels
]


@pytest.fixture(scope="module")
def grid() -> tuple[list[c.GainRow], float]:
    materials = [d.stainless(g) for g in d.STAINLESS_GRADES]
    start = time.perf_counter()
    rows = c.csm_gain_table(materials, REQUIREMENTS)
    return rows, time.perf_counter() - start


def test_full_grid_run_time_and_shape(grid: tuple[list[c.GainRow], float]) -> None:
    rows, seconds = grid
    assert seconds < 180.0, f"full grid took {seconds:.0f} s"  # about 50 s measured
    assert len(rows) == 4 * 20 * 2  # 4 grades x 20 requirements x (catalogue, plate box)
    assert all(r.normal_section is not None and r.csm_section is not None for r in rows)


def test_saving_is_never_negative(grid: tuple[list[c.GainRow], float]) -> None:
    rows, _ = grid
    for r in rows:
        assert r.saving_pct is not None and r.saving_pct >= -1e-9, (r.material, r.requirement)
        assert r.normal_mass is not None and r.csm_mass is not None
        assert r.saving_pct == pytest.approx((1 - r.csm_mass / r.normal_mass) * 100)
        assert r.csm is not None and r.csm.passes
    # a real gain exists: tension, compression and combined save mass in 1.4301
    s1 = [r for r in rows if r.material == "1.4301" and r.requirement.case in ("A", "C", "D")]
    assert max(r.saving_pct or 0.0 for r in s1) > 10.0


def test_gain_table_fallback_rows_are_flagged(grid: tuple[list[c.GainRow], float]) -> None:
    rows, _ = grid
    counts = Counter((r.origin, r.fallback_kind) for r in rows if r.fell_back)
    # measured: 8 catalogue and 12 plate box rows end in a "no_gain" fall-back, none in "scope"
    assert all(kind in ("no_gain", "scope") for _, kind in counts)
    for r in rows:
        assert r.fell_back == (r.fallback_kind is not None)
        if r.fell_back:
            assert r.fallback_reason and r.csm is not None and r.csm.method == "normal"
            assert r.saving_pct is not None
            assert r.csm.mass_per_m == pytest.approx(r.csm_mass)
        elif r.csm is not None:
            assert r.csm.method == "csm"


def test_published_comparison_numbers(grid: tuple[list[c.GainRow], float]) -> None:
    rows, _ = grid
    by = {(r.material, r.requirement.case, r.requirement.level, r.origin): r for r in rows}
    key = ("1.4301", "A", 500.0, "catalogue")
    assert (
        by[key].normal_section == "132.0 x 132.0 x 5.4"
        and by[key].csm_section == "100.0 x 100.0 x 6.0"
    )
    assert by[key].normal_mass == pytest.approx(21.01, abs=0.01)
    assert by[key].csm_mass == pytest.approx(17.09, abs=0.01)
    key = ("1.4301", "B", 100.0, "catalogue")
    assert by[key].normal_section == "ISLB 300" and by[key].csm_section == "ISMB 250"
    key = ("1.4462", "D", 500.0, "plate box")
    # EN 1993-1-1:2022, 8.2.9 interaction (M_N,Rd above the old linear sum): the normal method
    # now needs PB 160x80x7 (was PB 180x90x7); the CSM design is unchanged.
    assert by[key].normal_section == "PB 160x80x7" and by[key].csm_section == "PB 160x80x6"


def test_invalid_plate_box_is_skipped_not_raised() -> None:
    with pytest.raises(InvalidSectionError):
        d.make_plate_box(100, 100, 60)
    res = c.lightest_plate_box_csm(
        S1, d.Requirement("A", 200), depths=(100.0,), ratios=(1.0,), thicknesses=(3.0, 4.0)
    )
    assert res.best is not None
