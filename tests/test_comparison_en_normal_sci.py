"""en_normal against the worked examples of the SCI Design Manual for Structural Stainless Steel.

Source: SCI Design Manual for Structural Stainless Steel, 4th edition (EN 1993-1-4:2006+A1),
Part II Design Examples 2, 3, 7, 8, 9, 10, 11, 12, 13 and 14, and the rules of Section 5.3 and
5.4 (Tables 5.2 to 5.4, Eq. 5.1 to 5.3).

What differs between the manual (2006 edition) and en_normal (2025 edition), measured below:

* epsilon. Manual, Table 5.2: eps = [235/fy * E/210000]^0.5 (E = 200000, so a factor 0.9759).
  en_normal, 5.1.5(3), Formula (5.2): eps = sqrt(235/fy). So eps_2025 = eps_2006 * sqrt(210/200)
  = 1.0247 eps_2006, and a class limit "33 eps" is 2.5 % looser in c/t terms.
* lambda_p. Manual Eq. 5.3: (b/t) / (28.4 eps_2006 sqrt(k)). en_normal (8.5): (b/t) /
  (27.7 eps_2025 sqrt(k)). 28.4 * sqrt(200/210) = 27.7155, so the two agree to 0.056 % (the
  rounding of 27.7). The manual also prints eps to 2 or 3 digits (0.97, 1.01, 0.698), which
  moves its printed lambda_p by up to 0.5 %.
* rho, manual Eq. 5.1 and 5.2 (one formula for cold formed and welded):
  internal  rho = 0.772/lp - 0.079/lp^2,  outstand  rho = 1/lp - 0.188/lp^2.
  en_normal "other sections" (8.4) is algebraically the same outstand formula (lp - 0.188)/lp^2;
  (8.3) at psi = 1 is 0.772/lp - 0.080/lp^2 (0.001/lp^2 below the manual); the welded formulas
  (8.1) and (8.2) are lower (measured per example below).
* Class limits. Manual Table 5.2: web in bending 90 eps, internal compression 37 eps, outstand
  14 eps. en_normal Tables 7.2 and 7.3: web in bending 99 eps (other) or 87 eps (welded),
  internal compression 37 / 35.4, outstand 14 / 11.5.
* psi. The manual takes psi from the gross section (-1 for a symmetric web in bending);
  en_normal iterates psi on the effective section (psi = -0.92 in Examples 7 and 8).
* Flat widths. The manual deducts the weld throat (c = 94 mm in Example 2, 488.68 mm in Examples
  7 and 8); en_normal does not know the throat and uses h - 2 tf, (b - tw)/2 (the synthetic
  sections below carry the manual's flat widths where an exact comparison needs them).
"""

import math

import pytest

from stainless_csm.comparison import en_normal as en
from stainless_csm.comparison.sections import CatalogueSection
from stainless_csm.data.repository import GradeRepository

GRADE = GradeRepository.load_default().get("1.4401")  # only the designation is used; fy is typed
GAMMA = 1.1  # Design examples use gamma_M0 = 1,1
SQRT_210_200 = math.sqrt(210 / 200)

# ---------------------------------------------------------------------------------------------
# The manual's own formulas (2006 edition), test-local
# ---------------------------------------------------------------------------------------------


def eps_2006(fy: float) -> float:
    """Manual Table 5.2: eps = [235/fy * E/210000]^0.5, E = 200000 N/mm2 (unrounded)."""
    return math.sqrt(235.0 / fy * 200_000 / 210_000)


def lambda_2006(b: float, t: float, fy: float, k: float, eps: float | None = None) -> float:
    """Manual Eq. 5.3: (b/t) / (28.4 eps sqrt(k)); eps may be the manual's printed rounding."""
    e = eps_2006(fy) if eps is None else eps
    return (b / t) / (28.4 * e * math.sqrt(k))


def rho_internal_2006(lam: float) -> float:
    """Manual Eq. 5.1 (printed p. 60): 0.772/lp - 0.079/lp^2, not above 1."""
    return min(1.0, 0.772 / lam - 0.079 / lam**2)


def rho_outstand_2006(lam: float) -> float:
    """Manual Eq. 5.2 (printed p. 60): 1/lp - 0.188/lp^2, not above 1."""
    return min(1.0, 1.0 / lam - 0.188 / lam**2)


# ---------------------------------------------------------------------------------------------
# Synthetic sections
# ---------------------------------------------------------------------------------------------


def make_section(
    shape: str,
    h: float,
    b: float,
    tf: float,
    tw: float,
    area: float,
    i_major: float,
    i_minor: float,
    w_el_major: float,
    w_el_minor: float,
    w_pl_major: float | None = None,
) -> CatalogueSection:
    """A section without radii; printed A, I, W are typed so that the manual's values are used."""
    return CatalogueSection(
        designation="SCI example",
        shape=shape,  # type: ignore[arg-type]
        table="none",
        series=None,
        h=h,
        b=b,
        tf=tf,
        tw=tw,
        r1=0.0,
        r2=0.0,
        t=None,
        leg=None,
        flange_slope_deg=None,
        mass_per_m=area * 7.85e-6,
        area_mm2=area,
        printed_zxx_mm3=w_el_major,
        printed_zyy_mm3=w_el_minor,
        w_el_major=w_el_major,
        w_el_minor=w_el_minor,
        second_moment_major=i_major,
        second_moment_minor=i_minor,
        i_uu=None,
        i_vv=None,
        w_pl_major=w_pl_major if w_pl_major is not None else 1.1 * w_el_major,
        w_pl_minor=1.1 * w_el_minor,
        idealised_area_mm2=area,
        surface_area_per_m=0.0,
        notes=(),
    )


