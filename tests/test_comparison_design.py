"""Sizing engine of the comparison study (cross-section level).

Hand calculations are in the comments. IS 800:2026: E250, fy = 250 N/mm2 below 20 mm, gamma_m0 =
1.10, N_d = A fy / gamma_m0, M_d = min(Zp, 1.2 Ze) fy / gamma_m0 (Class 1, 2). EN 1993-1-4:2025
normal method: fy = 210 (1.4301) or 450 (1.4462) N/mm2, gamma_M0 = 1.10, N_Rd = A fy / gamma_M0.
"""

import math

import pytest

from stainless_csm.comparison import design as d
from stainless_csm.comparison import en_normal, is800
from stainless_csm.comparison.sections import load_catalogue, load_hollow_catalogue
from stainless_csm.core.errors import InvalidSectionError

MILD = d.mild_steel()
S1 = d.stainless("1.4301")
S4 = d.stainless("1.4462")
CATALOGUE = {s.designation: s for s in load_catalogue()}


def test_requirement_loads() -> None:
    a = d.Requirement("A", 500)
    assert a.n_ed == 500e3 and a.m_ed == 0.0
    b = d.Requirement("B", 100)
    assert b.n_ed == 0.0 and b.m_ed == 100e6  # 100 kN m = 1e8 N mm
    c = d.Requirement("C", 200)
    assert c.n_ed == 200e3 and c.is_tension
    dd = d.Requirement("D", 500)
    assert dd.n_ed == 500e3
    assert dd.m_ed == pytest.approx(0.1 * 1000 * 500e3)  # 0.1 m x 500 kN = 50 kN m = 5e7 N mm
    with pytest.raises(ValueError):
        d.Requirement("E", 1)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        d.Requirement("A", 0)


def test_materials() -> None:
    assert MILD.fy_at(10) == 250 and MILD.fy_at(30) == 240 and MILD.fy_at(45) == 230
    assert S1.fy_nominal == 210 and S4.fy_nominal == 450
    assert S1.gamma_m0 == 1.10 and S4.family == "duplex"
    assert [m.key for m in d.study_materials()] == ["E250", "1.4301", "1.4404", "1.4162", "1.4462"]


def test_plate_box_properties() -> None:
    # D = 240, B = 120, t = 6:
    # A = 2 * 6 * (240 + 120 - 12) = 4176 mm2
    # I_major = (120 * 240^3 - 108 * 228^3) / 12 = 22 960 800 ... computed below from the formula
    s = d.make_plate_box(240, 120, 6)
    assert s.area_mm2 == 4176
    i_major = (120 * 240**3 - 108 * 228**3) / 12
    assert s.second_moment_major == pytest.approx(i_major)
    assert s.w_el_major == pytest.approx(i_major / 120)
    # W_pl = B t (D - t) + t (D - 2t)^2 / 2 = 120*6*234 + 6*228^2/2 = 168 480 + 155 952
    assert s.w_pl_major == pytest.approx(324_432)
    assert s.surface_area_per_m == pytest.approx(0.72)  # 2 (240 + 120) = 720 mm
    assert s.shape == "RHS" and s.outer_corner_radius == 0.0 and s.is_hollow
    assert d.make_plate_box(100, 100, 5).shape == "SHS"
    assert s.mass_per_m == pytest.approx(4176 * 7.85e-3)  # 32.78 kg/m
    with pytest.raises(InvalidSectionError):
        d.make_plate_box(100, 100, 50)


def test_evaluate_plate_box_mild_hand() -> None:
    # 100 x 75 x 7, E250, N_Ed = 500 kN. A = 2*7*(175 - 14) = 2254 mm2.
    # b/t = 61/7 = 8.7 and d/t = 86/7 = 12.3, both below 33 eps (eps = 1): Class 1.
    # N_d = 2254 * 250 / 1.1 = 512 273 N; utilisation = 500 000 / 512 273 = 0.9760.
    r = d.evaluate(d.make_plate_box(100, 75, 7), MILD, d.Requirement("A", 500))
    assert r.section_class == 1
    assert r.n_rd == pytest.approx(2254 * 250 / 1.1)
    assert r.utilisation == pytest.approx(500e3 / (2254 * 250 / 1.1))
    assert r.passes and r.m_rd is None
    assert r.fy == 250 and r.welded is None and r.origin == "plate box"
    assert r.trace and r.governing_clause


