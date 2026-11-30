"""M_c,Rd of 8.2.4 for B.18 (B.6.3.1(2)): classification (7.5), effective widths (8.2.2), (8.8).

Hand calculations, f_y of Table 5.1 (1.4301: 210 N/mm2, 1.4462: 450 N/mm2), gamma_M0 = 1.1 (typed):

    eps(210) = sqrt(235 / 210) = 1.057850      eps(450) = sqrt(235 / 450) = 0.722649

Table 7.2 (bending, other sections): Class 1 72 eps, Class 2 76 eps, Class 3 99 eps; uniform
compression 33, 35, 37 eps. Table 7.3 outstand (other sections, pure compression): 9, 10, 14 eps.
Table 7.4 tube in bending: 50, 70, 280 eps^2; angle: h/t <= 15 eps and (b + h)/2t <= 11.5 eps.
"""

import pytest

from helpers import GAMMA_M0, NU, OMEGA, E, grade_material
from stainless_csm import services
from stainless_csm.api.main import app
from stainless_csm.core.enums import SectionType
from stainless_csm.core.errors import MissingInputError, NotApplicableError
from stainless_csm.csm.bending import (
    BendingAxis,
    DesignAxisMethod,
    NeutralAxisInput,
    moment_b18,
)
from stainless_csm.material_models.csm_bilinear import CSMBilinearModel
from stainless_csm.normal_method.templates import (
    ComputedMcRd,
    NormalMethodUnavailable,
    computed_m_c_rd,
)
from stainless_csm.sections.properties import section_properties
from stainless_csm.sections.templates import (
    CHS,
    RHS,
    Angle,
    Channel,
    Fabrication,
    ISection,
    PlateRole,
    Template,
    TSection,
)
from test_decision_path import i_geometry

ROLLED = Fabrication.ROLLED
G = 1.1


def mcrd(
    template: Template,
    fy: float,
    about: str = "y",
    w_el: float | None = None,
    w_pl: float | None = None,
) -> ComputedMcRd:
    """M_c,Rd with the template's own W_el and W_pl unless typed."""
    props = section_properties(template)
    w_el = w_el or (props.w_el_y if about == "y" else props.w_el_z)
    w_pl = w_pl or (props.w_pl_y if about == "y" else props.w_pl_z)
    return computed_m_c_rd(template, f_y=fy, gamma_m0=G, about=about, w_el=w_el, w_pl=w_pl)


# --- I-section, 1.4301 and 1.4462 -------------------------------------------------------------
# h = 200, b = 120, t_w = 8, t_f = 6, sharp corners (r = 0), rolled.
#   c_w = 200 - 12 = 188, c_w/t_w = 23.5;  c_f = (120 - 8)/2 = 56, c_f/t_f = 9.333
#   I_y = 2 (120 x 6^3/12 + 120 x 6 x 97^2) + 8 x 188^3/12 = 13 553 280 + 4 429 781.3 = 17 983 061.3
#   W_el = I_y / 100 = 179 830.6;   W_pl = 120 x 6 x 194 + 8 x 188^2/4 = 139 680 + 70 688 = 210 368
#   1.4301: web 23.5 <= 72 eps = 76.2 (Class 1); flange 9.333 <= 9 eps = 9.52 (Class 1)
#           -> Class 1: M_c,Rd = W_pl f_y / gamma_M0 = 210 368 x 210 / 1.1 = 40 161 163.6 N mm
#   1.4462: web 23.5 <= 72 eps = 52.03 (Class 1); flange 9.333 > 10 eps = 7.23 and
#           <= 14 eps = 10.12 (Class 3)
#           -> Class 3: M_c,Rd = W_el f_y / gamma_M0 = 179 830.6 x 450 / 1.1 = 73 567 069 N mm
I_SECTION = ISection(200, 120, 8, 6, ROLLED, r=0)


def test_i_section_1_4301_is_class_1_and_uses_w_pl() -> None:
    r = mcrd(I_SECTION, 210.0)
    assert r.section_class == 1 and r.basis == "W_pl f_y"
    assert r.modulus == pytest.approx(210_368.0, rel=1e-9)
    assert r.value == pytest.approx(210_368.0 * 210.0 / 1.1, rel=1e-9)
    assert r.value == pytest.approx(40_161_163.6, abs=0.1)