def plate_in_compression(c: float, t: float) -> CatalogueSection:
    """An I-section whose web is the plate of interest: flat width c, thickness t (psi = 1)."""
    tf, b = 10.0, 60.0
    area = 2 * b * tf + c * t
    return make_section("I", c + 2 * tf, b, tf, t, area, 1e8, 1e7, 1e6, 1e5)


def ex2_section(flange_c: float = 94.0) -> CatalogueSection:
    """Example 2: welded 200 x 200 I, tf = tw = 6, A = 35.3 cm2, Iy = 2591.1 cm4.

    The manual's flat widths deduct the weld throat (flange c = 94 mm, web c = 182 mm); b is
    chosen so that (b - tw)/2 = flange_c. The web (c = 188 here) is Class 1 with room to spare.
    """
    b = 2 * flange_c + 6.0
    return make_section("I", 200.0, b, 6.0, 6.0, 3530.0, 2591.1e4, 1.0e7, 259.1e3, 1.0e5, 285.8e3)


def plate_girder(fy_label: str = "") -> CatalogueSection:
    """Examples 7 and 8: flanges 12 x 200, web 4 x 500, h = 524, A = 6800 mm2 (hand-computed I)."""
    i_major = 2 * (200 * 12 * 256**2 + 200 * 12**3 / 12) + 4 * 500**3 / 12
    return make_section(
        "I", 524.0, 200.0, 12.0, 4.0, 6800.0, i_major, 2 * 12 * 200**3 / 12,
        i_major / 262, 2 * 12 * 200**3 / 12 / 100, 1.2e6 * 1.1,
    )  # fmt: skip


def ex9_channel() -> CatalogueSection:
    """Example 9: 200 x 75 channel t = 5, A = 1650, Iy = 9.456e6, Wel,y = 94.56e3, Wpl = 112.9e3.

    b = 80 so that the flange flat width b - tw = 75 mm (the manual's c = 75 mm).
    """
    return make_section("channel", 200.0, 80.0, 5.0, 5.0, 1650.0, 9.456e6, 0.85e6, 94.56e3,
                        0.85e6 / 60.0, 112.9e3)  # fmt: skip


# ---------------------------------------------------------------------------------------------
# Tables 5.3 and 5.4: k_sigma
# ---------------------------------------------------------------------------------------------


def test_k_sigma_internal_matches_manual_table_5_3() -> None:
    # Manual Table 5.3 (printed p. 61): psi = 1: 4.0; 1 > psi > 0: 8.2/(1.05 + psi); 0: 7.81;
    # 0 > psi > -1: 7.81 - 6.29 psi + 9.78 psi^2; -1: 23.9; -1 > psi >= -3: 5.98 (1 - psi)^2.
    assert en.k_sigma_internal(1.0) == 4.0
    assert en.k_sigma_internal(0.5) == pytest.approx(8.2 / 1.55, abs=1e-12)  # 5.2903
    assert en.k_sigma_internal(0.0) == 7.81
    assert en.k_sigma_internal(-0.5) == pytest.approx(7.81 + 3.145 + 2.445, abs=1e-12)  # 13.4
    assert en.k_sigma_internal(-1.0) == 23.9
    assert en.k_sigma_internal(-2.0) == pytest.approx(5.98 * 9, abs=1e-12)  # 53.82
    assert en.k_sigma_internal(-3.0) == pytest.approx(5.98 * 16, abs=1e-12)  # 95.68
    # The branches meet within the printed rounding of the manual.
    assert en.k_sigma_internal(1e-9) == pytest.approx(7.81, abs=0.03)
    assert en.k_sigma_internal(-1 + 1e-9) == pytest.approx(23.9, abs=0.05)
    assert en.k_sigma_internal(-1 - 1e-9) == pytest.approx(23.9, abs=0.05)


