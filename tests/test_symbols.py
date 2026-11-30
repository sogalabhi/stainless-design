import re
from pathlib import Path

import pytest

from helpers import GAMMA_M0, NU, OMEGA, grade_material
from stainless_csm import services
from stainless_csm.core.enums import SectionType, StainlessFamily
from stainless_csm.csm.bending import BendingAxis, DesignAxisMethod, NeutralAxisInput
from stainless_csm.csm.deformation_capacity import SectionFamily
from stainless_csm.csm.scope import MemberType
from stainless_csm.csm.tension import CSMTension, TensionInput
from stainless_csm.material_models.csm_bilinear import CSMBilinearModel
from stainless_csm.normal_method.templates import computed_m_c_rd
from stainless_csm.sections.properties import CustomLink, CustomNode, section_properties
from stainless_csm.sections.templates import Fabrication, ISection, PlateRole
from stainless_csm.symbols import (
    README_END,
    README_START,
    load_symbols,
    symbols_for,
    symbols_markdown,
)

ROOT = Path(__file__).resolve().parent.parent
KNOWN = {entry.symbol for entry in load_symbols()}


def test_symbols_are_unique_and_complete() -> None:
    symbols = [e.symbol for e in load_symbols()]
    assert len(symbols) == len(set(symbols))
    for entry in load_symbols():
        assert entry.name and entry.meaning and entry.unit and entry.clause and entry.group
        assert entry.topics


def test_every_meaning_is_one_short_line() -> None:
    for entry in load_symbols():
        assert "\n" not in entry.meaning
        assert len(entry.meaning) <= 140, entry.symbol
        assert entry.meaning.endswith("."), entry.symbol


def test_latex_is_balanced() -> None:
    for entry in load_symbols():
        assert entry.latex.count("{") == entry.latex.count("}"), entry.symbol


def test_topics_are_the_pages() -> None:
    assert {t for e in load_symbols() for t in e.topics} == {
        "material",
        "tension",
        "deformation",
        "compression",
        "bending",
        "combined",
        "summary",
    }
    assert 0 < len(symbols_for("tension")) < len(load_symbols())
    assert 0 < len(symbols_for("compression")) < len(load_symbols())
    assert 0 < len(symbols_for("bending")) < len(load_symbols())
    assert len(symbols_for(None)) == len(load_symbols())


def normalised(symbol: str) -> str:
    """'σ_cr,p [web]' is the glossary entry 'σ_cr,p'."""
    return re.sub(r"\s*\[.*\]$", "", symbol)


