"""Mild steel to IS 800:2026, cross-section level (comparison study).

Hand calculations use IS 800:2026 Table 1 viii (E250 fy 250 / 240 / 230 MPa), Table 2
(limits in units of epsilon = sqrt(250/fy)), Table 5 (gamma_m0 = 1.10) and the clauses named in
each test. Plate widths as in the module docstring: I outstand b = B/2, web d = h - 2 tf.
"""

import dataclasses
import math

import pytest

from stainless_csm.comparison.is800 import (
    E250,
    SCOPE_LABEL,
    Is800Grade,
    axial_compression_resistance,
    axial_tension_resistance,
    bending_resistance_major,
    bending_resistance_minor,
    check,
    classify,
    shear_resistance,
)
from stainless_csm.comparison.sections import CatalogueSection, load_catalogue

G = 1.10  # Table 5 i


def _get(designation: str, thickness: float | None = None) -> CatalogueSection:
    rows = [
        s
        for s in load_catalogue()
        if s.designation == designation and (thickness is None or (s.t or s.tf) == thickness)
    ]
    assert len(rows) == 1, designation
    return rows[0]


def test_grade_fy_bands_and_epsilon() -> None:
    # Table 1 viii: E250 is 250 below 20 mm, 240 for 20 to 40 mm (both ends in), 230 above 40 mm.
    assert E250.fy_at(19.99) == 250
    assert E250.fy_at(20.0) == 240
    assert E250.fy_at(40.0) == 240
    assert E250.fy_at(40.01) == 230
    assert E250.fu == 410
    assert E250.e_modulus == 2.0e5  # 9.2.4.1 b)
    with pytest.raises(ValueError):
        E250.fy_at(0.0)
    # Table 2 note 2: epsilon = sqrt(250/fy), by the thickness band of the section.
    for designation, thickness, fy in (
        ("ISMB 300", 12.4, 250.0),  # largest plate 12.4 mm
        ("ISMB 600", 20.8, 240.0),  # tf = 20.8 mm falls in the 20 to 40 mm band
    ):
        c = classify(_get(designation, thickness), E250, "bending_major")
        assert c.fy == fy
        assert c.epsilon == pytest.approx(math.sqrt(250.0 / fy))


def test_grade_is_extensible() -> None:
    # A frozen dataclass, so other grades can be added from Table 1 viii without code changes.
    assert dataclasses.is_dataclass(Is800Grade)
    with pytest.raises(dataclasses.FrozenInstanceError):
        E250.fu = 1.0  # type: ignore[misc]


def test_classification_ismb_300() -> None:
    # ISMB 300: B 140, h 300, tf 12.4, tw 7.5. fy = 250 (t < 20), eps = 1.
    # Flange: b/tf = (140/2)/12.4 = 5.645 <= 8.7 (Table 2 i) -> Class 1.
    # Web: d = 300 - 2 (12.4) = 275.2, d/tw = 36.69.
    #   bending (Table 2 ii, neutral axis mid-depth): <= 70 -> Class 1.
    #   axial compression (Table 2 ii): 33 < 36.69 <= 37 -> Class 3.
    s = _get("ISMB 300")
    bend = classify(s, E250, "bending_major")
    assert [e.element_class for e in bend.elements] == [1, 1]
    assert bend.elements[0].ratio == pytest.approx(70 / 12.4)
    assert bend.elements[1].ratio == pytest.approx(275.2 / 7.5)
    assert bend.governing_class == 1
    comp = classify(s, E250, "compression")
    assert [e.element_class for e in comp.elements] == [1, 3]
    assert comp.governing_class == 3
    assert comp.governing_element == "web"
    assert comp.elements[1].limit_semi_compact == pytest.approx(37.0)
    assert comp.scope == SCOPE_LABEL
    assert any(row[0] == "epsilon" and row[4] == "Table 2 note 2" for row in comp.trace)


def test_classification_ismb_600() -> None:
    # ISMB 600: B 210, h 600, tf 20.8, tw 12. fy = 240 (tf in 20 to 40 band), eps = 1.0206.
    # Flange: b/tf = 105/20.8 = 5.05 <= 8.7 eps -> Class 1.
    # Web: d = 600 - 41.6 = 558.4, d/tw = 46.53.
    #   bending: <= 70 eps = 71.4 -> Class 1; compression: > 37 eps = 37.76 -> Class 4.
    s = _get("ISMB 600")
    assert classify(s, E250, "bending_major").governing_class == 1
    comp = classify(s, E250, "compression")
    assert comp.governing_class == 4
    assert comp.elements[1].ratio == pytest.approx(558.4 / 12.0)
    assert comp.elements[1].limit_semi_compact == pytest.approx(37.0 * math.sqrt(250 / 240))