def test_k_sigma_outstand_matches_manual_table_5_4() -> None:
    # Table 5.4, tip in compression (sigma_1 at the free edge): psi = 1: 0.43, 0: 0.57,
    # -1: 0.85, +1 >= psi >= -3: 0.57 - 0.21 psi + 0.07 psi^2.
    tip = {1.0: 0.43, 0.0: 0.57, -1.0: 0.85}
    for psi, k in tip.items():
        assert en.k_sigma_outstand(psi, tip_compressed=True) == pytest.approx(k, abs=1e-12)
    assert en.k_sigma_outstand(-3.0, tip_compressed=True) == pytest.approx(
        0.57 + 0.63 + 0.63, abs=1e-12
    )  # 1.83
    # Tip in tension (sigma_1 at the supported edge): 1: 0.43; 1 > psi > 0: 0.578/(psi + 0.34);
    # 0: 1.70; 0 > psi > -1: 1.7 - 5 psi + 17.1 psi^2; -1: 23.8.
    assert en.k_sigma_outstand(1.0, tip_compressed=False) == 0.43
    assert en.k_sigma_outstand(0.5, tip_compressed=False) == pytest.approx(0.578 / 0.84, abs=1e-12)
    assert en.k_sigma_outstand(0.0, tip_compressed=False) == 1.70
    assert en.k_sigma_outstand(-0.5, tip_compressed=False) == pytest.approx(
        1.7 + 2.5 + 4.275, abs=1e-12
    )  # 8.475
    assert en.k_sigma_outstand(-1.0, tip_compressed=False) == 23.8
    assert en.k_sigma_outstand(-1 + 1e-9, tip_compressed=False) == pytest.approx(23.8, abs=0.01)


def test_epsilon_and_lambda_scaling_against_manual() -> None:
    # eps_2025 = eps_2006 * sqrt(210/200) exactly; 27.7 vs 28.4 sqrt(200/210) = 27.7155: 0.056 %.
    for fy in (210.0, 220.0, 240.0, 280.0, 460.0, 480.0):
        assert en.epsilon(fy) == pytest.approx(eps_2006(fy) * SQRT_210_200, rel=1e-12)
    assert 28.4 * math.sqrt(200 / 210) == pytest.approx(27.7155, abs=1e-4)
    assert 27.7 / (28.4 * math.sqrt(200 / 210)) == pytest.approx(1.0, abs=6e-4)
    # Printed eps of the manual (Table 5.2): 1.4301 1.03, 1.4401 1.01, 1.4462 0.698.
    assert eps_2006(210) == pytest.approx(1.03, abs=5e-3)
    assert eps_2006(220) == pytest.approx(1.01, abs=5e-3)
    assert eps_2006(460) == pytest.approx(0.698, abs=5e-4)


def test_rho_other_sections_equals_manual_rho_except_the_internal_constant() -> None:
    # (8.4) is the manual's Eq. 5.2 (lp - 0.188)/lp^2 = 1/lp - 0.188/lp^2: identical (to 0.001
    # where the two switch to 1 between lp = 0.748 and 0.749).
    for lam in (0.3, 0.6, 0.75, 0.8, 0.83, 1.0, 1.5, 2.5):
        assert en.rho_outstand(lam, welded=False) == pytest.approx(rho_outstand_2006(lam), abs=1e-3)
    for lam in (0.9, 1.0, 1.3, 2.0):
        assert en.rho_outstand(lam, welded=False) == pytest.approx(
            rho_outstand_2006(lam), abs=1e-12
        )
    # (8.3) at psi = 1: (0.772 lp - 0.08)/lp^2, i.e. exactly 0.001/lp^2 below Eq. 5.1.
    for lam in (0.7, 0.738, 0.946, 1.3, 2.0):
        diff = rho_internal_2006(lam) - en.rho_internal(lam, 1.0, welded=False)
        assert diff == pytest.approx(0.001 / lam**2, abs=1e-12)
    # Welded formulas (8.1), (8.2) are lower than the manual for lp above their plateau.
    assert en.rho_outstand(0.8345, welded=True) == pytest.approx(0.7705, abs=5e-4)
    assert rho_outstand_2006(0.8345) == pytest.approx(0.9283, abs=5e-4)


# ---------------------------------------------------------------------------------------------
# Design Example 2: welded I 200 x 200 x 6, 1.4401, fy = 220 (sheets 2 and 3)
# ---------------------------------------------------------------------------------------------


def test_example_2_classification_and_lambda() -> None:
    # Manual: eps = 1.01; web c/t = 182/6 = 30.3 <= 33 eps: Class 1; flange c = 94, c/t = 15.7 >
    # 14.0 eps = 14.1 (the manual prints 14.0 eps, eps = 1.01): Class 4. Overall Class 4.
    sec = ex2_section()
    for welded in (False, True):
        cls = en.classify(sec, GRADE, action="compression", welded=welded, fy=220)
        by_name = {e.name: e for e in cls.elements}
        assert cls.section_class == 4
        assert by_name["flange outstand"].element_class == 4
        assert by_name["web"].element_class == 1
        assert by_name["flange outstand"].c_over_t == pytest.approx(94 / 6, abs=1e-9)
        assert cls.epsilon == pytest.approx(1.01 * SQRT_210_200, abs=0.01)
    other = en.classify(sec, GRADE, action="compression", welded=False, fy=220)
    flange = next(e for e in other.elements if e.name == "flange outstand")
    # Manual limit 14.0 eps_2006 = 14.12; en_normal 14 eps_2025 = 14.47 (+2.47 %, the eps factor).
    assert flange.limit_class3 == pytest.approx(14.0 * 1.01, abs=0.05 * 14)
    assert flange.limit_class3 / (14.0 * eps_2006(220)) == pytest.approx(SQRT_210_200, rel=1e-12)
    # Web limit 33 eps: manual 33.3, en_normal 34.1 (same ratio).
    web = next(e for e in other.elements if e.name == "web")
    assert web.limit_class1 / (33.0 * eps_2006(220)) == pytest.approx(SQRT_210_200, rel=1e-12)
    # Welded (Table 7.3, 11.5 eps) is a stricter Class 3 limit than the manual's 14 eps: 11.89
    # against 14.12 (-16 %); the flange is Class 4 either way.
    welded = en.classify(sec, GRADE, action="compression", welded=True, fy=220)
    wf = next(e for e in welded.elements if e.name == "flange outstand")
    assert wf.limit_class3 == pytest.approx(11.5 * en.epsilon(220), rel=1e-12)


