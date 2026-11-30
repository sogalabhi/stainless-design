"""Stainless normal method (EN 1993-1-4:2025, 7.5 and 8.2), cross-section level.

Hand calculations are written out in the comments. Sources: EN 1993-1-4:2025 5.1.5(3) (epsilon),
Tables 7.2 to 7.4, Formulas (8.1) to (8.8); k_sigma from the SCI Design Manual Tables 5.3 and 5.4.
"""

import itertools
import math

import pytest

from stainless_csm.comparison import en_normal as en
from stainless_csm.comparison.sections import (
    CatalogueSection,
    load_catalogue,
    load_hollow_catalogue,
)
from stainless_csm.core.errors import InvalidMaterialError
from stainless_csm.core.trace import SourceKind, source_of
from stainless_csm.data.repository import GradeRepository
from stainless_csm.materials.grade import Grade

REPO = GradeRepository.load_default()
G1 = REPO.get("1.4301")  # fy = 210 (Table 5.1)
G2 = REPO.get("1.4462")  # fy = 450 (Table 5.1)
EPS1 = math.sqrt(235 / 210)  # = 1.05785
EPS2 = math.sqrt(235 / 450)  # = 0.72264
GAMMA = 1.1  # typed by the test; 8.1(1) NOTE recommends 1,10

CATALOGUE = load_catalogue()


def section(designation: str, **match: float) -> CatalogueSection:
    rows = [
        s
        for s in CATALOGUE
        if s.designation == designation and all(getattr(s, k) == v for k, v in match.items())
    ]
    assert rows, designation
    return rows[0]


def i_section(h: float, b: float, tf: float, tw: float) -> CatalogueSection:
    """A constructed doubly symmetric I-section without radii (all properties by formula)."""
    area = 2 * b * tf + (h - 2 * tf) * tw
    i_major = (b * h**3 - (b - tw) * (h - 2 * tf) ** 3) / 12
    i_minor = (2 * tf * b**3 + (h - 2 * tf) * tw**3) / 12
    w_pl_major = b * tf * (h - tf) + tw * (h - 2 * tf) ** 2 / 4
    w_pl_minor = tf * b**2 / 2 + (h - 2 * tf) * tw**2 / 4
    return CatalogueSection(
        "constructed I", "I", "none", None, h, b, tf, tw, 0.0, 0.0, None, None, None,
        area * 7.85e-6, area, i_major / (h / 2), i_minor / (b / 2), i_major / (h / 2),
        i_minor / (b / 2), i_major, i_minor, None, None, w_pl_major, w_pl_minor, area, 0.0, (),
    )  # fmt: skip


def channel(h: float, b: float, tf: float, tw: float) -> CatalogueSection:
    """A constructed channel without radii; minor Z taken to the flange tip (like SP 6(1))."""
    a_w, a_f = (h - 2 * tf) * tw, b * tf
    area = a_w + 2 * a_f
    x_c = (a_w * tw / 2 + 2 * a_f * b / 2) / area
    i_major = (b * h**3 - (b - tw) * (h - 2 * tf) ** 3) / 12
    i_minor = (
        (h - 2 * tf) * tw**3 / 12 + a_w * (x_c - tw / 2) ** 2
        + 2 * (tf * b**3 / 12 + a_f * (b / 2 - x_c) ** 2)
    )  # fmt: skip
    return CatalogueSection(
        "constructed C", "channel", "none", None, h, b, tf, tw, 0.0, 0.0, None, None, None,
        area * 7.85e-6, area, i_major / (h / 2), i_minor / (b - x_c), i_major / (h / 2),
        i_minor / (b - x_c), i_major, i_minor, None, None, i_major / (h / 2) * 1.1,
        i_minor / (b - x_c) * 1.1, area, 0.0, (),
    )  # fmt: skip


# --- material parameter ---


def test_epsilon_5_1_5_3() -> None:
    # 5.1.5(3), Formula (5.2): eps = sqrt(235 / fy): 1.4301 (210): sqrt(1.119048) = 1.05785;
    # 1.4462 (450): sqrt(0.522222) = 0.72264. Mild steel fy 250 gives 0.9695, so the stainless
    # limits in c/t are stricter.
    assert en.epsilon(210) == pytest.approx(1.05785, abs=1e-5)
    assert en.epsilon(450) == pytest.approx(0.72264, abs=1e-5)
    with pytest.raises(InvalidMaterialError):
        en.epsilon(0)


# --- classification, ISMB 300 ---


def test_ismb_300_geometry_and_classes_in_1_4301() -> None:
    s = section("ISMB 300")  # h 300, b 140, tf 12.4, tw 7.5, r1 14 (SP 6(1) Table I)
    # Rolled, so r1 is deducted: web c = 300 - 2(12.4) - 2(14) = 247.2, c/t = 247.2/7.5 = 32.96;
    # flange outstand c = (140 - 7.5)/2 - 14 = 52.25, c/t = 52.25/12.4 = 4.2137.
    # 1.4301, eps = 1.05785. Compression, Table 7.2 web 33 eps = 34.91 (Class 1), 35 eps = 37.02,
    # "Other" 37 eps = 39.14; Table 7.3 flange 9 eps = 9.52 (Class 1), 14 eps = 14.81.
    c = en.classify(s, G1, action="compression")
    web = next(e for e in c.elements if e.name == "web")
    flange = next(e for e in c.elements if e.name == "flange outstand")
    assert web.c == pytest.approx(247.2) and web.c_over_t == pytest.approx(32.96)
    assert flange.c == pytest.approx(52.25) and flange.c_over_t == pytest.approx(4.2137, abs=1e-4)
    assert web.limit_class1 == pytest.approx(33 * EPS1) and web.limit_class1 == pytest.approx(
        34.91, abs=0.01
    )
    assert web.limit_class3 == pytest.approx(37 * EPS1)
    assert flange.limit_class1 == pytest.approx(9 * EPS1)
    assert flange.limit_class3 == pytest.approx(14 * EPS1)
    assert (web.element_class, flange.element_class, c.section_class) == (1, 1, 1)
    # Bending, web 72 eps = 76.17, 76 eps = 80.4, 99 eps = 104.7: Class 1.
    b = en.classify(s, G1, action="bending_major")
    assert next(e for e in b.elements if e.name == "web").limit_class1 == pytest.approx(72 * EPS1)
    assert b.section_class == 1