def test_classification_isa_100x100x10() -> None:
    # ISA 100x100x10: fy 250, eps = 1. b/t = d/t = 100/10 = 10 (both legs full, Fig. 2A).
    # Bending (Table 2 iii): 9.7 < 10 <= 14.5 -> Class 3.
    # Compression (Table 2 iv): 10 <= 14.5 and (b+d)/t = 20 <= 22.3 -> Class 3 (no Class 1, 2).
    s = _get("ISA 100100", 10.0)
    assert classify(s, E250, "bending_major").governing_class == 3
    comp = classify(s, E250, "compression")
    assert comp.governing_class == 3
    assert comp.elements[2].ratio == pytest.approx(20.0)
    assert comp.elements[0].limit_plastic is None


def test_tension_resistance_hand_numbers() -> None:
    # 13.2: T_dg = A fy / gamma_m0.  ISMB 300: 5626 x 250 / 1.1 = 1 278 636.4 N.
    r = axial_tension_resistance(_get("ISMB 300"), E250)
    assert r.value == pytest.approx(5626 * 250 / G)
    assert r.clause == "13.2" and r.unit == "N" and r.scope == SCOPE_LABEL
    # ISA 100x100x10: 1903 x 250 / 1.1 = 432 500 N.
    assert axial_tension_resistance(_get("ISA 100100", 10.0), E250).value == pytest.approx(432500)


def test_compression_resistance_hand_numbers() -> None:
    # 14.3.2: Class 1 to 3 -> A_e = A. ISMB 300 (Class 3): 5626 x 250 / 1.1 = 1 278 636.4 N.
    r = axial_compression_resistance(_get("ISMB 300"), E250)
    assert not r.slender_reduction_used and r.section_class == 3
    assert r.value == pytest.approx(5626 * 250 / G)
    # ISMB 600 (Class 4 web, fy 240, eps 1.02062):
    #   d_eff = 37 eps tw = 37 x 1.02062 x 12 = 453.15; d - d_eff = 105.25;
    #   deduction = 105.25 x 12 = 1263.0 mm2; A_e = 15621 - 1263.0 = 14358.0;
    #   N = 14358.0 x 240 / 1.1 = 3 132 669 N.
    eps = math.sqrt(250 / 240)
    ded = (558.4 - 37 * eps * 12) * 12
    r = axial_compression_resistance(_get("ISMB 600"), E250)
    assert r.slender_reduction_used and r.section_class == 4
    assert ded == pytest.approx(1263.0, abs=0.5)
    assert r.value == pytest.approx((15621 - ded) * 240 / G)
    assert r.value == pytest.approx(3_132_669, rel=1e-5)
    # Equal angle Class 4 (ISA 100x100x6): (b+d)/t = 33.3 > 22.3, effective leg = 11.15 t = 66.9.
    #   deduction = (100 - 66.9) 6 + (94 - 66.9) 6 = 361.2; A_e = 1167 - 361.2 = 805.8;
    #   N = 805.8 x 250 / 1.1 = 183 136 N.
    r = axial_compression_resistance(_get("ISA 100100", 6.0), E250)
    assert r.slender_reduction_used
    assert r.value == pytest.approx(805.8 * 250 / G, rel=1e-6)


def test_bending_resistance_hand_numbers() -> None:
    # 15.2.1.2: Md = beta_b Zp fy / gamma_m0, limited to 1.2 Ze fy / gamma_m0 (simply supported).
    # ISMB 300 major (Class 1): Zp = 641 276.8 (idealised), 1.2 Ze = 688 320 -> Zp governs.
    #   Md = 641 276.8 x 250 / 1.1 = 145 744 727 N mm.
    s = _get("ISMB 300")
    r = bending_resistance_major(s, E250)
    assert r.value == pytest.approx(s.w_pl_major * 250 / G)
    assert r.value == pytest.approx(145_744_727, rel=1e-6)
    assert r.clause == "15.2.1.2" and r.unit == "N mm" and not r.slender_reduction_used
    # Minor axis: Zp = 125 390 > 1.2 Ze = 77 760 -> Md = 77 760 x 250 / 1.1 = 17 672 727.
    r = bending_resistance_minor(s, E250)
    assert r.value == pytest.approx(1.2 * 64800 * 250 / G)
    # Other beams: limit 1.5 Ze = 97 200 < Zp -> Md = 97 200 x 250 / 1.1.
    r = bending_resistance_minor(s, E250, "other")
    assert r.value == pytest.approx(1.5 * 64800 * 250 / G)
    # Class 3 angle: beta_b = Ze/Zp, Md = Ze fy / gamma_m0 = 24 700 x 250 / 1.1 = 5 613 636 N mm.
    r = bending_resistance_major(_get("ISA 100100", 10.0), E250)
    assert r.section_class == 3
    assert r.value == pytest.approx(24700 * 250 / G)
    # ISMB 600 (fy 240): Zp = 3 465 377 < 1.2 Ze = 3 672 480 -> Md = 3 465 377 x 240 / 1.1.
    r = bending_resistance_major(_get("ISMB 600"), E250)
    assert r.value == pytest.approx(_get("ISMB 600").w_pl_major * 240 / G)