def test_example_2_effective_width_k_lambda_rho() -> None:
    # Manual: psi = 1, k = 0.43 (Table 5.4), lp = (94/6)/(28.4 x 1.01 x sqrt(0.43)) = 0.833,
    # rho = 1/0.833 - 0.188/0.833^2 = 0.93 (printed), b_eff = 87.4 mm.
    printed_lambda = lambda_2006(94, 6, 220, 0.43, eps=1.01)
    assert printed_lambda == pytest.approx(0.833, abs=5e-4)
    assert rho_outstand_2006(printed_lambda) == pytest.approx(0.93, abs=2e-3)
    sec = ex2_section()
    eff = en.effective_section(sec, GRADE, action="compression", welded=False, fy=220)
    flange = eff.plates[0]
    assert flange.psi == 1.0
    assert flange.k_sigma == 0.43
    # Exact eps (1.0087 instead of the printed 1.01): lp = 0.8341; en_normal 0.8345 (27.7).
    exact = lambda_2006(94, 6, 220, 0.43)
    assert flange.lambda_p == pytest.approx(exact, rel=6e-4)
    assert flange.lambda_p == pytest.approx(0.833, abs=2.5e-3)  # printed rounding of eps
    # rho (8.4) equals Eq. 5.2 at the same lp: 0.9283 (the manual's 0.93 is rounded; its eps is).
    assert flange.rho == pytest.approx(rho_outstand_2006(flange.lambda_p), abs=1e-12)
    assert flange.rho == pytest.approx(0.93, abs=2.5e-3)
    # Welded (8.2): rho = 0.7705, i.e. 0.158 below the manual's 0.93 (-17 %).
    welded = en.effective_section(sec, GRADE, action="compression", welded=True, fy=220)
    assert welded.plates[0].rho == pytest.approx(0.7705, abs=5e-4)
    assert welded.plates[0].rho - 0.93 == pytest.approx(-0.16, abs=3e-3)
    assert welded.plates[0].rho_other_fabrication == pytest.approx(flange.rho, abs=1e-12)


def test_example_2_effective_area_and_modulus() -> None:
    # Printed: Aeff = 35.3 - 4 x 0.07 x 94 x 6 x 1e-2 = 33.7 cm2 (compression); 34.5 cm2 (major
    # axis bending); Weff,y = 246.1 cm3 (Ieff = 2515.1 cm4).
    sec = ex2_section()
    comp = en.effective_section(sec, GRADE, action="compression", welded=False, fy=220)
    bend = en.effective_section(sec, GRADE, action="bending_major", welded=False, fy=220)
    # welded=False (same rho as the manual): A_eff 3368.3 vs 3370 (-0.05 %, printed 33.7 cm2),
    # A_eff,bending 3449.2 vs 3450 (-0.02 %), W_eff 245.74 vs 246.1 cm3 (-0.15 %): the residual is
    # the manual's rounding of rho (0.93 vs 0.9283) and eps.
    assert comp.area_eff == pytest.approx(3370.0, rel=2e-3)
    assert bend.area_eff == pytest.approx(3450.0, rel=2e-3)
    assert bend.w_eff == pytest.approx(246.1e3, rel=2e-3)
    assert bend.converged
    # The same section as welded (the production choice): A_eff 3012 (-10.6 %), W_eff 216.2 cm3
    # (-12.1 %) against the manual, because rho falls from 0.93 to 0.77 (Formula (8.2)).
    comp_w = en.effective_section(sec, GRADE, action="compression", welded=True, fy=220)
    bend_w = en.effective_section(sec, GRADE, action="bending_major", welded=True, fy=220)
    assert comp_w.area_eff / 3370.0 - 1 == pytest.approx(-0.106, abs=3e-3)
    assert bend_w.w_eff is not None
    assert bend_w.w_eff / 246.1e3 - 1 == pytest.approx(-0.121, abs=3e-3)
    # Hand check of the welded A_eff with the module's own rho: 4 (1 - 0.7705) x 94 x 6.
    assert comp_w.area_eff == pytest.approx(3530 - 4 * (1 - 0.7705) * 94 * 6, rel=1e-3)