def test_i_section_1_4462_is_class_3_and_uses_w_el() -> None:
    r = mcrd(I_SECTION, 450.0)
    assert r.section_class == 3 and r.basis == "W_el f_y"
    assert r.modulus == pytest.approx(179_830.61, abs=0.01)
    #   179 830.613 x 450 = 80 923 776.0;  / 1.1 = 73 567 069.1 N mm
    assert r.value == pytest.approx(80_923_776.0 / 1.1, abs=1.0)
    assert r.value == pytest.approx(73_567_069.1, abs=1.0)


def test_the_working_names_every_class_and_the_result() -> None:
    r = mcrd(I_SECTION, 210.0)
    symbols = [s.symbol for s in r.trace]
    assert "M_c,Rd [8.2.4, computed]" in symbols
    assert symbols[-1] == "M_c,Rd [8.2.4, computed]"
    assert "class [web]" in symbols and "class [flange outstand]" in symbols
    assert "class [section]" in symbols and "ε [8.2.4]" in symbols
    eps = next(s for s in r.trace if s.symbol == "ε [8.2.4]")
    assert eps.value == pytest.approx(1.057850, abs=1e-6)
    assert len(symbols) == len(set(symbols))  # one trace can hold them all
    web = next(s for s in r.trace if s.symbol == "class [web]")
    assert "23.5" in web.description and "Table 7.2" in web.description
    assert web.value == 1.0


# --- I-section, Class 4 (web) -----------------------------------------------------------------
# h = 400, b = 120, t_w = 3, t_f = 6, r = 0, rolled, 1.4301.
#   c_w = 388, c_w/t_w = 129.33 > 99 eps = 104.73: Class 4 (flange 9.75 <= 10 eps: Class 2)
#   First pass, psi = -1: k = 23.9, lambda_p = 129.33 / (27.7 x 1.05785 x sqrt(23.9)) = 0.9028,
#   rho (8.3) = (0.772 x 0.9028 - 0.02 x 2) / 0.9028^2 = 0.8061. The neutral axis then moves
#   (A = 2604, I = 70 492 048), psi of the web changes and the passes repeat; an independent
#   iteration (A_eff, I_eff about the new axis, strip at b_e1 + removed/2 from the compressed end)
#   converges to psi = -0.9416, k = 22.403, lambda_p = 0.93250, rho = 0.78054, z_c = 194.163,
#   W_eff = 334 265.1 mm3.   M_c,Rd = 334 265.1 x 210 / 1.1 = 63 814 24x N mm
def test_i_section_class_4_effective_modulus_matches_an_independent_iteration() -> None:
    template = ISection(400, 120, 3, 6, ROLLED, r=0)
    r = mcrd(template, 210.0)
    assert r.section_class == 4 and r.basis == "W_eff f_y"
    assert r.modulus == pytest.approx(334_265.1, rel=1e-6)
    assert r.value == pytest.approx(334_265.1 * 210.0 / 1.1, rel=1e-6)
    by = {s.symbol: s for s in r.trace}
    assert by["k_σ(ψ) [web]"].value == pytest.approx(22.403, abs=1e-3)
    assert by["λ_p [web, 8.2.2]"].value == pytest.approx(0.93250, abs=1e-4)
    assert by["ρ_p [web]"].value == pytest.approx(0.78054, abs=1e-4)
    assert by["A [8.2.2]"].value == pytest.approx(2604.0)
    assert any("SCI Design Manual" in n for n in r.notes)  # k_sigma has no EN 1993-1-5 here
    # the gross I = 70 492 048 and W_el = 352 460.2: the reduction is 5.2 %
    assert r.modulus / 352_460.24 == pytest.approx(0.9484, abs=1e-4)