def test_evaluate_plate_box_stainless_hand() -> None:
    # 120 x 60 x 8, 1.4301 (fy 210), N_Ed = 500 kN. A = 2*8*(180 - 16) = 2624 mm2.
    # eps = sqrt(235/210) = 1.0579; web c/t = (120 - 24)/8 = 12 < 33 eps: Class 1.
    # N_Rd = 2624 * 210 / 1.1 = 500 945 N; utilisation = 0.99812.
    r = d.evaluate(d.make_plate_box(120, 60, 8), S1, d.Requirement("A", 500))
    assert r.section_class == 1
    assert r.n_rd == pytest.approx(2624 * 210 / 1.1)
    assert r.utilisation == pytest.approx(500e3 / (2624 * 210 / 1.1))
    assert r.welded is True
    assert any("welded" in n for n in r.notes)
    assert r.mass_per_m == pytest.approx(2624 * 7.85e-3 * 7900 / 7850)
    assert any("density" in n for n in r.notes)


def test_evaluate_catalogue_not_welded_and_tension() -> None:
    r = d.evaluate(CATALOGUE["ISMB 250"], S1, d.Requirement("B", 50))
    assert r.welded is False
    assert any("other sections" in n for n in r.notes)
    t = d.evaluate(CATALOGUE["ISMB 250"], MILD, d.Requirement("C", 200))
    # T_d = A fy / 1.1 with the printed area; class not relevant
    assert t.n_rd == pytest.approx(CATALOGUE["ISMB 250"].area_mm2 * 250 / 1.1)
    assert t.section_class is None
    assert t.utilisation == pytest.approx(200e3 / t.n_rd)  # type: ignore[operator]
    te = d.evaluate(CATALOGUE["ISMB 250"], S4, d.Requirement("C", 200))
    assert te.n_rd == pytest.approx(CATALOGUE["ISMB 250"].area_mm2 * 450 / 1.1)


def test_catalogue_mild_bending_100() -> None:
    # ISMB 250 (h 250, b 125, tf 12.5, tw 6.9): idealised Zp = b tf (h - tf) + tw (h - 2 tf)^2 / 4
    #   = 125*12.5*237.5 + 6.9*225^2/4 = 371 094 + 87 327 = 458 421 mm3, below 1.2 Ze (Ze 410.5e3).
    # M_d = 458 421 * 250 / 1.1 = 104.19 kN m; utilisation 100 / 104.19 = 0.960.
    req = d.Requirement("B", 100)
    res = d.lightest_catalogue(MILD, req)
    assert res.best is not None and res.best.designation == "ISMB 250"
    s = CATALOGUE["ISMB 250"]
    zp = s.b * s.tf * (s.h - s.tf) + s.tw * (s.h - 2 * s.tf) ** 2 / 4  # type: ignore[operator]
    assert res.best.m_rd == pytest.approx(zp * 250 / 1.1, rel=1e-9)
    assert res.best.utilisation == pytest.approx(0.960, abs=1e-3)
    # every lighter candidate fails, the list is sorted by mass and carries utilisations
    masses = [c.mass_per_m for c in res.candidates]
    assert masses == sorted(masses)
    lighter = [c for c in res.candidates if c.mass_per_m < res.best.mass_per_m - 1e-9]
    assert lighter and all(not c.passes for c in lighter)
    assert len(res.candidates) > 100 and res.skipped == ()


def test_catalogue_mild_compression_500_is_lightest_by_area() -> None:
    # N_Ed = 500 kN needs A >= 500 000 * 1.1 / 250 = 2200 mm2 (Class 1 to 3, t < 20 mm).
    # The answer is the lightest catalogue row with a printed area of at least 2200 mm2 whose
    # plates are not slender (every row of I and hollow has b/t, d/t well below 37).
    req = d.Requirement("A", 500)
    res = d.lightest_catalogue(MILD, req)
    rows = [*load_catalogue(("I",)), *load_hollow_catalogue()]
    expected = min((s for s in rows if s.area_mm2 >= 2200), key=lambda s: (s.mass_per_m, s.h))
    assert res.best is not None
    assert res.best.designation == expected.designation
    assert res.best.n_rd == pytest.approx(expected.area_mm2 * 250 / 1.1)
    assert res.best.utilisation == pytest.approx(500e3 / (expected.area_mm2 * 250 / 1.1))
    assert res.best.utilisation <= 1.0


def test_plate_box_mild_compression_500_is_minimum_area() -> None:
    # Smallest area >= 2200 mm2 on the grid with flat widths positive (D - 3t, B - 3t > 0) and
    # non-slender walls ((D - 2t)/t and (B - 2t)/t <= 37, eps = 1). 250 x 125 x 3 (A = 2214) is
    # Class 4 (119/3 = 39.7) and fails, so the winner is 100 x 75 x 7 (A = 2254).
    best_area = min(
        2 * t * (dd + dd * r - 2 * t)
        for dd in d.PLATE_BOX_DEPTHS
        for r in d.PLATE_BOX_RATIOS
        for t in d.PLATE_BOX_THICKNESSES
        if dd - 3 * t > 0 and dd * r - 3 * t > 0
        if (dd - 2 * t) / t <= 37 and (dd * r - 2 * t) / t <= 37
        if 2 * t * (dd + dd * r - 2 * t) >= 2200
    )
    assert best_area == 2254
    res = d.lightest_plate_box(MILD, d.Requirement("A", 500))
    assert res.best is not None and res.best.designation == "PB 100x75x7"
    assert res.best.passes and res.best.utilisation == pytest.approx(500e3 / (2254 * 250 / 1.1))