def test_ismb_300_in_duplex_is_class_4_in_compression_only() -> None:
    s = section("ISMB 300")
    # 1.4462, eps = 0.72264: web limits 33 eps = 23.85, 35 eps = 25.29, 37 eps = 26.74 < 32.96,
    # so the web is Class 4 in compression (stricter than 1.4301 where it is Class 1).
    c = en.classify(s, G2, action="compression")
    web = next(e for e in c.elements if e.name == "web")
    assert web.limit_class1 == pytest.approx(23.85, abs=0.01)
    assert web.limit_class3 == pytest.approx(26.74, abs=0.01)
    assert web.element_class == 4 and c.section_class == 4
    # Bending: 72 eps = 52.03 > 32.96, Class 1. Flange: 9 eps = 6.50 > 4.21, Class 1.
    assert en.classify(s, G2, action="bending_major").section_class == 1
    assert en.classify(s, G2, action="bending_minor").section_class == 1


def test_welded_limits_are_stricter_and_other_class_is_reported() -> None:
    s = section("ISMB 300")
    # welded: no r1 deducted, web c = 300 - 24.8 = 275.2, c/t = 36.69. Table 7.2 compression:
    # Class 1 33 eps = 34.91 (exceeded), Class 2 35 eps = 37.02 (met): Class 2. The Class 3 limit
    # of the welded row is 35,4 eps = 37.45 against 37 eps = 39.14 in the "Other" row.
    c = en.classify(s, G1, action="compression", welded=True)
    web = next(e for e in c.elements if e.name == "web")
    assert web.c == pytest.approx(275.2)
    assert web.limit_class3 == pytest.approx(35.4 * EPS1)
    assert web.element_class == 2
    assert any("welded=False" in n for n in c.notes)


def test_minor_axis_outstand_class_3_uses_k_sigma() -> None:
    # ISWB 300 in 1.4462: flange c = (200 - 7.4)/2 - 11 = 85.3, t = 10, c/t = 8.53 (Table 7.3).
    # Class 1 and 2 limits 9 eps = 6.50 and 10 eps = 7.23; Class 3 (rolled, "Other") for bending
    # 21,0 eps sqrt(k_sigma) with psi = (tw/2 + r1)/(b/2) = (3.7 + 11)/100 = 0.147,
    # k = 0.57 - 0.21(0.147) + 0.07(0.147)^2 = 0.5407, limit = 21 (0.72264) sqrt(0.5407) = 11.16.
    s = section("ISWB 300")
    c = en.classify(s, G2, action="bending_minor")
    flange = next(e for e in c.elements if e.name == "flange outstand")
    assert flange.c_over_t == pytest.approx(8.53)
    assert flange.limit_class3 == pytest.approx(11.16, abs=0.01)
    assert flange.element_class == 3


def test_angle_class_follows_table_7_4() -> None:
    s = next(x for x in CATALOGUE if x.shape == "equal_angle" and x.leg == 50 and x.t == 6)
    # Table 7.4: h/t = 50/6 = 8.333 <= 15 eps; (b + h)/(2 t) = 8.333 <= 11.5 eps.
    # 1.4301: 11.5 (1.05785) = 12.17, Class 3. 1.4462: 11.5 (0.72264) = 8.311 < 8.333, Class 4.
    assert en.classify(s, G1).section_class == 3
    c2 = en.classify(s, G2)
    assert c2.section_class == 4
    crit = next(e for e in c2.elements if e.name == "angle (b + h)/(2 t)")
    assert crit.limit_class3 == pytest.approx(8.3105, abs=1e-3)
    # The leg outstand (Table 7.3) c = 50 - 6 - r1(6) = 38, c/t = 6.33 on its own is Class 1.
    leg = next(e for e in c2.elements if e.name == "leg")
    assert leg.c_over_t == pytest.approx(38 / 6) and leg.element_class == 1


# --- reduction factors and k_sigma ---


def test_rho_formulas_hand_values() -> None:
    # (8.3), psi = 1: limit = 0.386 + sqrt(0.089 - 0.02) = 0.6487; lambda 0.8: rho =
    # (0.772 (0.8) - 0.02 (4)) / 0.64 = (0.6176 - 0.08)/0.64 = 0.84000.
    assert en.rho_internal(0.8, 1.0, welded=False) == pytest.approx(0.84)
    # (8.1), psi = 1, lambda 0.8: (0.655 (0.8) - 0.003 (4)) / 0.64 = (0.524 - 0.012)/0.64 = 0.8.
    assert en.rho_internal(0.8, 1.0, welded=True) == pytest.approx(0.8)
    # (8.4), lambda 0.9: (0.9 - 0.188)/0.81 = 0.87901.
    # (8.2), lambda 0.9: (0.5895 - 0.01)/0.81 = 0.71543.
    assert en.rho_outstand(0.9, welded=False) == pytest.approx(0.87901, abs=1e-5)
    assert en.rho_outstand(0.9, welded=True) == pytest.approx(0.71543, abs=1e-5)
    # Below the limits rho = 1.
    assert en.rho_internal(0.3, 0.0, welded=False) == 1.0
    assert en.rho_outstand(0.7, welded=False) == 1.0


