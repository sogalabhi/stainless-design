"""Independent hand check of the IS 800:2026 module (docs/comparison/is800-independent-check.md).

Every expected number below was computed by hand from the text of IS 800:2026 and the plain
section dimensions BEFORE the module was read (scratch arithmetic, no repo code). Clause numbers
are given with each value. Readings of the standard that differ from the module are stated where
they matter.

Tolerances. Classification is compared exactly. Resistances use TOL_SAME = 1e-4 (relative; the
hand value is printed to 4 to 6 digits) where formula and inputs are identical, and TOL_READING
= 0.5 % where the module and the hand calculation take a different valid reading of the
standard (only the Class 4 bending modulus). The 0.5 % bound of the brief is therefore never
looser than needed.
"""

import pytest

from stainless_csm.comparison.is800 import (
    E250,
    axial_compression_resistance,
    axial_tension_resistance,
    bending_resistance_major,
    check,
    classify,
)
from stainless_csm.comparison.sections import (
    CatalogueSection,
    load_catalogue,
    load_hollow_catalogue,
)

TOL_SAME = 1e-4
TOL_READING = 0.005


def _rolled(designation: str, mass: float) -> CatalogueSection:
    rows = [
        s
        for s in load_catalogue()
        if s.designation == designation and abs(s.mass_per_m - mass) < 0.05
    ]
    assert len(rows) == 1
    return rows[0]


def _hollow(designation: str) -> CatalogueSection:
    rows = [s for s in load_hollow_catalogue() if s.designation == designation]
    assert len(rows) == 1
    return rows[0]


def _classes(section: CatalogueSection) -> tuple[int, int]:
    """(class in major-axis bending, class in axial compression), Table 2 and 10.8.2."""
    return (
        classify(section, E250, "bending_major").governing_class,
        classify(section, E250, "compression").governing_class,
    )


def _kn(res_value_n: float) -> float:
    return res_value_n / 1e3


def _knm(res_value_nmm: float) -> float:
    return res_value_nmm / 1e6


# Hand values: (section, class bending, class axial, Nt kN, Nc kN, Md kNm, tolerance of Md).
# Gamma_m0 = 1.10 (Table 5 i); fy from Table 1 viii; Table 2 limits; Fig. 2A widths (b = B/2 and
# d = h - 2 tf for I sections, b = B - 2t for hollow sections); Zp from the Fig. 2A rectangles
# for I sections, printed S for hollow sections.
HAND = {
    # a) fy 250 (tf 12.4 < 20). b/tf 5.645 <= 8.7 (Table 2 i); d/tw 36.69: <= 70 in bending,
    # 33 < 36.69 <= 37 in axial compression (Table 2 ii). Ag fy / 1.10 (13.2, 14.3.2).
    # Md = Zp fy / 1.10, Zp = 641.2768 cm3 (15.2.1.2, beta_b = 1).
    "a ISMB 300": (_rolled("ISMB 300", 44.2), 1, 3, 1278.6364, 1278.6364, 145.7447, TOL_SAME),
    # b) fy 240 (tf 20.8 in 20..40), eps 1.0206. d/tw 46.53 > 37 eps = 37.76: slender web in axial
    # compression (Table 2 ii); 46.53 <= 70 eps in bending. Fig. 2C: effective web 37 eps tw =
    # 453.16 mm, Ae = 14358.07 mm2. Zp = 3465.377 cm3.
    "b ISMB 600": (_rolled("ISMB 600", 122.6), 1, 4, 3408.2182, 3132.6692, 756.0823, TOL_SAME),
    # c) fy 250. Flange b/tf 11.79 in (9.7, 13.6]: class 3 (Table 2 i). Web 36.68: axial class 3.
    # Class 3 bending: beta_b Zp = Ze, Md = Ze fy / 1.10 = 836.3e3 x 250 / 1.10 (15.2.1.2).
    "c ISHB 300": (_rolled("ISHB 300", 58.8), 3, 3, 1701.1364, 1701.1364, 190.0682, TOL_SAME),
    # d) b = d = 100 - 8 = 92, 92/4 = 23 <= 27 eps (Table 2 ii row used for the flange too).
    # Md = S fy / 1.10 with printed S = 53.3 cm3; S/Z 1.177 < 1.2 so the cap does not bind.
    "d SHS 100x100x4": (
        _hollow("100.0 x 100.0 x 4.0"),
        1,
        1,
        339.7727,
        339.7727,
        12.1136,
        TOL_SAME,
    ),
    # e1) b/t = 172/4 = 43 > 37 (Table 2 ii): compression flange class 4 in bending (web 43 <= 70
    # is class 1) and all walls class 4 in compression. Fig. 2C: effective width 148 mm per wall,
    # Ae = 2790 - 4 x 24 x 4 = 2406 mm2. Zeff 145.38 cm3 (strip removed from the printed I,
    # centroid shift 3.136 mm), Md = Zeff fy / 1.10 = 33.0406. The module scales the sharp-corner
    # effective modulus by printed Z / idealised Z instead (33.0823, +0.13 %): reading (b).
    "e1 SHS 180x180x4": (_hollow("180 x 180 x 4"), 4, 4, 634.0909, 546.8182, 33.0406, TOL_READING),
    # e2) web 140.8/3 = 46.93 > 37: axial class 4, web 46.93 <= 70 in bending, flange 5.43 class 1.
    # Effective web 111 mm, Ae = 811.6 mm2. Zp = 48.3105 cm3 (1.2 Ze = 51.48 does not bind).
    "e2 ISJB 150": (_rolled("ISJB 150", 7.1), 1, 4, 204.7727, 184.4545, 10.9797, TOL_SAME),
}