# --- rectangular hollow section ---------------------------------------------------------------
# 100 x 50 x 4 (r_o = 8), typed W_pl = 34 000 mm3, bending about y-y.
#   web c = 100 - 12 = 88, c/t = 22 <= 72 eps (bending): Class 1; flange c = 38, c/t = 9.5 <= 33 eps
#   M_c,Rd = 34 000 x f_y / 1.1:  1.4301 6 490 909.1;  1.4462 13 909 090.9
@pytest.mark.parametrize(("fy", "expected"), [(210.0, 6_490_909.1), (450.0, 13_909_090.9)])
def test_rhs_class_1_uses_the_typed_plastic_modulus(fy: float, expected: float) -> None:
    r = mcrd(RHS(100, 50, 4, r_o=8), fy, w_pl=34_000.0, w_el=27_000.0)
    assert r.section_class == 1 and r.basis == "W_pl f_y"
    assert r.value == pytest.approx(expected, abs=0.1)
    assert any("other sections" in n for n in r.notes)  # no fabrication on an RHS template


# 200 x 100 x 3, sharp corners, 1.4462, about y-y: c_w = 191, c_w/t = 63.67 (bending: Class 3
# limit 99 eps = 71.54, so Class 3); c_f = 91, c_f/t = 30.33 > 37 eps = 26.74: Class 4 (flange)
#   flange: lambda_p = 30.333 / (27.7 x 0.722649 x sqrt(4)) = 0.75767; rho (8.3, psi = 1) =
#   (0.772 x 0.75767 - 0.02 x 4) / 0.75767^2 = 0.87955 (the limit is 0.386 + sqrt(0.069) = 0.6487)
#   web: psi = -0.9616 after the passes, rho = 1;  z_c = 98.129;  W_eff = 89 793.7 mm3 (independent
#   iteration, gross W_el = 94 724.9)   M_c,Rd = 89 793.7 x 450 / 1.1 = 36 733 785 N mm
def test_rhs_class_4_flange_matches_an_independent_iteration() -> None:
    r = mcrd(RHS(200, 100, 3, r_o=0), 450.0)
    assert r.section_class == 4
    assert r.modulus == pytest.approx(89_793.7, rel=1e-6)
    assert r.value == pytest.approx(36_733_785.0, rel=1e-6)
    by = {s.symbol: s for s in r.trace}
    assert by["λ_p [top flange, 8.2.2]"].value == pytest.approx(0.75767, abs=1e-4)
    assert by["ρ_p [top flange]"].value == pytest.approx(0.87955, abs=1e-4)


def test_rhs_about_the_other_axis_turns_the_section() -> None:
    """About z-z the walls of width b = 100 are the ones in bending: the same box turned."""
    about_z = mcrd(RHS(200, 100, 3, r_o=0), 450.0, about="z")
    turned = mcrd(RHS(100, 200, 3, r_o=0), 450.0, about="y")
    assert about_z.value == pytest.approx(turned.value, rel=1e-9)
    assert about_z.section_class == turned.section_class


def test_class_4_rhs_without_r_o_asks_for_the_radius() -> None:
    with pytest.raises(NormalMethodUnavailable, match="r_o"):
        computed_m_c_rd(
            RHS(200, 100, 3), f_y=450.0, gamma_m0=G, about="y", w_el=94_724.9, w_pl=105_000.0
        )


# --- circular hollow section ------------------------------------------------------------------
# d = 100, t = 3: d/t = 33.33.  1.4301: 50 eps^2 = 55.95 -> Class 1; 1.4462: eps^2 = 0.52222,
# 50 eps^2 = 26.11, 70 eps^2 = 36.56 -> Class 2.  Typed W_pl = 28 000 mm3.
#   M_c,Rd = 28 000 x 210 / 1.1 = 5 345 454.5;  28 000 x 450 / 1.1 = 11 454 545.5
@pytest.mark.parametrize(("fy", "expected"), [(210.0, 5_345_454.5), (450.0, 11_454_545.5)])
def test_chs_class_1_and_2_use_w_pl(fy: float, expected: float) -> None:
    r = mcrd(CHS(100, 3), fy, w_pl=28_000.0, w_el=22_000.0)
    assert r.section_class in (1, 2) and r.basis == "W_pl f_y"
    assert r.value == pytest.approx(expected, abs=0.1)