def test_plate_box_duplex_hand() -> None:
    # 1.4462 (fy 450): A >= 500 000 * 1.1 / 450 = 1222 mm2; 110 x 55 x 4 has A = 2*4*(165 - 8) =
    # 1256 mm2, N_Rd = 1256 * 450 / 1.1 = 513 818 N, utilisation 0.973. Web c/t = 98/4 = 24.5
    # against 33 eps = 23.85 and 35 eps = 25.29 (eps = 0.7226): Class 2.
    res = d.lightest_plate_box(S4, d.Requirement("A", 500))
    assert res.best is not None and res.best.designation == "PB 110x55x4"
    assert res.best.section_class == 2
    assert res.best.n_rd == pytest.approx(1256 * 450 / 1.1)
    assert res.best.utilisation == pytest.approx(0.9731, abs=1e-4)


@pytest.mark.parametrize("material", [MILD, S1, S4])
@pytest.mark.parametrize("case", ["A", "B", "C", "D"])
def test_higher_load_is_not_lighter(material: d.Material, case: str) -> None:
    levels = d.LEVELS_KNM if case == "B" else d.LEVELS_KN
    cat = [d.lightest_catalogue(material, d.Requirement(case, lv)) for lv in levels]  # type: ignore[arg-type]
    box = [d.lightest_plate_box(material, d.Requirement(case, lv)) for lv in levels]  # type: ignore[arg-type]
    for series in (cat, box):
        assert all(s.best is not None for s in series)
        masses = [s.best.mass_per_m for s in series if s.best is not None]
        assert masses == sorted(masses)
        assert masses[0] < masses[-1]


def test_duplex_lighter_than_1_4301_plate_box_compression() -> None:
    for lv in d.LEVELS_KN:
        req = d.Requirement("A", lv)
        duplex = d.lightest_plate_box(S4, req).best
        austenitic = d.lightest_plate_box(S1, req).best
        assert duplex is not None and austenitic is not None
        assert duplex.mass_per_m < austenitic.mass_per_m
        assert duplex.mass_per_m < d.lightest_plate_box(MILD, req).best.mass_per_m  # type: ignore[union-attr]


def test_no_passing_section_returns_attempt() -> None:
    res = d.lightest_plate_box(MILD, d.Requirement("A", 2000), depths=(100.0,), ratios=(1.0,))
    assert res.best is None and res.best_attempt is not None
    assert res.best_attempt.utilisation > 1.0
    cat = d.lightest_catalogue(S1, d.Requirement("B", 300), shapes=("SHS",))
    assert cat.best is None and cat.best_attempt is not None and cat.best_attempt.utilisation > 1.0


def test_skipped_sections_reported_plate_box() -> None:
    # 600 x 600 x 3: wall d/t = 594/3 = 198 > 67 eps, shear buckling (15.4.2) not implemented.
    res = d.lightest_plate_box(
        MILD, d.Requirement("B", 100), depths=(600.0,), ratios=(1.0,), thicknesses=(3.0,)
    )
    assert res.best is None and res.candidates == ()
    assert len(res.skipped) == 1 and "shear buckling" in res.skipped[0].reason
    assert res.skipped[0].designation == "PB 600x600x3"


def test_skipped_sections_reported_catalogue(monkeypatch: pytest.MonkeyPatch) -> None:
    real = d.evaluate

    def fake(section, material, requirement, *, welded=None):  # type: ignore[no-untyped-def]
        if section.designation == "ISMB 250":
            raise NotImplementedError("test refusal")
        return real(section, material, requirement, welded=welded)

    monkeypatch.setattr(d, "evaluate", fake)
    res = d.lightest_catalogue(MILD, d.Requirement("B", 100), shapes=("I",))
    assert [s.designation for s in res.skipped] == ["ISMB 250"]
    assert "test refusal" in res.skipped[0].reason
    assert res.best is not None and res.best.designation != "ISMB 250"
    assert all(c.designation != "ISMB 250" for c in res.candidates)