def _thin_flange_ismb_300() -> CatalogueSection:
    # Synthetic: ISMB 300 with tf = 4 mm. b/tf = 70/4 = 17.5 > 13.6 -> Class 4 flange.
    # Outstand (140 - 7.5)/2 = 66.25; effective 13.6 x 4 = 54.4; web d = 292, d/tw = 38.9 > 37.
    return dataclasses.replace(_get("ISMB 300"), tf=4.0)


def test_slender_section_reduction() -> None:
    s = _thin_flange_ismb_300()
    assert classify(s, E250, "bending_major").governing_class == 4
    # Compression: deduct 4 flange outstands and the web (fy 250, eps 1):
    #   4 (66.25 - 54.4) 4 = 189.6; web (292 - 37 x 7.5 = 277.5) x 7.5 = 108.75;
    #   A_e = 5626 - 189.6 - 108.75 = 5327.65 mm2; N = 5327.65 x 250 / 1.1 = 1 210 830 N.
    r = axial_compression_resistance(s, E250)
    assert r.slender_reduction_used and r.section_class == 4
    assert r.value == pytest.approx(5327.65 * 250 / G, rel=1e-9)
    # Bending: Class 4 uses Z_eff < Z_e (15.2.2), so Md < Ze fy / gamma_m0, and flagged.
    for fn, ze in (
        (bending_resistance_major, s.w_el_major),
        (bending_resistance_minor, s.w_el_minor),
    ):
        m = fn(s, E250)
        assert m.slender_reduction_used and m.section_class == 4
        assert 0.5 * ze * 250 / G < m.value < ze * 250 / G


def test_thinner_flange_never_improves_class_or_resistance() -> None:
    base = _get("ISMB 300")
    classes = []
    md = []
    for tf in (12.4, 8.0, 5.0, 4.0, 3.0):
        s = dataclasses.replace(base, tf=tf)
        classes.append(classify(s, E250, "bending_major").governing_class)
        md.append(bending_resistance_major(s, E250).value)
    assert classes == sorted(classes)
    # Zeff / Ze falls as the flange gets thinner (modulus scaling is by ratio only).
    ratios = [m / (base.w_el_major * 250 / G) for m in md[2:]]
    assert ratios == sorted(ratios, reverse=True)


def test_resistances_increase_along_the_ismb_series() -> None:
    rows = sorted((s for s in load_catalogue(("I",)) if s.series == "ISMB"), key=lambda s: s.h or 0)
    if not rows:  # series label not set: fall back to the designation
        rows = sorted(
            (s for s in load_catalogue(("I",)) if s.designation.startswith("ISMB ")),
            key=lambda s: s.h or 0,
        )
    assert len(rows) > 5
    tension = [axial_tension_resistance(s, E250).value for s in rows]
    bending = [bending_resistance_major(s, E250).value for s in rows]
    assert tension == sorted(tension)
    assert bending == sorted(bending)


def test_shear_resistance_hand_numbers() -> None:
    # 15.4.1, 15.4.1.1 a): V_d = h tw fy / (sqrt(3) gamma_m0). ISMB 300: 300 x 7.5 = 2250 mm2;
    # 2250 x 250 / (1.7320508 x 1.1) = 295 237 N.
    r = shear_resistance(_get("ISMB 300"), E250)
    assert r.value == pytest.approx(2250 * 250 / (math.sqrt(3) * 1.1))
    assert r.value == pytest.approx(295_237, rel=1e-4)
    with pytest.raises(ValueError):
        shear_resistance(_get("ISA 100100", 10.0), E250)


def test_check_pure_cases() -> None:
    s = _get("ISMB 300")
    nc = axial_compression_resistance(s, E250).value
    c = check(s, E250, n_ed=0.4 * nc)
    assert c.case == "pure compression" and c.utilisation == pytest.approx(0.4) and c.passed
    assert c.scope == SCOPE_LABEL
    t = axial_tension_resistance(s, E250).value
    c = check(s, E250, t_ed=1.2 * t)
    assert c.case == "pure tension" and c.utilisation == pytest.approx(1.2) and not c.passed
    md = bending_resistance_major(s, E250).value
    c = check(s, E250, m_ed_major=0.5 * md)
    assert c.case == "pure bending major" and c.utilisation == pytest.approx(0.5)
    assert c.section_class == 1 and c.governing_clause.startswith("16.3.1.1")