def test_chs_class_3_uses_w_el_and_class_4_is_refused() -> None:
    # d/t = 100 / 0.6 = 166.7: 1.4301 70 eps^2 = 78.3 < 166.7 <= 280 eps^2 = 313.3: Class 3
    r = mcrd(CHS(100, 0.6), 210.0, w_pl=5_000.0, w_el=4_500.0)
    assert r.section_class == 3 and r.value == pytest.approx(4_500.0 * 210.0 / 1.1, abs=0.1)
    with pytest.raises(NormalMethodUnavailable, match="EN 1993-1-6"):
        mcrd(CHS(1000, 3), 210.0, w_pl=1e6, w_el=9e5)  # d/t = 333 > 313.3


# --- the other templates ------------------------------------------------------------------------
def test_t_section_classes_and_axes() -> None:
    """T 100 x 100, t_w = 6, t_f = 8, r = 10, c_stem = 80, 1.4301 (eps = 1.05785).
    Flange c = (100 - 6 - 20)/2 = 37, c/t = 4.625 <= 9 eps; stem c/t = 80/6 = 13.33 > 10 eps = 10.58
    and <= 14 eps = 14.81 (Class 3). About y-y both outstands are classified in uniform compression
    (conservative): Class 3, W_el f_y. About z-z (the axis of symmetry) the stem lies on the neutral
    axis (Class 1) and the flange carries the elastic stress ratio: Class 1, W_pl f_y."""
    t = TSection(100, 100, 6, 8, ROLLED, c_stem=80, r=10)
    props = section_properties(t)
    about_y = mcrd(t, 210.0, "y")
    assert about_y.section_class == 3
    assert about_y.value == pytest.approx(props.w_el_y * 210.0 / 1.1, rel=1e-9)
    about_z = mcrd(t, 210.0, "z")
    assert about_z.section_class == 1
    assert about_z.value == pytest.approx(props.w_pl_z * 210.0 / 1.1, rel=1e-9)
    assert any("neutral axis: Class 1" in n for n in about_z.notes)


def test_channel_classes() -> None:
    """Channel 200 x 75, t_w = 6, t_f = 9, r = 10: web c = 200 - 18 - 20 = 162, c/t = 27 <= 72 eps;
    flange c = 75 - 6 - 10 = 59, c/t = 6.56 <= 9 eps = 9.52: Class 1 about both axes."""
    t = Channel(200, 75, 6, 9, ROLLED, r=10)
    props = section_properties(t)
    r = mcrd(t, 210.0, "y")
    assert r.section_class == 1
    assert r.value == pytest.approx(props.w_pl_y * 210.0 / 1.1, rel=1e-9)
    assert mcrd(t, 210.0, "z").section_class == 1


def test_angle_is_class_3_at_best_and_class_4_is_not_iterated() -> None:
    """Angle 100 x 75 x 8, r = 10, 1.4301: h/t = 12.5 <= 15 eps = 15.87; (b + h)/2t = 175/16 = 10.94
    <= 11.5 eps = 12.16; legs c = 100 - 8 - 10 = 82, c/t = 10.25 and 57/8 = 7.1 <= 14 eps = 14.81:
    Class 3, M_c,Rd = W_el f_y / gamma_M0 with the typed W_el = 19 746 mm3 = 3 769 690.9 N mm."""
    r = mcrd(Angle(100, 75, 8, r=10), 210.0, w_el=19_746.0, w_pl=35_000.0)
    assert r.section_class == 3
    assert r.value == pytest.approx(19_746.0 * 210.0 / 1.1, abs=0.1)
    # t = 3: h/t = 33 > 15.87: Class 4, which is not iterated for an angle
    with pytest.raises(NormalMethodUnavailable, match="principal axes"):
        mcrd(Angle(100, 75, 3, r=5), 210.0, w_el=9_000.0, w_pl=15_000.0)


def test_welded_sections_use_the_welded_rows() -> None:
    """Welded I 300 x 150, t_w = 6, t_f = 6, s = 4: flange c = (150 - 6 - 8)/2 = 68, c/t = 11.33:
    welded Class 3 limit 11.5 eps = 12.17 (Class 3); rolled would be 14 eps = 14.81 (also Class 3)
    but Class 2 needs 10 eps = 10.58, so neither is Class 2; web c = 300 - 12 - 8 = 280 / 6 = 46.7
    <= 72 eps. The section is Class 3."""
    r = mcrd(ISection(300, 150, 6, 6, Fabrication.WELDED, s=4), 210.0)
    assert r.welded and r.section_class == 3
    flange = next(s for s in r.trace if s.symbol == "class [flange outstand]")
    assert "11.33" in flange.description and "12.17" in flange.description