@pytest.mark.parametrize("welded", [False, True])
def test_rho_never_increases_with_slenderness_and_is_nearly_continuous(welded: bool) -> None:
    for psi in (1.0, 0.0, -1.0):
        previous = 1.0
        for i in range(1, 400):
            lam = i * 0.01
            rho = en.rho_internal(lam, psi, welded=welded)
            assert rho <= previous + 1e-3  # the printed formulas jump by <= 0.5 % at the limit
            assert 0 < rho <= 1
            previous = rho
    previous = 1.0
    for i in range(1, 400):
        rho = en.rho_outstand(i * 0.01, welded=welded)
        assert rho <= previous + 1e-3
        previous = rho


def test_k_sigma_tables_5_3_and_5_4() -> None:
    # SCI Table 5.3: 4.0 at psi 1, 7.81 at 0, 23.9 at -1, 5.98 (1 - psi)^2 below.
    assert en.k_sigma_internal(1.0) == 4.0
    assert en.k_sigma_internal(0.0) == 7.81
    assert en.k_sigma_internal(-1.0) == 23.9
    assert en.k_sigma_internal(-2.0) == pytest.approx(5.98 * 9)
    assert en.k_sigma_internal(0.5) == pytest.approx(8.2 / 1.55)
    # Table 5.4, tip compressed: 0.43, 0.57, 0.85;
    # tip in tension (sigma_1 at the root): 0.43, 1.70, 23.8.
    assert en.k_sigma_outstand(1.0, tip_compressed=True) == pytest.approx(0.43)
    assert en.k_sigma_outstand(0.0, tip_compressed=True) == pytest.approx(0.57)
    assert en.k_sigma_outstand(-1.0, tip_compressed=True) == pytest.approx(0.85)
    assert en.k_sigma_outstand(0.0, tip_compressed=False) == pytest.approx(1.70)
    assert en.k_sigma_outstand(-1.0, tip_compressed=False) == pytest.approx(23.8)
    assert en.k_sigma_outstand(1.0, tip_compressed=False) == pytest.approx(0.43)
    with pytest.raises(ValueError):
        en.k_sigma_internal(-3.5)
    # k grows as psi falls (more of the element in tension) and is continuous at the junctions.
    values = [en.k_sigma_internal(1 - 0.01 * i) for i in range(401)]
    assert all(b >= a - 1e-9 for a, b in itertools.pairwise(values))
    assert abs(en.k_sigma_internal(1e-4) - en.k_sigma_internal(-1e-4)) < 0.01
    assert abs(en.k_sigma_internal(-1 + 1e-4) - en.k_sigma_internal(-1 - 1e-4)) < 0.05


# --- Class 4, compression ---


def test_class_4_compression_rolled_ismb_450_in_1_4301() -> None:
    s = section("ISMB 450")  # h 450, b 150, tf 17.4, tw 9.4, r1 15, A 9227 mm2
    c = en.classify(s, G1, action="compression")
    assert c.section_class == 4  # web c = 450 - 34.8 - 30 = 385.2, c/t = 40.98 > 37 eps = 39.14
    # lambda_p (8.5) = 40.98 / (27.7 x 1.05785 x sqrt(4)) = 40.98 / 58.604 = 0.6993.
    # rho (8.3), psi = 1: (0.772 (0.6993) - 0.02 (4)) / 0.6993^2
    # = (0.53986 - 0.08)/0.48902 = 0.9404.
    # Ineffective area = (1 - 0.9404) (385.2) (9.4) = 215.8 mm2;
    # A_eff = 9227 - 215.8 = 9011.2 mm2.
    e = en.effective_section(s, G1, action="compression", welded=False)
    web = next(p for p in e.plates if p.name == "web")
    assert web.psi == pytest.approx(1.0) and web.k_sigma == pytest.approx(4.0)
    assert web.lambda_p == pytest.approx(0.6993, abs=2e-4)
    assert web.rho == pytest.approx(0.9404, abs=2e-4)
    assert e.area_eff == pytest.approx(9011.2, abs=0.5)
    assert e.e_n_major == pytest.approx(0.0, abs=1e-6)  # symmetric: no shift
    # Resistance (8.7): A_eff fy / gamma_M0 = 9011.2 x 210 / 1.1 = 1 720 300 N.
    n = en.axial_compression_resistance(s, G1, GAMMA)
    assert n.section_class == 4 and n.basis == "A_eff f_y"
    assert n.value == pytest.approx(9011.2 * 210 / 1.1, rel=1e-4)


def test_welded_formula_reported_alongside() -> None:
    s = section("ISMB 450")
    # welded = True: no radius deducted, c = 450 - 34.8 = 415.2, c/t = 44.17,
    # lambda = 44.17 / 58.604 = 0.7537, (8.1) with psi = 1:
    # (0.655 (0.7537) - 0.003 (4)) / 0.7537^2 = 0.4817/0.5681 = 0.8480.
    w = en.effective_section(s, G1, action="compression", welded=True)
    web = next(p for p in w.plates if p.name == "web")
    assert web.rho == pytest.approx(0.8480, abs=3e-4)
    assert any("welded=False" in n for n in w.notes)
    r = en.effective_section(s, G1, action="compression", welded=False)
    assert any("welded=True" in n and "A_eff" in n for n in r.notes)
    # Same relative slenderness, different formulas: the "other sections" rho (8.3) at 0.7537
    # is 0.8835.
    assert web.rho_other_fabrication == pytest.approx(0.8835, abs=3e-4)
    assert w.area_eff < r.area_eff