@pytest.mark.parametrize("material", [MILD, S1])
def test_envelope_endpoints_and_interior(material: d.Material) -> None:
    s = d.make_plate_box(240, 240, 6)  # Class 1 or 2 in compression and bending for both
    env = d.capacity_envelope(s, material, 11)
    assert len(env) == 11
    if material.is800_grade is not None:
        n_rd = is800.axial_compression_resistance(s, material.is800_grade).value
        m_rd = is800.bending_resistance_major(s, material.is800_grade).value
    else:
        assert material.grade is not None
        n_rd = en_normal.axial_compression_resistance(s, material.grade, 1.1, welded=True).value
        m_rd = en_normal.bending_resistance_major(s, material.grade, 1.1, welded=True).value
    assert env[0] == (n_rd, 0.0)
    assert env[-1] == (0.0, m_rd)
    # hand: A = 2*6*(480 - 12) = 5616 mm2; N_Rd = 5616 * fy / 1.1
    assert n_rd == pytest.approx(5616 * material.fy_nominal / 1.1) or material.family == "mild"
    for n, m in env[1:-1]:
        if material.is800_grade is not None:
            u = is800.check(s, material.is800_grade, n_ed=n, m_ed_major=m).utilisation
        else:
            assert material.grade is not None
            u = en_normal.check(
                s, material.grade, 1.1, n_ed=n, m_ed_major=m, welded=True
            ).utilisation
            # EN 1993-1-1:2022, 8.2.9 (changed from the earlier linear sum): M_N,Rd of Formula
            # (8.51) lies above the linear line, so the boundary is on or outside n + m = 1.
            assert n / n_rd + m / m_rd >= 1.0 - 1e-6
        assert u == pytest.approx(1.0, abs=1e-6)
    ns = [n for n, _ in env]
    assert ns == sorted(ns, reverse=True)


def test_element_classes() -> None:
    # ISMB 250 compression, E250 (eps = 1): flange outstand b/tf = 62.5 / 12.5 = 5.0 (Class 1,
    # limit 8.7); web d/tw = (250 - 25) / 6.9 = 32.6 against 27 / 33 / 37: Class 2.
    els = d.element_classes(CATALOGUE["ISMB 250"], MILD)
    by = {e.name: e for e in els}
    assert by["flange outstand"].ratio == pytest.approx(5.0)
    assert by["flange outstand"].element_class == 1
    assert by["flange outstand"].limit_class1 == pytest.approx(8.7)
    assert by["web"].ratio == pytest.approx(225 / 6.9)
    assert by["web"].element_class == 2 and by["web"].limit_class3 == pytest.approx(37.0)
    assert by["web"].c == pytest.approx(225.0) and by["web"].t == pytest.approx(6.9)
    st = d.element_classes(CATALOGUE["ISMB 250"], S1)
    assert {e.name for e in st} == {"flange outstand", "web"}
    assert all(e.table.startswith("Table 7") for e in st)
    hollow = d.element_classes(d.make_plate_box(240, 120, 6), S4)
    assert {e.name for e in hollow} == {"web", "flange"}
    web = next(e for e in hollow if e.name == "web")
    assert web.c == pytest.approx(240 - 18)  # c = h - 3t (en_normal, 8.2.2(5))


def test_combined_case_d_hand() -> None:
    # 120 x 120 x 6 box, E250, case D 200 kN: M = 0.1 m * 200 kN = 20 kN m.
    # A = 2*6*(240 - 12) = 2736; Nd = 2736*250/1.1 = 621.8 kN, n = 0.3216.
    s = d.make_plate_box(120, 120, 6)
    r = d.evaluate(s, MILD, d.Requirement("D", 200))
    assert r.n_rd == pytest.approx(2736 * 250 / 1.1)
    assert r.m_rd is not None
    n = 200e3 / r.n_rd
    assert n == pytest.approx(0.3216, abs=1e-4)
    assert r.utilisation > 0 and math.isfinite(r.utilisation)
    assert r.passes == (r.utilisation <= 1.0)
    rs = d.evaluate(s, S1, d.Requirement("D", 200))
    # stainless 1.4301 (fy = 210), EN 1993-1-1:2022, 8.2.9.1(6): A = 2736, N_pl,Rd = 2736 x 210 /
    # 1.1 = 522 327 N, n = 200e3 / 522 327 = 0.38289; W_pl = 120 x 6 x 114 + 6 x 108^2 / 2 =
    # 117 072, M_pl,Rd = 22 350 109 N mm; a_w = (2736 - 2 x 120 x 6) / 2736 = 0.47368 (< 0,5);
    # M_N,y,Rd = M_pl (1 - 0.38289) / (1 - 0.5 x 0.47368) = 0.80862 M_pl = 18 073 000 N mm;
    # utilisation 20e6 / 18.073e6 = 1.1066 (the linear sum used before gave 1.28).
    assert rs.m_rd is not None and rs.n_rd is not None
    assert rs.n_rd == pytest.approx(522_327.3, rel=1e-6)
    assert rs.m_rd == pytest.approx(22_350_109, rel=1e-6)
    assert rs.utilisation == pytest.approx(1.1066, abs=1e-3)
    assert rs.utilisation < 200e3 / rs.n_rd + 20e6 / rs.m_rd  # below the old linear sum