# ---------------------------------------------------------------------------------------------
# Design Examples 3 and 11: internal flange of trapezoidal sheeting, psi = 1, k = 4
# ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("fy", "eps_printed", "lam_printed", "rho_printed", "rho_8_3", "rho_welded"),
    [
        # Example 3 (1.4003, fy = 280): bp = 22.5, t = 0.6, eps = 0.894, lp = 0.738, rho = 0.901.
        # (8.3) gives 0.8983 (-0.003, the 0.001/lp^2 constant and 0.056 %); (8.1) welded 0.8645
        # (-4.1 %).
        (280.0, 0.894, 0.738, 0.901, 0.8983, 0.8645),
        # Example 11 (1.4401 CP500, fy = 460): eps = 0.698, lp = 0.946, rho = 0.728.
        # (8.3) gives 0.7260 (-0.002); (8.1) welded 0.6783 (-6.8 %).
        (460.0, 0.698, 0.946, 0.728, 0.7260, 0.6783),
    ],
)
def test_examples_3_and_11_internal_flange(
    fy: float,
    eps_printed: float,
    lam_printed: float,
    rho_printed: float,
    rho_8_3: float,
    rho_welded: float,
) -> None:
    # The sheeting itself is not an en_normal shape; its compression flange is an internal plate
    # (bp = 22.5 mm, t = 0.6 mm, psi = 1). The same plate is the web of a synthetic I-section in
    # uniform compression, so en_normal's own lambda_p and rho code runs on the manual's inputs.
    assert lambda_2006(22.5, 0.6, fy, 4.0, eps=eps_printed) == pytest.approx(lam_printed, abs=1e-3)
    assert rho_internal_2006(lam_printed) == pytest.approx(rho_printed, abs=1e-3)
    sec = plate_in_compression(22.5, 0.6)
    web = en.effective_section(sec, GRADE, action="compression", welded=False, fy=fy).plates[-1]
    assert web.name == "web"
    assert (web.psi, web.k_sigma) == (1.0, 4.0)
    assert web.lambda_p == pytest.approx(lambda_2006(22.5, 0.6, fy, 4.0), rel=6e-4)
    assert web.lambda_p == pytest.approx(lam_printed, abs=1.5e-3)
    assert web.rho == pytest.approx(rho_8_3, abs=5e-4)
    assert web.rho == pytest.approx(rho_printed, abs=3.5e-3)
    web_w = en.effective_section(sec, GRADE, action="compression", welded=True, fy=fy).plates[-1]
    assert web_w.rho == pytest.approx(rho_welded, abs=5e-4)
    assert web_w.rho < rho_printed - 0.03


# ---------------------------------------------------------------------------------------------
# Design Examples 7 and 8: welded plate girder, web Class 4 in bending
# ---------------------------------------------------------------------------------------------


def manual_plate_girder(fy: float) -> tuple[float, float, float, float, float, float]:
    """The manual's own procedure for Examples 7 and 8 (psi = -1 on the gross web, k = 23.9).

    Returns lp, rho, b_eff, A_eff, e_eff (from the top flange centroid), I_eff.
    Layout: flange 200 x 12, web depth hw = 500, weld throat 4 (2 x sqrt 2 x 4 off the web).
    The top web part is be1 + 4 sqrt 2, then be2 above the neutral-axis zone, then hw/2 in tension.
    """
    bf, tf, hw, tw = 200.0, 12.0, 500.0, 4.0
    s = math.sqrt(2) * 4
    d = hw - 2 * s
    lam = lambda_2006(d, tw, fy, 23.9)
    rho = rho_internal_2006(lam)
    b_eff = rho * d / 2
    be1, be2 = 0.4 * b_eff, 0.6 * b_eff
    parts = [  # area, centroid from the top flange centroid, own inertia
        (bf * tf, 0.0, bf * tf**3 / 12),
        (bf * tf, hw + tf, bf * tf**3 / 12),
        ((be1 + s) * tw, 0.5 * tf + 0.5 * (be1 + s), tw * (be1 + s) ** 3 / 12),
        (be2 * tw, 0.5 * (hw + tf) - be2 / 2, tw * be2**3 / 12),
        (hw / 2 * tw, 0.75 * hw + 0.5 * tf, tw * (hw / 2) ** 3 / 12),
    ]
    area = sum(p[0] for p in parts)
    e = sum(p[0] * p[1] for p in parts) / area
    inertia = sum(p[2] + p[0] * (e - p[1]) ** 2 for p in parts)
    return lam, rho, b_eff, area, e, inertia