# --- B.18 through the service ------------------------------------------------------------------
# I-section 200 x 100 x 5.6 x 8.5, r = 12, rolled, 1.4301 (f_y = 210), gamma_M0 = 1.1, typed
# W_el = 200 000, W_pl = 230 000 mm3. Web c = 200 - 17 - 24 = 159, c/t = 28.39 <= 72 eps = 76.17;
# flange c = (100 - 5.6 - 24)/2 = 35.2, c/t = 4.14 <= 9 eps = 9.52: Class 1,
#   M_c,Rd = 230 000 x 210 / 1.1 = 43 909 090.9 N mm
M_C_RD = 230_000.0 * 210.0 / 1.1


def bending_form(m_c_rd: float | None = None, lam: float = 0.3) -> services.BendingForm:
    return services.BendingForm(
        services.DeformationForm(i_geometry(23.9, 0.43), OMEGA, NU),
        SectionType.I_SECTION,
        BendingAxis.MAJOR,
        200_000.0,
        230_000.0,
        GAMMA_M0,
        lam,
        m_c_rd=m_c_rd,
    )


def model() -> CSMBilinearModel:
    return CSMBilinearModel(grade_material("1.4301"))


def test_b18_uses_the_computed_m_c_rd_and_says_so() -> None:
    out = services.run_bending(model(), bending_form())
    assert out.m_c_rd_computed is not None and out.m_c_rd_computed.section_class == 1
    assert out.result.m_c_rd == pytest.approx(M_C_RD, abs=0.1)
    assert out.result.m_c_rd_computed is not None
    m_csm = out.result.resistance
    assert m_csm > M_C_RD  # B.18 applies
    # lambda_LT = 0.3: M_c,Rd + (M_csm,c,Rd - M_c,Rd) (0.4 - 0.3) / 0.2 = the mean of the two
    assert out.result.interpolated_resistance == pytest.approx(
        M_C_RD + (m_csm - M_C_RD) * 0.5, rel=1e-12
    )
    assert out.result.interpolated_resistance == pytest.approx(moment_b18(m_csm, M_C_RD, 0.3))
    symbols = [s.symbol for s in out.trace]
    assert "M_c,Rd [8.2.4, computed]" in symbols
    assert symbols.index("M_c,Rd [8.2.4, computed]") < symbols.index("M_c,Rd")
    assert symbols.index("M_c,Rd") < symbols.index("M_csm,int,Rd")
    step = out.trace.get("M_c,Rd")
    assert "computed" in step.description and step.source is not None
    assert step.source.kind.value == "derived"


def test_a_typed_m_c_rd_wins_over_the_computed_one() -> None:
    out = services.run_bending(model(), bending_form(m_c_rd=40_000_000.0))
    assert out.m_c_rd_computed is None
    assert out.result.m_c_rd == 40_000_000.0 and out.result.m_c_rd_computed is None
    assert "M_c,Rd [8.2.4, computed]" not in [s.symbol for s in out.trace]
    assert out.trace.get("M_c,Rd").source.kind.value == "input"  # type: ignore[union-attr]


def test_computed_and_typed_agree_when_the_typed_value_is_the_same() -> None:
    computed = services.run_bending(model(), bending_form())
    typed = services.run_bending(model(), bending_form(m_c_rd=M_C_RD))
    assert computed.result.design_resistance == pytest.approx(
        typed.result.design_resistance, rel=1e-9
    )


def test_below_0_2_nothing_is_computed() -> None:
    out = services.run_bending(model(), bending_form(lam=0.15))
    assert out.m_c_rd_computed is None and out.result.m_c_rd is None