def test_duplex_ismb_300_effective_area() -> None:
    s = section("ISMB 300")
    # 1.4462: lambda = 32.96 / (27.7 x 0.72264 x 2) = 32.96 / 40.034 = 0.8233;
    # rho (8.3) = (0.772 (0.8233) - 0.08) / 0.8233^2 = 0.5557 / 0.6778 = 0.8198;
    # A_eff = 5626 - (1 - 0.8198) (247.2) (7.5) = 5626 - 334.1 = 5291.9 mm2.
    n = en.axial_compression_resistance(s, G2, GAMMA)
    assert n.section_class == 4
    assert n.section_property == pytest.approx(5291.9, abs=1.0)
    assert n.value == pytest.approx(5291.9 * 450 / 1.1, rel=2e-4)


def test_class_4_angle_in_duplex_is_not_reduced_when_leg_slenderness_is_low() -> None:
    s = next(x for x in CATALOGUE if x.shape == "equal_angle" and x.leg == 50 and x.t == 6)
    # Class 4 only through Table 7.4; (8.5) with b-bar = h = 50: lambda = 8.333 / (27.7 x 0.72264 x
    # sqrt(0.43)) = 8.333 / 13.126 = 0.6349 <= 0.748, so rho = 1 by (8.4) and A_eff = A.
    e = en.effective_section(s, G2, action="compression")
    assert all(p.lambda_p == pytest.approx(0.6349, abs=2e-4) for p in e.plates)
    assert e.area_eff == pytest.approx(s.area_mm2)


# --- Class 4, bending ---


def test_class_4_bending_ishb_225_flange_hand_check() -> None:
    s = section("ISHB 225", tw=6.5)  # h = b = 225, tf 9.1, tw 6.5, r1 10, A 5494, I 52 795 000
    c = en.classify(s, G2, action="bending_major")
    # flange c = (225 - 6.5)/2 - 10 = 99.25, c/t = 10.907 > 14 eps = 10.117: Class 4 in 1.4462.
    assert c.section_class == 4
    # lambda = 10.907 / (27.7 x 0.72264 x sqrt(0.43)) = 10.907 / 13.126 = 0.8309; (8.4):
    # rho = (0.8309 - 0.188) / 0.6904 = 0.9312. Two top outstands: removed area
    # 2 (1 - 0.9312)(99.25)(9.1) = 124.3 mm2 at z = 225 - 4.55 = 220.45 from the bottom.
    e = en.effective_section(s, G2, action="bending_major")
    top = next(p for p in e.plates if p.name == "right top flange outstand")
    assert top.rho == pytest.approx(0.9312, abs=2e-4)
    bottom = next(p for p in e.plates if p.name == "right bottom flange outstand")
    assert bottom.psi is None  # in tension
    a_rem = 2 * (1 - top.rho) * 99.25 * 9.1
    z_eff = (5494 * 112.5 - a_rem * 220.45) / (5494 - a_rem)
    own = 2 * (1 - top.rho) * 99.25 * 9.1**3 / 12
    i_eff = 52795000 + 5494 * (112.5 - z_eff) ** 2 - own - a_rem * (220.45 - z_eff) ** 2
    assert e.w_eff == pytest.approx(i_eff / (225 - z_eff), rel=1e-4)
    assert e.w_eff == pytest.approx(446_200, rel=2e-3)  # about 446 200 mm3 against W_el = 469 300
    m = en.bending_resistance_major(s, G2, GAMMA)
    assert m.section_class == 4 and m.basis == "W_eff f_y"
    assert m.value == pytest.approx(e.w_eff * 450 / 1.1)


def test_class_4_web_bending_iteration_against_independent_calculation() -> None:
    s = i_section(h=600, b=200, tf=16, tw=3)  # web c = 568, c/t = 189.3 > 99 eps = 104.7
    assert en.classify(s, G1, action="bending_major").section_class == 4
    # First pass (psi = -1, k = 23.9): lambda = 189.33 / (27.7 x 1.05785 x sqrt(23.9)) = 1.3216,
    # rho (8.3) = (0.772 (1.3216) - 0.02 (2)) / 1.3216^2 = 0.5613; bc = 568 / 2 = 284,
    # beff = 159.4, removed 124.6 mm. The neutral axis then moves towards the tension flange, psi
    # becomes less negative (-0.9 or so) and rho changes; the loop below repeats that independently.
    e = en.effective_section(s, G1, action="bending_major", welded=False)
    web = next(p for p in e.plates if p.name == "web")
    assert e.converged and 2 <= e.iterations <= 30
    h, tf, tw, c = 600.0, 16.0, 3.0, 568.0
    area = s.area_mm2
    z_na = 300.0
    for _ in range(200):
        psi = (tf - z_na) / (h - tf - z_na)
        k = (
            23.9
            if abs(psi + 1) < 1e-9
            else (7.81 - 6.29 * psi + 9.78 * psi**2 if psi > -1 else 5.98 * (1 - psi) ** 2)
        )
        lam = (c / tw) / (27.7 * EPS1 * math.sqrt(k))
        limit = 0.386 + math.sqrt(0.089 - 0.02 * psi)
        rho = 1.0 if lam <= limit else min(1.0, (0.772 * lam - 0.02 * (3 + psi)) / lam**2)
        bc = c / (1 - psi)
        beff = rho * bc
        be1 = 0.4 * beff
        removed = bc - beff
        z_strip = (h - tf) - be1 - removed / 2  # measured down from the compressed end of the web
        a = removed * tw
        z_new = (area * 300 - a * z_strip) / (area - a)
        i_eff = (
            s.second_moment_major
            + area * (300 - z_new) ** 2
            - a * (z_strip - z_new) ** 2
            - tw * removed**3 / 12
        )
        if abs(z_new - z_na) < 1e-9:
            break
        z_na = z_new
    assert web.rho == pytest.approx(rho, abs=1e-5)
    assert e.w_eff == pytest.approx(i_eff / max(h - z_new, z_new), rel=1e-5)
    assert e.w_eff < 0.97 * s.w_el_major