@pytest.mark.parametrize(
    ("fy", "lam", "rho", "b_eff", "a_eff", "i_eff", "e_printed"),
    [
        (480.0, 1.29, 0.55, 134.76, 6361.7, 3.472e8, 266.4),  # Example 7, 1.4162
        (460.0, 1.26, 0.562, 137.3, 6372.2, 3.475e8, 266.4),  # Example 8, 1.4462
    ],
)
def test_plate_girder_manual_reproduction(
    fy: float, lam: float, rho: float, b_eff: float, a_eff: float, i_eff: float, e_printed: float
) -> None:
    # Checks the transcription of the manual's procedure against its printed numbers
    # (sheet 5 of Example 7; sheets 3 and 4 of Example 8) before anything is compared to en_normal.
    lam_m, rho_m, b_m, a_m, e_m, i_m = manual_plate_girder(fy)
    assert lam_m == pytest.approx(lam, abs=5e-3)
    assert rho_m == pytest.approx(rho, abs=2e-3)
    assert b_m == pytest.approx(b_eff, abs=0.1)
    assert a_m == pytest.approx(a_eff, abs=0.1)
    assert i_m == pytest.approx(i_eff, rel=5e-4)
    # The printed e_eff = 266.4 is not reproduced exactly (265.3 here, -0.4 %); it is not asserted
    # more tightly because only Ieff and Aeff are printed with consistent digits.
    assert e_m == pytest.approx(e_printed, abs=1.5)
    # k = 23.9 (Table 5.3, psi = -1) is en_normal's value too.
    assert en.k_sigma_internal(-1.0) == 23.9


@pytest.mark.parametrize(
    # fy, printed web c/(t eps), printed flange c/(t eps), manual-geometry flange c, Weff ref
    ("fy", "web_ct_over_eps", "flange_ct_over_eps"),
    [(480.0, 178.9, 11.3), (460.0, 175.1, 11.0)],
)
def test_plate_girder_classification(
    fy: float, web_ct_over_eps: float, flange_ct_over_eps: float
) -> None:
    # Manual: web c = 500 - 2 x sqrt2 x 4 = 488.68, web c/(t eps) = 178.9 (Ex 7) / 175.1 (Ex 8)
    # against 90, Class 4; flange c = (200 - 4 - 2 sqrt2 x 4)/2 = 92.34, c/(t eps) = 11.3 / 11.0
    # against 14, Class 3; overall Class 4.
    eps = eps_2006(fy)
    assert 488.68 / 4 / eps == pytest.approx(web_ct_over_eps, abs=0.5)
    assert (92.34 / 12) / eps == pytest.approx(flange_ct_over_eps, abs=0.1)
    # en_normal with the manual's flat widths (b = 188.68 gives flange c = 92.34, h = 512.68 gives
    # web c = 488.68; the printed A and I are the real section's).
    manual_geom = make_section(
        "I", 512.68, 188.68, 12.0, 4.0, 6800.0, 3.56e8, 1.4e7, 1.36e6, 1.4e5, 1.5e6
    )
    for welded, flange_class in ((False, 3), (True, 3)):
        cls = en.classify(manual_geom, GRADE, action="bending_major", welded=welded, fy=fy)
        by_name = {e.name: e for e in cls.elements}
        assert by_name["web"].element_class == 4
        assert by_name["flange outstand"].element_class == flange_class
        assert cls.section_class == 4
    # With the flat widths en_normal derives (no weld throat: web c = 500, flange c = 98) the
    # welded flange of Example 7 is Class 4 (c/t = 8.17 > 11.5 eps = 8.05) where the manual has
    # Class 3. Example 8 stays Class 3 (limit 8.22). Cold-formed/other limits give Class 3 both.
    girder = plate_girder()
    for welded in (False, True):
        cls = en.classify(girder, GRADE, action="bending_major", welded=welded, fy=fy)
        flange = next(e for e in cls.elements if e.name == "flange outstand")
        expected = 4 if (welded and fy == 480.0) else 3
        assert flange.element_class == expected
        assert next(e for e in cls.elements if e.name == "web").element_class == 4


@pytest.mark.parametrize(
    ("fy", "w_ref", "a_ref", "tol_other", "tol_welded"),
    [
        # Example 7: manual Aeff 6361.7 mm2, Ieff 3.472e8, e_eff 266.4: Weff = Ieff/(e + tf/2) =
        # 1.2746e6 mm3. en_normal: other 6319.7 mm2 (-0.66 %) and 1.2729e6 (-0.13 %); welded 6230.9
        # (-2.1 %) and 1.2549e6 (-1.5 %).
        (480.0, 3.472e8 / (266.4 + 6.0), 6361.7, 0.007, 0.022),
        # Example 8: Aeff 6372.2, Ieff 3.475e8: Weff = 1.2757e6 (the printed 1.293e6 is 1.4 % above
        # its own Ieff/e: not used). en_normal: other 6332.3 (-0.63 %) and 1.2750e6 (-0.05 %);
        # welded 6255.9 (-1.8 %) and 1.2623e6 (-1.05 %).
        (460.0, 3.475e8 / (266.4 + 6.0), 6372.2, 0.007, 0.019),
    ],
)
def test_plate_girder_effective_section(
    fy: float, w_ref: float, a_ref: float, tol_other: float, tol_welded: float
) -> None:
    girder = plate_girder()
    other = en.effective_section(girder, GRADE, action="bending_major", welded=False, fy=fy)
    welded = en.effective_section(girder, GRADE, action="bending_major", welded=True, fy=fy)
    assert other.converged and welded.converged
    assert other.w_eff is not None and welded.w_eff is not None
    # Web psi is iterated (-0.92) where the manual uses the gross value -1: k_sigma 21.9 vs 23.9.
    web = next(p for p in other.plates if p.name == "web")
    assert web.psi is not None and web.k_sigma is not None
    assert -1.0 < web.psi < -0.9
    assert web.k_sigma == pytest.approx(en.k_sigma_internal(web.psi), abs=1e-12)
    assert web.k_sigma == pytest.approx(21.9, abs=0.1)
    assert other.area_eff == pytest.approx(a_ref, rel=tol_other)
    assert other.w_eff == pytest.approx(w_ref, rel=0.003)
    assert welded.area_eff == pytest.approx(a_ref, rel=tol_welded)
    assert welded.w_eff == pytest.approx(w_ref, rel=0.02)
    # Direction of the difference: welded rho (8.1) is lower for psi near -1 as well.
    assert welded.area_eff < other.area_eff
    assert welded.w_eff < other.w_eff