def test_a_section_without_a_template_keeps_the_typed_requirement_with_the_reason() -> None:
    plates = services.GeometryForm(
        services.GeometryKind.PLATES, plates=(services.PlateForm("web", 100, 5, 23.9),)
    )
    form = services.BendingForm(
        services.DeformationForm(plates, OMEGA, NU),
        SectionType.I_SECTION,
        BendingAxis.MAJOR,
        200_000.0,
        230_000.0,
        GAMMA_M0,
        0.3,
    )
    with pytest.raises(MissingInputError, match=r"M_c,Rd.*section template") as error:
        services.run_bending(model(), form)
    assert error.value.missing == ("M_c,Rd",)


def test_a_class_4_angle_keeps_the_typed_requirement() -> None:
    geometry = services.GeometryForm(
        services.GeometryKind.TEMPLATE,
        shape=SectionType.ANGLE,
        h=100,
        b=75,
        t=3,
        r=5,
        k_sigma={PlateRole.LEG: 0.43},
    )
    form = services.BendingForm(
        services.DeformationForm(geometry, OMEGA, NU),
        SectionType.ANGLE,
        BendingAxis.MAJOR,
        9_000.0,
        15_000.0,
        GAMMA_M0,
        0.3,
        neutral_axis=NeutralAxisInput(75.0, 30.0, DesignAxisMethod.MIDWAY, 25.0),
    )
    with pytest.raises(MissingInputError, match="principal axes"):
        services.run_bending(model(), form)


def test_b18_still_refuses_when_the_computed_m_c_rd_is_not_smaller() -> None:
    """A stocky section whose CSM gain is below M_c,Rd (k = 0.43 web: slender, B.19)."""
    geometry = i_geometry(0.43, 0.43)  # a tiny web k_sigma: the CSM resistance is B.19, very low
    form = services.BendingForm(
        services.DeformationForm(geometry, OMEGA, NU),
        SectionType.I_SECTION,
        BendingAxis.MAJOR,
        200_000.0,
        230_000.0,
        GAMMA_M0,
        0.3,
    )
    with pytest.raises(NotApplicableError, match=r"8\.2\.4"):
        services.run_bending(model(), form)


# --- the website route ---------------------------------------------------------------------------


def test_the_bending_route_reports_where_m_c_rd_came_from() -> None:
    from fastapi.testclient import TestClient

    client = TestClient(app)
    body = {
        "material": {"designation": "1.4301", "elastic_modulus": E},
        "section_type": "I-section",
        "axis": "major",
        "geometry": {
            "kind": "template",
            "shape": "I-section",
            "fabrication": "rolled",
            "h": 200,
            "b": 100,
            "t_w": 5.6,
            "t_f": 8.5,
            "r": 12,
            "k_sigma": {"web": 23.9, "flange": 0.43},
        },
        "omega": OMEGA,
        "poisson_ratio": NU,
        "w_el": 200_000,
        "w_pl": 230_000,
        "gamma_m0": GAMMA_M0,
        "lambda_lt": 0.3,
    }
    out = client.post("/api/v1/bending", json=body).json()
    assert out["m_c_rd_source"] == "computed"
    assert out["m_c_rd"] == pytest.approx(M_C_RD, abs=0.1)
    assert out["m_c_rd_class"] == 1 and out["m_c_rd_basis"] == "W_pl f_y"
    assert "M_c,Rd [8.2.4, computed]" in [s["symbol"] for s in out["trace"]]
    typed = client.post("/api/v1/bending", json={**body, "m_c_rd": 40_000_000}).json()
    assert typed["m_c_rd_source"] == "typed" and typed["m_c_rd_class"] is None
    below = client.post("/api/v1/bending", json={**body, "lambda_lt": 0.1}).json()
    assert below["m_c_rd"] is None and below["m_c_rd_source"] is None


def test_the_main_package_does_not_import_the_comparison_package() -> None:
    import pathlib

    for path in pathlib.Path(__file__).parent.parent.glob("src/stainless_csm/normal_method/*.py"):
        text = path.read_text(encoding="utf-8")
        assert "stainless_csm.comparison" not in text.replace("``stainless_csm.comparison", ""), (
            path
        )
        assert not any(
            line.startswith(("import stainless_csm.comparison", "from stainless_csm.comparison"))
            for line in text.splitlines()
        ), path