def test_class_3_bending_uses_elastic_modulus() -> None:
    s = section("ISWB 300")  # class 3 in 1.4462 (flange 8.53 between 7.23 and 10.12)
    m = en.bending_resistance_major(s, G2, GAMMA)
    assert m.section_class == 3 and m.basis == "W_el f_y"
    assert m.value == pytest.approx(654_800 * 450 / 1.1)  # printed Z = 654.8 cm3 x 450 / 1.1


# --- resistances ---


def test_ismb_300_class_1_resistances_in_1_4301() -> None:
    s = section("ISMB 300")  # A = 5626 mm2, W_pl (idealised) = 641 277 mm3, W_pl,minor = 125 390
    nt = en.axial_tension_resistance(s, G1, GAMMA)
    nc = en.axial_compression_resistance(s, G1, GAMMA)
    # 5626 x 210 / 1.1 = 1 074 054.5 N
    assert nt.value == pytest.approx(1_074_054.5, rel=1e-6)
    assert nc.value == pytest.approx(1_074_054.5, rel=1e-6) and nc.section_class == 1
    mj = en.bending_resistance_major(s, G1, GAMMA)
    mn = en.bending_resistance_minor(s, G1, GAMMA)
    assert mj.value == pytest.approx(s.w_pl_major * 210 / 1.1, rel=1e-9)
    assert mj.value == pytest.approx(122.43e6, rel=1e-3)  # 641 277 x 210 / 1.1
    assert mn.value == pytest.approx(s.w_pl_minor * 210 / 1.1, rel=1e-9)
    assert mj.unit == "N mm" and nt.unit == "N"
    assert nc.label == "cross-section level; no member buckling"


def test_fy_override_changes_class_and_resistance() -> None:
    s = section("ISMB 300")
    # Table 5.1 footnote a: 180 N/mm2 for hot rolled open sections in SC210;
    # eps = sqrt(235/180) = 1.1426.
    a = en.axial_compression_resistance(s, G1, GAMMA, fy=180)
    assert a.value == pytest.approx(5626 * 180 / 1.1)
    assert en.classify(s, G1, fy=180).epsilon == pytest.approx(math.sqrt(235 / 180))
    assert any("footnote a" in n for n in en.classify(s, G1).notes)


def test_gamma_is_required_and_validated() -> None:
    s = section("ISMB 300")
    with pytest.raises(TypeError):
        en.axial_compression_resistance(s, G1)  # type: ignore[call-arg]
    with pytest.raises(InvalidMaterialError):
        en.axial_compression_resistance(s, G1, 0.0)
    with pytest.raises(InvalidMaterialError):
        en.check(s, G1, -1.0, n_ed=1.0)


# --- cross-section check ---


def test_check_linear_interaction_hand_numbers() -> None:
    s = section("ISMB 300")
    # N_Rd = 1 074 054.5 N, M_y,Rd = 641 276.8 x 210 / 1.1 = 122 425 571 N mm.
    # 200 kN: 0.18622; 50 kN m: 0.40841; sum 0.59463.
    r = en.check(s, G1, GAMMA, n_ed=200e3, m_ed_major=50e6)
    assert r.utilisation_n == pytest.approx(0.18622, abs=1e-5)
    assert r.utilisation_m_major == pytest.approx(0.40841, abs=1e-5)
    assert r.utilisation == pytest.approx(0.59463, abs=1e-5)
    assert r.passes and r.governing_class == 1
    assert not en.check(s, G1, GAMMA, n_ed=900e3, m_ed_major=50e6).passes
    # Tension (negative N_Ed) uses the gross-section resistance.
    t = en.check(s, G1, GAMMA, n_ed=-300e3)
    assert t.utilisation == pytest.approx(300e3 / 1_074_054.5, abs=1e-6)
    assert "no member buckling" in t.label


def test_check_class_4_compression_adds_shift_moment_for_channel() -> None:
    c = channel(h=300, b=100, tf=12, tw=3)  # web c = 276, c/t = 92 > 37 eps = 39.1
    assert en.classify(c, G1, action="compression").section_class == 4
    e = en.effective_section(c, G1, action="compression")
    assert e.e_n_major == pytest.approx(0.0, abs=1e-6)
    assert e.e_n_minor is not None and e.e_n_minor > 0  # strip removed from the web at the back
    r = en.check(c, G1, GAMMA, n_ed=100e3)
    assert r.governing_class == 4
    assert r.delta_m_minor == pytest.approx(100e3 * e.e_n_minor)
    assert r.utilisation_m_minor > 0


def test_utilisation_increases_with_actions() -> None:
    s = section("ISMB 450")
    previous = 0.0
    for n in range(0, 800, 100):
        u = en.check(s, G1, GAMMA, n_ed=n * 1e3, m_ed_major=100e6, m_ed_minor=5e6).utilisation
        assert u > previous
        previous = u
    previous = 0.0
    for m in range(0, 500, 50):
        u = en.check(s, G1, GAMMA, n_ed=300e3, m_ed_major=m * 1e6).utilisation
        assert u > previous
        previous = u