# ---------------------------------------------------------------------------------------------
# Design Example 9: cold formed channel 200 x 75 x 5, 1.4401, fy = 240, bending about y
# ---------------------------------------------------------------------------------------------


def test_example_9_manual_reproduction_with_printed_eps() -> None:
    # The manual's numbers with its printed eps = 0.97: lp = 0.830, rho = 0.932, Aeff = 1625 mm2,
    # Ieff = 9.21e6, Weff = 90.69e3, Mc,Rd = 19.79 kNm.
    lam = lambda_2006(75, 5, 240, 0.43, eps=0.97)
    rho = rho_outstand_2006(lam)
    assert lam == pytest.approx(0.830, abs=5e-4)
    assert rho == pytest.approx(0.932, abs=5e-4)
    a_eff = 1650 - (1 - rho) * 75 * 5
    assert a_eff == pytest.approx(1625, abs=1.0)
    # eps = 0.9657 (unrounded) instead of 0.97 makes lp 0.8341 and the manual's own formula
    # give rho = 0.9284: the printed 0.932 is 0.4 % high from eps rounding.
    assert eps_2006(240) == pytest.approx(0.9657, abs=1e-4)
    assert lambda_2006(75, 5, 240, 0.43) == pytest.approx(0.8341, abs=1e-4)


def test_example_9_classification_and_effective_properties() -> None:
    sec = ex9_channel()
    cls = en.classify(sec, GRADE, action="bending_major", welded=False, fy=240)
    by_name = {e.name: e for e in cls.elements}
    # Manual: web c/t = 38 <= 72 eps = 69.8: Class 1; flange c/t = 15 > 14 eps = 13.6: Class 4.
    assert by_name["web"].c_over_t == 38.0
    assert by_name["flange outstand"].c_over_t == 15.0
    assert by_name["web"].element_class == 1
    assert by_name["flange outstand"].element_class == 4
    assert cls.section_class == 4
    # Limits: en_normal 72 eps_2025 = 71.5 vs 69.8 (+2.4 %: eps_2025/eps_2006 = 1.0247 on
    # 0.97 -> 0.9657 rounding), flange 14 eps = 13.85 vs 13.6.
    assert by_name["web"].limit_class1 == pytest.approx(72 * en.epsilon(240), rel=1e-12)
    assert by_name["flange outstand"].limit_class3 == pytest.approx(13.85, abs=0.01)
    eff = en.effective_section(sec, GRADE, action="bending_major", welded=False, fy=240)
    flange = next(p for p in eff.plates if p.name == "top flange outstand")
    assert (flange.psi, flange.k_sigma) == (1.0, 0.43)
    # Manual lp 0.830 (printed eps = 0.97) vs en_normal 0.8345 (+0.5 %: all from eps rounding;
    # against the unrounded manual formula the difference is +0.05 %).
    assert flange.lambda_p == pytest.approx(0.830, abs=5e-3)
    assert flange.lambda_p == pytest.approx(lambda_2006(75, 5, 240, 0.43), rel=6e-4)
    # rho 0.9283 vs printed 0.932 (-0.004), same Eq. 5.2.
    assert flange.rho == pytest.approx(rho_outstand_2006(flange.lambda_p), abs=1e-12)
    assert flange.rho == pytest.approx(0.932, abs=5e-3)
    # Aeff 1623.1 vs 1625 mm2 (-0.12 %), Weff 90.50e3 vs 90.69e3 mm3 (-0.21 %).
    assert eff.area_eff == pytest.approx(1625.0, rel=2e-3)
    assert eff.w_eff == pytest.approx(90.69e3, rel=3e-3)
    # The web is fully effective with psi iterated to -0.967 (manual: fully effective).
    web = next(p for p in eff.plates if p.name == "web")
    assert web.rho == 1.0 and web.removed_width == 0.0
    res = en.bending_resistance_major(sec, GRADE, GAMMA, welded=False, fy=240)
    # Mc,Rd = 90.50e3 x 240 / 1.1 = 19.75 kNm vs 19.79 kNm printed (-0.22 %).
    assert res.section_class == 4
    assert res.value / 1e6 == pytest.approx(19.79, rel=3e-3)
    # With the 2025 welded rho the same plate loses more width: Weff -9.9 % (not the manual's case).
    welded = en.effective_section(sec, GRADE, action="bending_major", welded=True, fy=240)
    assert welded.w_eff is not None and eff.w_eff is not None
    assert welded.w_eff / eff.w_eff - 1 == pytest.approx(-0.099, abs=5e-3)