def test_check_combined_class_1_i_section() -> None:
    # Tension 0.3 Td with major bending 0.5 Md on ISMB 300 (Class 1, rolled I, 16.3.1.2 c):
    #   n = 0.3; M_ndz = min(Mdz, 1.11 Mdz (1 - 0.3)) = 0.777 Mdz; U = 0.5 / 0.777 = 0.6435.
    s = _get("ISMB 300")
    td = axial_tension_resistance(s, E250).value
    md = bending_resistance_major(s, E250).value
    c = check(s, E250, t_ed=0.3 * td, m_ed_major=0.5 * md)
    assert c.case == "combined T + M"
    assert c.utilisation == pytest.approx(0.5 / (1.11 * 0.7))
    assert c.passed
    assert "Table 17" in c.governing_clause
    # Same moment with 0.5 Td: M_ndz = 0.555 Mdz, U = 0.5 / 0.555 = 0.901; 0.6 Md fails: 1.08.
    c = check(s, E250, t_ed=0.5 * td, m_ed_major=0.6 * md)
    assert c.utilisation == pytest.approx(0.6 / (1.11 * 0.5))
    assert not c.passed


def test_check_combined_class_3_is_linear() -> None:
    # ISMB 300 in compression is Class 3 (web), so N + M uses 16.3.1.3 with Md = Ze fy/gamma_m0:
    #   Mdz = 573 600 x 250 / 1.1 = 130 363 636 N mm; N = 0.2 Nd, M = 0.5 Mdz -> U = 0.7.
    s = _get("ISMB 300")
    nd = axial_compression_resistance(s, E250).value
    mdz = 573_600 * 250 / G
    c = check(s, E250, n_ed=0.2 * nd, m_ed_major=0.5 * mdz)
    assert c.section_class == 3
    assert c.governing_clause == "16.3.1.3"
    assert c.utilisation == pytest.approx(0.7)
    # Angle (Class 3) with both axes: linear.
    a = _get("ISA 100100", 10.0)
    nda = axial_compression_resistance(a, E250).value
    mda = bending_resistance_major(a, E250).value
    c = check(a, E250, n_ed=0.3 * nda, m_ed_major=0.2 * mda, m_ed_minor=0.1 * mda)
    assert c.utilisation == pytest.approx(0.6)


def test_check_utilisation_is_monotonic_in_load() -> None:
    s = _get("ISMB 300")
    md = bending_resistance_major(s, E250).value
    td = axial_tension_resistance(s, E250).value
    values = [
        check(s, E250, t_ed=0.2 * td, m_ed_major=f * md).utilisation for f in (0.1, 0.3, 0.6, 0.9)
    ]
    assert values == sorted(values)
    values = [check(s, E250, t_ed=f * td, m_ed_major=0.4 * md).utilisation for f in (0.1, 0.3, 0.6)]
    assert values == sorted(values)


def test_check_high_shear_reduces_moment() -> None:
    # 16.2.1: V <= 0.6 Vd gives no reduction; above it the moment capacity falls (16.2.2 a).
    s = _get("ISMB 300")
    vd = shear_resistance(s, E250).value
    md = bending_resistance_major(s, E250).value
    low = check(s, E250, m_ed_major=0.8 * md, v_ed_major=0.5 * vd)
    high = check(s, E250, m_ed_major=0.8 * md, v_ed_major=0.9 * vd)
    assert low.utilisation == pytest.approx(0.8)
    assert high.utilisation > low.utilisation
    assert high.shear_utilisation == pytest.approx(0.9)


def test_check_rejects_bad_input() -> None:
    s = _get("ISMB 300")
    with pytest.raises(ValueError):
        check(s, E250)
    with pytest.raises(ValueError):
        check(s, E250, n_ed=1.0, t_ed=1.0)
    with pytest.raises(ValueError):
        check(s, E250, m_ed_major=-1.0)


def test_thin_web_is_refused_not_silently_designed() -> None:
    # d/tw > 67 eps: shear buckling governs (15.2.1.1, 15.4.2), not implemented.
    s = dataclasses.replace(_get("ISMB 300"), tw=3.0)
    with pytest.raises(NotImplementedError):
        bending_resistance_major(s, E250)
    with pytest.raises(NotImplementedError):
        shear_resistance(s, E250)


def test_every_trace_row_has_five_strings_and_a_clause() -> None:
    s = _get("ISMB 600")
    for res in (
        axial_compression_resistance(s, E250),
        axial_tension_resistance(s, E250),
        bending_resistance_major(s, E250),
    ):
        assert res.trace
        for row in res.trace:
            assert len(row) == 5 and all(isinstance(x, str) for x in row)
            assert row[4], row