# --- monotonic behaviour and catalogue sweep ---


def test_effective_area_falls_as_web_gets_thinner_and_as_fy_rises() -> None:
    previous_area, previous_rho = 0.0, 0.0
    for tw in (2.0, 3.0, 4.0, 5.0, 6.0):
        s = i_section(h=500, b=200, tf=14, tw=tw)
        e = en.effective_section(s, G1, action="compression")
        web = next(p for p in e.plates if p.name == "web")
        assert web.rho >= previous_rho - 1e-12
        assert e.area_eff >= previous_area  # a thicker web always carries more
        previous_area, previous_rho = e.area_eff, web.rho
    s = i_section(h=500, b=200, tf=14, tw=4)
    low = en.effective_section(s, G1, action="compression").area_eff
    high = en.effective_section(s, G2, action="compression").area_eff
    assert high <= low  # higher f_y, smaller eps, higher lambda_p


def test_class_never_improves_with_higher_yield_strength() -> None:
    for s in CATALOGUE:
        for action in ("compression", "bending_major", "bending_minor"):
            low = en.classify(s, G1, action=action).section_class
            high = en.classify(s, G2, action=action).section_class
            assert high >= low, (s.designation, action)


def test_catalogue_sweep_effective_properties_are_consistent() -> None:
    iterations = []
    for s in CATALOGUE:
        for grade in (G1, G2):
            for action in ("compression", "bending_major", "bending_minor"):
                for welded in (False, True):
                    e = en.effective_section(s, grade, action=action, welded=welded)
                    assert e.converged, (s.designation, action)
                    iterations.append(e.iterations)
                    assert e.area_eff <= e.area_gross + 1e-6
                    if e.w_eff is not None and e.w_el is not None:
                        assert 0 < e.w_eff <= e.w_el + 1e-6
    print(f"maximum passes over the SP 6(1) catalogue: {max(iterations)}")
    assert max(iterations) < 30


# --- trace and sources ---


def test_trace_flags_sci_source_for_k_sigma() -> None:
    s = section("ISMB 450")
    e = en.effective_section(s, G1, action="compression")
    k_steps = [t for t in e.trace if t.symbol.startswith("k_sigma(")]
    assert k_steps
    for step in k_steps:
        src = source_of(step)
        assert src.kind is SourceKind.TEXTBOOK
        assert src.citation == (
            "SCI Design Manual, Tables 5.3/5.4 (= EN 1993-1-5:2006 Tables 4.1, 4.2); "
            "2024 edition not checked"
        )
    assert any(t.symbol == "rho(web)" and "(8.3)" in t.clause for t in e.trace)
    assert any(t.symbol == "epsilon" and t.clause == "5.1.5(3)" for t in e.trace)
    n = en.axial_compression_resistance(s, G1, GAMMA)
    assert any(t.symbol == "N_c,Rd" and "8.2.3" in t.clause for t in n.trace)
    assert all(t.unit for t in n.trace)


def test_channel_minor_and_angle_bending_run_in_both_senses() -> None:
    c = channel(h=300, b=100, tf=12, tw=3)
    e = en.effective_section(c, G1, action="bending_minor")
    assert e.converged and e.w_eff is not None and e.w_eff <= c.w_el_minor + 1e-6
    a = next(x for x in CATALOGUE if x.shape == "equal_angle" and x.leg == 50 and x.t == 6)
    ea = en.effective_section(a, G2, action="bending_major")
    assert ea.converged and ea.w_eff is not None and ea.w_eff <= a.w_el_major + 1e-6


# --- hollow sections (IS 4923 SHS and RHS), 8.2.2(5) c = h - 3t and b - 3t ---

HOLLOW = load_hollow_catalogue()
ACTIONS: tuple[en.Action, ...] = ("compression", "bending_major", "bending_minor")


def _size(designation: str) -> tuple[float, ...]:
    """'180 x 180 x 4' and '172.0 x 92.0 x 4.8' both parse (the catalogue prints both forms)."""
    return tuple(float(x) for x in designation.split(" x "))


def hollow(designation: str) -> CatalogueSection:
    rows = [s for s in HOLLOW if _size(s.designation) == _size(designation)]
    assert len(rows) == 1, designation
    return rows[0]


def _hand_class(ratio: float, limits: tuple[float, float, float]) -> int:
    for number, limit in enumerate(limits, 1):
        if ratio <= limit + 1e-12:
            return number
    return 4


def _hand_hollow_classes(s: CatalogueSection, eps: float) -> dict[en.Action, int]:
    """Independent hand classification of a hollow section, 'other sections' limits (Table 7.2)."""
    assert s.h is not None and s.b is not None and s.t is not None
    ct_web, ct_flange = (s.h - 3 * s.t) / s.t, (s.b - 3 * s.t) / s.t
    comp = (33 * eps, 35 * eps, 37 * eps)
    bend = (72 * eps, 76 * eps, 99 * eps)
    return {
        "compression": max(_hand_class(ct_web, comp), _hand_class(ct_flange, comp)),
        "bending_major": max(_hand_class(ct_web, bend), _hand_class(ct_flange, comp)),
        "bending_minor": max(_hand_class(ct_web, comp), _hand_class(ct_flange, bend)),
    }