def trace_symbols() -> set[str]:
    model = CSMBilinearModel(grade_material("1.4307"))
    tension = CSMTension(TensionInput(model, 1000.0, SectionType.I_SECTION, GAMMA_M0)).calculate()
    found = {s.symbol for s in tension.trace}
    # 5.1.2.3: the working of f_ya and f_ua of each cold-formed product, and of each family
    cold_forms = (
        (StainlessFamily.AUSTENITIC, services.ColdFormedProduct.PRESS_BRAKED),
        (StainlessFamily.DUPLEX, services.ColdFormedProduct.RHS),
        (StainlessFamily.FERRITIC, services.ColdFormedProduct.CHS),
    )
    for family, product in cold_forms:
        cold = services.ColdFormedForm(
            product,
            3.0,
            0.2,
            area=800.0,
            corner_radius=None,
            bend_radius_as_2t=True,
            corners=2,
            b=50.0,
            h=100.0,
            d=100.0,
        )
        built = services.build_material(
            services.MaterialForm(None, 200_000.0, family, 300.0, 600.0, False, cold)
        )
        found |= {s.symbol for s in CSMBilinearModel(built).trace}
    geometries = (
        services.GeometryForm(
            services.GeometryKind.PLATES,
            plates=(
                services.PlateForm("web", 300, 6, 4.0),
                services.PlateForm("flange", 72, 10, 0.43),
            ),
        ),
        services.GeometryForm(services.GeometryKind.CHS, d=100, t=3),
        services.GeometryForm(
            services.GeometryKind.SIGMA_CR,
            sigma_cr_cs=840.0,
            family=SectionFamily.FLAT_PLATES,
        ),
    )
    k = {role: 0.43 for role in PlateRole}

    def template(shape: SectionType, **dims: float) -> services.GeometryForm:
        return services.GeometryForm(
            services.GeometryKind.TEMPLATE,
            shape=shape,
            fabrication=Fabrication.ROLLED,
            k_sigma=k,
            **dims,  # type: ignore[arg-type]
        )

    templates = (
        template(SectionType.I_SECTION, h=200, b=100, tw=5.6, tf=8.5, r=12),
        template(SectionType.T_SECTION, h=100, b=100, tw=6, tf=8, r=10, c_stem=80),
        template(SectionType.ANGLE, h=100, b=75, t=8),
        template(SectionType.RHS, h=100, b=50, t=4),
    )
    for geometry in (*geometries, *templates):
        form = services.DeformationForm(geometry, OMEGA, NU)
        found |= {s.symbol for s in services.run_deformation_capacity(model, form).trace}
    # B.6.2 with both formulas: a stocky and a slender section
    plates = (services.PlateForm("web", 100, 5, 4.0), services.PlateForm("web", 250, 3, 4.0))
    for plate in plates:
        geometry = services.GeometryForm(services.GeometryKind.PLATES, plates=(plate,))
        deformation = services.DeformationForm(geometry, OMEGA, NU)
        form = services.CompressionForm(deformation, 1000.0, GAMMA_M0)
        found |= {s.symbol for s in services.run_compression(model, form).trace}
    # B.6.3.2 with both formulas: a slender and a stocky section in bending
    for plate in (services.PlateForm("web", 250, 3, 8.0), services.PlateForm("web", 100, 5, 4.0)):
        geometry = services.GeometryForm(services.GeometryKind.PLATES, plates=(plate,))
        deformation = services.DeformationForm(geometry, OMEGA, NU)
        w_el, w_pl = 194_318.0, 220_640.0
        axis = BendingAxis.MAJOR
        bending = services.BendingForm(
            deformation, SectionType.I_SECTION, axis, w_el, w_pl, GAMMA_M0, 0.1
        )
        found |= {s.symbol for s in services.run_bending(model, bending).trace}
    # B.6.3.3: a T-section template about its major axis, by the midway method and by equilibrium
    t_geometry = services.GeometryForm(
        services.GeometryKind.TEMPLATE,
        shape=SectionType.T_SECTION,
        fabrication=Fabrication.ROLLED,
        h=100,
        b=100,
        tw=10,
        tf=10,
        r=0,
        c_stem=90,
        k_sigma={PlateRole.FLANGE: 0.43, PlateRole.STEM: 0.43},
    )
    for method, plastic in ((DesignAxisMethod.MIDWAY, 90.5), (DesignAxisMethod.EQUILIBRIUM, None)):
        bending = services.BendingForm(
            services.DeformationForm(t_geometry, OMEGA, NU),
            SectionType.T_SECTION,
            BendingAxis.MAJOR,
            194_318.0,
            220_640.0,
            GAMMA_M0,
            0.1,
            neutral_axis=NeutralAxisInput(100.0, 79.0, method, plastic),
        )
        found |= {s.symbol for s in services.run_bending(model, bending).trace}
    # a custom section: the detection steps (symmetry, shape, h/b of a channel, equal legs)
    drawings = (
        (
            SectionType.CHANNEL,
            [(0, 0), (0, 200), (60, 0), (60, 200)],
            [(3, 1, 10), (1, 2, 6), (2, 4, 10)],
        ),
        (SectionType.ANGLE, [(0, 0), (80, 0), (0, 80)], [(2, 1, 8), (1, 3, 8)]),
    )
    for shape, points, links in drawings:
        custom = services.BendingForm(
            services.DeformationForm(
                services.GeometryForm(
                    services.GeometryKind.PLATES, plates=(services.PlateForm("web", 100, 5, 4.0),)
                ),
                OMEGA,
                NU,
            ),
            shape,
            BendingAxis.MINOR if shape is SectionType.CHANNEL else BendingAxis.MAJOR,
            194_318.0,
            220_640.0,
            GAMMA_M0,
            0.1,
            neutral_axis=NeutralAxisInput(60.0, 20.0, DesignAxisMethod.MIDWAY, 30.0),
            symmetric_about_axis=False if shape is SectionType.CHANNEL else None,
            custom_nodes=tuple(CustomNode(i, x, y) for i, (x, y) in enumerate(points, start=1)),
            custom_links=tuple(CustomLink(a, b, t) for a, b, t in links),
        )
        found |= {s.symbol for s in services.run_bending(model, custom).trace}
        found |= {"sym_axis [your choice]"} if shape is SectionType.CHANNEL else set()
    # B.6.4.1: every criterion (B.21, B.22, B.23, B.24), the axial-only check and n_csm >= 1
    rhs = services.GeometryForm(
        services.GeometryKind.TEMPLATE,
        shape=SectionType.RHS,
        h=150,
        b=100,
        t=6,
        r_o=12,
        k_sigma={PlateRole.WEB: 4.0, PlateRole.FLANGE: 4.0},
    )
    axis = services.CombinedAxisForm(rhs, 150_000.0, 190_000.0, 0.1)
    for n_ed, m_y, m_z in (
        (240_000.0, 10e6, 0.0),
        (240_000.0, 0.0, 5e6),
        (240_000.0, 10e6, 5e6),
        (240_000.0, 0.0, 0.0),
        (900_000.0, 10e6, 0.0),
    ):
        combined = services.CombinedForm(
            SectionType.RHS,
            services.DeformationForm(rhs, OMEGA, NU),
            2800.0,
            GAMMA_M0,
            n_ed,
            m_y,
            m_z,
            axis,
            axis,
        )
        found |= {s.symbol for s in services.run_combined(model, combined).trace}
    thin = services.GeometryForm(
        services.GeometryKind.TEMPLATE,
        shape=SectionType.RHS,
        h=150,
        b=100,
        t=2,
        r_o=0.0,
        k_sigma={PlateRole.WEB: 4.0, PlateRole.FLANGE: 4.0},
    )
    slender = services.CombinedForm(
        SectionType.RHS,
        services.DeformationForm(thin, OMEGA, NU),
        950.0,
        GAMMA_M0,
        20_000.0,
        1e6,
        0.0,
        services.CombinedAxisForm(thin, 40e3, 45e3, 0.1),
    )
    found |= {s.symbol for s in services.run_combined(model, slender).trace}
    # B.6.4.2: an I-section, every criterion (B.25, B.26, B.27, B.23 with its exponents, B.24)
    i_geometry = services.GeometryForm(
        services.GeometryKind.TEMPLATE,
        shape=SectionType.I_SECTION,
        fabrication=Fabrication.ROLLED,
        h=200,
        b=100,
        tw=5.6,
        tf=8.5,
        r=12,
        k_sigma={PlateRole.WEB: 4.0, PlateRole.FLANGE: 0.43},
    )
    i_axis = services.CombinedAxisForm(i_geometry, 194_300.0, 220_600.0, 0.1)
    for n_ed, m_y, m_z in (
        (300_000.0, 10e6, 0.0),
        (100_000.0, 0.0, 1e6),
        (400_000.0, 0.0, 1e6),
        (300_000.0, 10e6, 1e6),
        (3_000_000.0, 10e6, 0.0),
    ):
        i_combined = services.CombinedForm(
            SectionType.I_SECTION,
            services.DeformationForm(i_geometry, OMEGA, NU),
            2848.0,
            GAMMA_M0,
            n_ed,
            m_y,
            m_z,
            i_axis,
            i_axis,
        )
        found |= {s.symbol for s in services.run_combined(model, i_combined).trace}
    # B.6.4.3: a circular hollow section: B.28 (and n_csm >= 1), B.29, the resultant of two moments
    for d, t, n_ed, m_ed, m_y, m_z in (
        (100.0, 2.5, 100_000.0, 3e6, None, None),
        (100.0, 2.5, 1_000_000.0, 3e6, None, None),
        (150.0, 1.0, 40_000.0, None, 1.2e6, 1.6e6),
        (150.0, 1.0, 40_000.0, 0.0, None, None),
    ):
        tube = services.GeometryForm(services.GeometryKind.CHS, d=d, t=t)
        chs_combined = services.CombinedForm(
            SectionType.CHS,
            services.DeformationForm(tube, OMEGA, NU),
            3.14159 * d * t,
            GAMMA_M0,
            n_ed,
            m_y,
            m_z,
            m_ed=m_ed,
            bending=services.CombinedAxisForm(tube, 30e3, 40e3, 0.1),
        )
        found |= {s.symbol for s in services.run_combined(model, chs_combined).trace}
    # M_c,Rd of 8.2.4 for B.18: a Class 1 and a Class 4 template (A_eff, W_eff, rho_p, k_sigma(psi))
    stocky = ISection(200, 120, 8, 6, Fabrication.ROLLED, r=0)
    slender = ISection(400, 120, 3, 6, Fabrication.ROLLED, r=0)
    for i_section in (stocky, slender):
        props = section_properties(i_section)
        computed = computed_m_c_rd(
            i_section, f_y=210.0, gamma_m0=GAMMA_M0, about="y", w_el=props.w_el_y, w_pl=props.w_pl_y
        )
        found |= {s.symbol for s in computed.trace}
    # B.1 to B.3: the working of the scope checks (cross-section, lateral-torsional, member limits)
    summary = services.SummaryForm(
        services.MaterialForm("1.4307", 200_000.0),
        compression=services.CompressionForm(
            services.DeformationForm(plates_geometry(), OMEGA, NU), 1000.0, GAMMA_M0
        ),
        bending=(
            services.BendingForm(
                services.DeformationForm(plates_geometry(), OMEGA, NU),
                SectionType.I_SECTION,
                BendingAxis.MAJOR,
                194_318.0,
                220_640.0,
                GAMMA_M0,
                0.1,
            ),
        ),
        member_type=MemberType.OTHER_OPEN,
        member_lambda_major=0.1,
        member_lambda_minor=0.1,
    )
    found |= {s.symbol for s in services.run_summary(model, summary).trace}
    tube = services.GeometryForm(services.GeometryKind.CHS, d=100, t=3)
    summary = services.SummaryForm(
        services.MaterialForm("1.4307", 200_000.0),
        compression=services.CompressionForm(
            services.DeformationForm(tube, OMEGA, NU), 1000.0, GAMMA_M0
        ),
    )
    found |= {s.symbol for s in services.run_summary(model, summary).trace}
    return {normalised(s) for s in found}


def plates_geometry() -> services.GeometryForm:
    return services.GeometryForm(
        services.GeometryKind.PLATES, plates=(services.PlateForm("web", 100, 5, 4.0),)
    )


@pytest.mark.parametrize("symbol", sorted(trace_symbols()))
def test_every_symbol_in_a_calculation_trace_is_explained(symbol: str) -> None:
    assert symbol in KNOWN, f"{symbol} appears in a trace but has no glossary entry"


def test_readme_table_matches_the_glossary() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    block = readme.split(README_START)[1].split(README_END)[0].strip()
    assert block == symbols_markdown(), "run: python -m stainless_csm.symbols and paste into README"


DIAGRAMS = {"csm_curve", "plate", "section", "base_curve", "tension", "compression", "bending"}


def test_every_symbol_has_a_detail_and_a_known_diagram() -> None:
    for entry in load_symbols():
        assert len(entry.detail) >= 80, entry.symbol
        assert "\n" not in entry.detail, entry.symbol
        assert entry.diagram in DIAGRAMS, entry.symbol