# ---------------------------------------------------------------------------------------------
# Classification only: Examples 10, 12, 13, 14 (hollow and lipped sections)
# ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("label", "fy", "c", "t", "manual_class"),
    [
        # Example 10: RHS 100 x 50 x 6, fy = 220, web c = h - 3t = 82, c/t = 13.7, Class 1.
        ("Ex10 RHS web", 220.0, 82.0, 6.0, 1),
        # Example 13: annealed 80 x 80 x 5 (c = 65, c/t = 13), 50 x 50 x 3 (c = 41, 13.7), all
        # fy = 210, and CP500 70 x 70 x 4 (c = 58, 14.5), 40 x 40 x 3 (c = 31, 10.3), fy = 460.
        ("Ex13 80x80x5", 210.0, 65.0, 5.0, 1),
        ("Ex13 50x50x3", 210.0, 41.0, 3.0, 1),
        ("Ex13 70x70x4", 460.0, 58.0, 4.0, 1),
        ("Ex13 40x40x3", 460.0, 31.0, 3.0, 1),
        # Example 14: 80 x 80 x 3.75, c = 79.9 - 3 x 3.75 = 68.65, c/t = 18.3, fy = 230 (limit
        # 33 eps = 32.5) and average fy = 326 (limit 27.4), Class 1 both.
        ("Ex14 fy 230", 230.0, 79.9 - 3 * 3.75, 3.75, 1),
        ("Ex14 fy 326", 326.0, 79.9 - 3 * 3.75, 3.75, 1),
        # Example 12: lipped channel flange, internal part in compression: c = 115.6, t = 5,
        # c/t = 23.12 against 33 eps = 23.03 (fails) and 35 eps = 24.43: Class 2 in the manual.
        ("Ex12 flange", 460.0, 115.6, 5.0, 2),
    ],
)
def test_compression_class_of_internal_plates(
    label: str, fy: float, c: float, t: float, manual_class: int
) -> None:
    cls = en.classify(plate_in_compression(c, t), GRADE, action="compression", welded=False, fy=fy)
    web = next(e for e in cls.elements if e.name == "web")
    manual_limits = [lim * eps_2006(fy) for lim in (33.0, 35.0, 37.0)]
    # Manual class from its own limits and eps.
    from_manual = next((i for i, lim in enumerate(manual_limits, 1) if c / t <= lim), 4)
    assert from_manual == manual_class, label
    # en_normal limits are the manual's times sqrt(210/200), exactly (eps_2025 / eps_2006).
    assert web.limit_class1 == pytest.approx(manual_limits[0] * SQRT_210_200, rel=1e-12)
    assert web.limit_class2 == pytest.approx(manual_limits[1] * SQRT_210_200, rel=1e-12)
    assert web.limit_class3 == pytest.approx(manual_limits[2] * SQRT_210_200, rel=1e-12)
    if label == "Ex12 flange":
        # The eps difference flips this one: 23.12 <= 33 x 0.7148 = 23.59, so en_normal gives
        # Class 1 where the manual gives Class 2 (the boundary case, +2.5 % on the limit).
        assert web.element_class == 1
    else:
        assert web.element_class == manual_class, label


def test_example_12_web_and_lip() -> None:
    # Web in bending: c = 150.6, c/t = 30.12 <= 72 eps = 50.26: Class 1. en_normal limit 51.5.
    web = make_section("I", 150.6 + 10.0, 80.0, 5.0, 5.0, 3000.0, 1e8, 1e7, 1e6, 1e5)
    cls = en.classify(web, GRADE, action="bending_major", welded=False, fy=460)
    w = next(e for e in cls.elements if e.name == "web")
    assert w.c_over_t == pytest.approx(30.12, abs=1e-9)
    assert w.element_class == 1
    assert w.limit_class1 == pytest.approx(72 * en.epsilon(460), rel=1e-12)  # 51.46, manual 50.26
    # Lip: outstand c = 25.3, t = 5, c/t = 5.06 <= 9 eps = 6.28 (manual), 6.43 (en_normal).
    lip = make_section("I", 40.0, 2 * 25.3 + 5.0, 5.0, 5.0, 2000.0, 1e8, 1e7, 1e6, 1e5)
    cls = en.classify(lip, GRADE, action="compression", welded=False, fy=460)
    flange = next(e for e in cls.elements if e.name == "flange outstand")
    assert flange.c_over_t == pytest.approx(5.06, abs=1e-9)
    assert flange.element_class == 1
    assert flange.limit_class1 == pytest.approx(9 * en.epsilon(460), rel=1e-12)
    assert flange.limit_class1 / (9 * eps_2006(460)) == pytest.approx(SQRT_210_200, rel=1e-12)