def test_hollow_all_88_rows_run_for_every_action() -> None:
    assert len(HOLLOW) == 88
    for grade in (G1, G2):
        for s in HOLLOW:
            for action in ACTIONS:
                eff = en.effective_section(s, grade, action=action)
                assert eff.converged
                assert eff.area_eff <= s.area_mm2 + 1e-9
            n = en.axial_compression_resistance(s, grade, GAMMA)
            m_maj = en.bending_resistance_major(s, grade, GAMMA)
            m_min = en.bending_resistance_minor(s, grade, GAMMA)
            assert n.value > 0 and m_maj.value > 0 and m_min.value > 0
            chk = en.check(s, grade, GAMMA, n_ed=0.2 * n.value, m_ed_major=0.1 * m_maj.value)
            assert chk.utilisation > 0
            assert en.axial_tension_resistance(s, grade, GAMMA).value > 0


@pytest.mark.parametrize(("grade", "eps"), [(G1, EPS1), (G2, EPS2)])
def test_hollow_classification_matches_hand_calculation_for_every_row(
    grade: Grade, eps: float
) -> None:
    class_4 = 0
    for s in HOLLOW:
        for action, expected in _hand_hollow_classes(s, eps).items():
            got = en.classify(s, grade, action=action).section_class
            assert got == expected, (s.designation, action)
            class_4 += expected == 4
    assert class_4 > 0  # thin rows do reach Class 4


def test_hollow_class_4_rows_named() -> None:
    # 1.4301 (37 eps = 39.14): only 180 x 180 x 4 (c/t = 42). 1.4462 (37 eps = 26.74): 11 rows.
    def class_4(grade: Grade) -> set[tuple[float, ...]]:
        return {
            _size(s.designation)
            for s in HOLLOW
            if en.classify(s, grade, action="compression").section_class == 4
        }

    assert class_4(G1) == {(180.0, 180.0, 4.0)}
    g2_rows = class_4(G2)
    assert len(g2_rows) == 11
    assert {(180.0, 180.0, 4.0), (180.0, 180.0, 5.0), (150.0, 150.0, 5.0)} <= g2_rows


def test_shs_180x180x4_1_4301_class_4_hand_calculation() -> None:
    # c = 180 - 3 x 4 = 168, c/t = 42; eps = 1.05785, 37 eps = 39.14 < 42: Class 4. lp = 42 /
    # (27.7 x 1.05785 x sqrt 4) = 0.71666; psi = 1, k = 4; (8.3): rho = (0.772 x 0.71666 - 0.08) /
    # 0.71666^2 = 0.92145 (lp above the 0.6487 plateau limit). Aeff = A - 4 (1 - rho) c t =
    # 2790 - 4 x 0.07855 x 168 x 4 = 2578.9 mm2.
    s = hollow("180 x 180 x 4")
    c = en.classify(s, G1, action="compression")
    assert c.section_class == 4
    assert all(e.c_over_t == pytest.approx(42.0) for e in c.elements)
    assert c.elements[0].limit_class3 == pytest.approx(37 * EPS1, rel=1e-12)
    eff = en.effective_section(s, G1, action="compression")
    lam = 42 / (27.7 * EPS1 * 2)
    rho = (0.772 * lam - 0.08) / lam**2
    assert lam == pytest.approx(0.71666, abs=1e-5)
    assert rho == pytest.approx(0.92145, abs=1e-5)
    for p in eff.plates:
        assert (p.psi, p.k_sigma) == (1.0, 4.0)
        assert p.lambda_p == pytest.approx(lam, rel=1e-12)
        assert p.rho == pytest.approx(rho, rel=1e-12)
    expected_area = 2790.0 - 4 * (1 - rho) * 168 * 4
    assert expected_area == pytest.approx(2578.9, abs=0.1)
    assert eff.area_eff == pytest.approx(expected_area, rel=1e-12)
    assert eff.e_n_major == pytest.approx(0.0, abs=1e-9)
    assert eff.e_n_minor == pytest.approx(0.0, abs=1e-9)
    n = en.axial_compression_resistance(s, G1, GAMMA)
    assert n.section_class == 4
    assert n.value == pytest.approx(expected_area * 210 / 1.1, rel=1e-12)


def test_shs_180x180x4_1_4462_hand_calculation() -> None:
    # eps = 0.72264; lp = 42 / (27.7 x 0.72264 x 2) = 1.04913; (8.3): rho = (0.772 x 1.04913 -
    # 0.08) / 1.04913^2 = 0.66320, Aeff = 2790 - 4 x 0.33680 x 168 x 4 = 1884.7 mm2. Welded (8.1):
    # rho = (0.655 x 1.04909 - 0.003 x 4) / 1.04909^2 = 0.61345.
    s = hollow("180 x 180 x 4")
    lam = 42 / (27.7 * EPS2 * 2)
    rho_other = (0.772 * lam - 0.08) / lam**2
    rho_welded = (0.655 * lam - 0.012) / lam**2
    assert rho_other == pytest.approx(0.6632, abs=5e-5)
    assert rho_welded == pytest.approx(0.61345, abs=5e-6)
    eff = en.effective_section(s, G2, action="compression")
    assert eff.area_eff == pytest.approx(2790 - 4 * (1 - rho_other) * 168 * 4, rel=1e-12)
    assert eff.area_eff == pytest.approx(1884.7, abs=0.1)
    eff_w = en.effective_section(s, G2, action="compression", welded=True)
    assert eff_w.area_eff == pytest.approx(2790 - 4 * (1 - rho_welded) * 168 * 4, rel=1e-12)
    assert eff_w.plates[0].rho_other_fabrication == pytest.approx(rho_other, rel=1e-12)
    # Major axis bending: the compressed flange is uniform (psi = 1) and loses a_r; the webs are in
    # bending (psi = -1, k = 23.9, lp = 0.34 + ...) and stay effective unless the shifted neutral
    # axis raises their lp (checked within 2 %): I_eff by the parallel axis theorem.
    eff_b = en.effective_section(s, G2, action="bending_major")
    a_r = (1 - rho_other) * 168 * 4
    d = 90 - 2.0  # flange mid-plane from the neutral axis
    delta = a_r * d / (2790 - a_r)
    own = (a_r / 4) * 4**3 / 12  # inertia of the removed strip about its own axis
    i_eff = s.second_moment_major + 2790 * delta**2 - a_r * (d + delta) ** 2 - own
    assert eff_b.w_eff is not None
    assert eff_b.w_eff == pytest.approx(i_eff / (90 + delta), rel=0.02)
    assert eff_b.w_eff < s.w_el_major