@pytest.mark.parametrize("case", list(HAND))
def test_classification_matches_hand(case: str) -> None:
    section, c_bend, c_axial, *_ = HAND[case]
    assert _classes(section) == (c_bend, c_axial)


@pytest.mark.parametrize("case", list(HAND))
def test_tension_resistance_matches_hand(case: str) -> None:
    """13.2: Ag fy / gamma_m0, fy by Table 1 viii (tolerance TOL_SAME)."""
    section, _, _, nt, *_ = HAND[case]
    assert _kn(axial_tension_resistance(section, E250).value) == pytest.approx(nt, rel=TOL_SAME)


@pytest.mark.parametrize("case", list(HAND))
def test_compression_cross_section_matches_hand(case: str) -> None:
    """14.3.2 and 10.8.2 d) with Fig. 2C: Ae fy / gamma_m0 (tolerance TOL_SAME)."""
    section, _, _, _, nc, *_ = HAND[case]
    res = axial_compression_resistance(section, E250)
    assert _kn(res.value) == pytest.approx(nc, rel=TOL_SAME)
    assert res.slender_reduction_used == (HAND[case][2] == 4)


@pytest.mark.parametrize("case", list(HAND))
def test_major_axis_moment_matches_hand(case: str) -> None:
    """15.2.1.2 (class 1 to 3) and 15.2.2 beta_b (class 4), simply supported cap 1.2 Ze."""
    section, _, _, _, _, md, tol = HAND[case]
    res = bending_resistance_major(section, E250)
    assert _knm(res.value) == pytest.approx(md, rel=tol)


def test_plastic_modulus_of_rolled_sections_matches_hand() -> None:
    """Zp = B tf (h - tf) + tw (h - 2 tf)^2 / 4 from the Fig. 2A rectangles (no fillets)."""
    assert _rolled("ISMB 300", 44.2).w_pl_major / 1e3 == pytest.approx(641.2768, rel=TOL_SAME)
    assert _rolled("ISMB 600", 122.6).w_pl_major / 1e3 == pytest.approx(3465.3773, rel=TOL_SAME)
    assert _rolled("ISJB 150", 7.1).w_pl_major / 1e3 == pytest.approx(48.3105, rel=TOL_SAME)


def test_yield_stress_by_thickness_matches_table_1() -> None:
    """Table 1 viii, E250: 250 below 20 mm, 240 for 20 to 40 mm, 230 above 40 mm."""
    assert axial_tension_resistance(_rolled("ISMB 300", 44.2), E250).fy == 250.0
    assert axial_tension_resistance(_rolled("ISMB 600", 122.6), E250).fy == 240.0


def test_combined_hollow_section_class_1() -> None:
    """f1) SHS 100x100x4 at N = 0.5 Nd, Mz = 0.5 Md.

    Hand: aw = (1495 - 2 x 100 x 4) / 1495 = 0.4649 (16.3.1.2 d); Mndz = Md (1 - n) / (1 - 0.5 aw)
    = 7.8910 kNm; alpha = 1.66 / (1 - 1.13 n^2) = 2.3136 (Table 17 iii). The standard's check is
    (Mz / Mndz)^alpha = 0.7676^2.3136 = 0.5422 <= 1.

    The module reports the base ratio Mz / Mndz = 0.7676 for a single-moment case (its docstring:
    pass/fail identical). Different reporting convention, same verdict: reading (b).
    """
    section = _hollow("100.0 x 100.0 x 4.0")
    nd = axial_compression_resistance(section, E250).value
    md = bending_resistance_major(section, E250).value
    res = check(section, E250, n_ed=0.5 * nd, m_ed_major=0.5 * md)
    assert res.section_class == 1
    assert "16.3.1.2 d" in res.governing_clause and "Table 17 iii" in res.governing_clause
    assert res.utilisation == pytest.approx(0.7675585, rel=TOL_SAME)  # base ratio
    assert res.utilisation**2.3135889 == pytest.approx(0.5422446, rel=TOL_SAME)  # standard form
    assert res.passed


def test_combined_semi_compact_i_section() -> None:
    """f2) ISHB 300 (class 3) at 50 % / 50 %: 16.3.1.3, N/Nd + Mz/Mdz = 0.5 + 0.5 = 1.000."""
    section = _rolled("ISHB 300", 58.8)
    nd = axial_compression_resistance(section, E250).value
    md = bending_resistance_major(section, E250).value
    res = check(section, E250, n_ed=0.5 * nd, m_ed_major=0.5 * md)
    assert res.section_class == 3
    assert res.governing_clause == "16.3.1.3"
    assert res.utilisation == pytest.approx(1.0, rel=TOL_SAME)


def test_combined_plastic_i_section_falls_to_semi_compact() -> None:
    """f3) ISMB 300 at N = 0.5 Nd, Mz = 0.5 Md (class 1 bending moment, Md = 145.7447 kNm).

    Hand: n = 0.5 exceeds aw = 0.383, so the whole web is compressed and Table 2 ii gives the
    class 2 limit 182 / (6.53 r1 - 1) = 32.91 for r1 = 1, below d/tw = 36.69 (Fig. 2A reading):
    the web is class 3 and 16.3.1.3 applies with Mdz = Ze fy / 1.10 = 130.3636 kNm:
    0.5 + 72.8724 / 130.3636 = 1.0590 (> 1, fails). The module reaches the same value by taking the
    worst of the compression and bending classes, a conservative shortcut that coincides here.
    """
    section = _rolled("ISMB 300", 44.2)
    nd = axial_compression_resistance(section, E250).value
    md = bending_resistance_major(section, E250).value
    res = check(section, E250, n_ed=0.5 * nd, m_ed_major=0.5 * md)
    assert res.section_class == 3
    assert res.utilisation == pytest.approx(1.0589930, rel=TOL_SAME)
    assert not res.passed