def test_rhs_172x92x4_8_1_4462_major_class_1_minor_class_4() -> None:
    # Web c = 172 - 14.4 = 157.6, c/t = 32.83; flange c = 77.6, c/t = 16.17; eps = 0.72264.
    # Major axis: web in bending 72 eps = 52.0 (Class 1), flange 33 eps = 23.85 (Class 1): Class 1.
    # Minor axis: the 172 walls are in uniform compression, 32.83 > 37 eps = 26.74: Class 4; the
    # 92 walls are in bending, 16.17 <= 72 eps. Compression: Class 4 (32.83 > 26.74).
    s = hollow("172.0 x 92.0 x 4.8")
    assert en.classify(s, G2, action="bending_major").section_class == 1
    assert en.classify(s, G2, action="bending_minor").section_class == 4
    assert en.classify(s, G2, action="compression").section_class == 4
    m_major = en.bending_resistance_major(s, G2, GAMMA)
    assert m_major.section_class == 1
    assert m_major.value == pytest.approx(s.w_pl_major * 450 / 1.1, rel=1e-12)
    # Compression: rho of the 172 walls (8.3): lp = 32.833 / (27.7 x 0.72264 x 2) = 0.82012, rho =
    # (0.772 x 0.82012 - 0.08) / 0.82012^2 = 0.82238; the 92 walls: lp = 16.167 / 40.03 = 0.40386 <
    # 0.6487: fully effective. Aeff = A - 2 (1 - 0.82238) x 157.6 x 4.8 = 2114.3 mm2.
    n = en.axial_compression_resistance(s, G2, GAMMA)
    lam = (157.6 / 4.8) / (27.7 * EPS2 * 2)
    rho = (0.772 * lam - 0.08) / lam**2
    assert rho == pytest.approx(0.82238, abs=5e-5)
    eff = en.effective_section(s, G2, action="compression")
    a_eff = 2383.0 - 2 * (1 - rho) * 157.6 * 4.8
    assert a_eff == pytest.approx(2114.3, abs=0.1)
    assert eff.area_eff == pytest.approx(a_eff, rel=1e-12)
    assert n.value == pytest.approx(a_eff * 450 / 1.1, rel=1e-12)
    assert [p.rho for p in eff.plates if p.name.endswith("flange")] == [1.0, 1.0]
    # Minor axis bending, Class 4: only the compressed 172 wall (uniform stress at any neutral
    # axis position) loses width; closed form with the parallel axis theorem.
    em = en.effective_section(s, G2, action="bending_minor")
    a_r = (1 - rho) * 157.6 * 4.8
    d = 46 - 2.4  # wall mid-plane from the neutral axis
    delta = a_r * d / (2383.0 - a_r)
    own = (a_r / 4.8) * 4.8**3 / 12  # inertia of the removed strip about its own axis
    i_eff = s.second_moment_minor + 2383.0 * delta**2 - a_r * (d + delta) ** 2 - own
    assert em.w_eff is not None
    assert em.w_eff == pytest.approx(i_eff / (46 + delta), rel=1e-4)
    assert em.w_eff < s.w_el_minor
    res = en.bending_resistance_minor(s, G2, GAMMA)
    assert res.section_class == 4
    assert res.value == pytest.approx(em.w_eff * 450 / 1.1, rel=1e-12)


def test_hollow_check_class_4_shs_has_no_neutral_axis_shift_moment() -> None:
    s = hollow("180 x 180 x 4")
    chk = en.check(s, G2, GAMMA, n_ed=100e3)
    assert chk.governing_class == 4
    assert chk.delta_m_major == pytest.approx(0.0, abs=1e-6)
    assert chk.delta_m_minor == pytest.approx(0.0, abs=1e-6)
    assert chk.utilisation == pytest.approx(100e3 / (1884.7 * 450 / 1.1), rel=1e-4)
    assert any("Hollow section" in n for n in en.classify(s, G2).notes)


def test_hollow_welded_flag_uses_welded_limits_and_rho() -> None:
    # 1.4462 150 x 150 x 5: c/t = 27 against 37 eps = 26.74 (other) and 35.4 eps = 25.58 (welded):
    # Class 4 in both; the welded rho (8.1) is the lower.
    s = hollow("150 x 150 x 5")
    assert en.classify(s, G2, welded=False).section_class == 4
    assert en.classify(s, G2, welded=True).section_class == 4
    welded = en.effective_section(s, G2, action="compression", welded=True)
    other = en.effective_section(s, G2, action="compression", welded=False)
    assert welded.area_eff < other.area_eff
    assert en.classify(s, G2, welded=True).elements[0].limit_class3 == pytest.approx(
        35.4 * EPS2, rel=1e-12
    )
