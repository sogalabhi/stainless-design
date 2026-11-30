"""Finite strip buckling of the section templates (plan.md 4g, EN 1993-1-4:2025 B.5.2(2)).

E 200 000 N/mm2, nu 0.3, centreline models, six strips per plate. The values pinned here are the
prototype values of plan.md 4g, checked against pyCUFSM in docs/pycufsm-spike.md.
"""

from __future__ import annotations

import itertools
import math

import pytest

from stainless_csm.buckling import signature
from stainless_csm.buckling.signature import (
    LOCAL_SCALE_MULTIPLE,
    BucklingResult,
    WavelengthScale,
    run_buckling,
)
from stainless_csm.buckling.solver import StripSection, solve_signature
from stainless_csm.buckling.strip_model import LoadCase, StripModel, build_strip_model
from stainless_csm.core.enums import SectionType
from stainless_csm.core.errors import (
    InvalidMaterialError,
    InvalidSectionError,
    NotApplicableError,
)
from stainless_csm.sections.templates import (
    CHS,
    RHS,
    Angle,
    Channel,
    Fabrication,
    ISection,
    Template,
    TSection,
)

# pyCUFSM 0.2.0 triggers NumPy's one-element-array deprecation thousands of times per run.
pytestmark = [
    pytest.mark.slow,
    pytest.mark.filterwarnings(
        "ignore:Conversion of an array with ndim > 0 to a scalar:DeprecationWarning"
    ),
]

E = 200_000.0
NU = 0.3
ROLLED = Fabrication.ROLLED

I_SECTION = ISection(300, 200, 4, 6, ROLLED, r=0)
STOCKY_I = ISection(200, 200, 9, 15, ROLLED, r=0)
CHANNEL = Channel(200, 75, 4, 6, ROLLED, r=0)
T_SECTION = TSection(150, 150, 4, 6, ROLLED, c_stem=100, r=0)
STOCKY_T = TSection(100, 150, 8, 10, ROLLED, c_stem=60, r=0)
ANGLE = Angle(100, 100, 3)
RHS_SECTION = RHS(200, 100, 4)


def _k(stress: float, b: float, t: float) -> float:
    return stress * b**2 * 12.0 * (1.0 - NU**2) / (math.pi**2 * E * t**2)


def _local(result: BucklingResult) -> float:
    assert result.sigma_cr_cs is not None, result.no_value_reason
    return result.sigma_cr_cs


# ----- the 4g test values -----


def test_i_section_compression() -> None:
    result = run_buckling(I_SECTION, E, NU)
    assert _local(result) == pytest.approx(209.2, rel=0.01)
    assert result.half_wavelength_cs == pytest.approx(231.0, rel=0.03)
    assert result.minima[0].scale is WavelengthScale.LOCAL


def test_i_section_major_axis_bending_has_one_at_the_extreme_fibre() -> None:
    result = run_buckling(I_SECTION, E, NU, LoadCase.BENDING_MAJOR)
    assert _local(result) == pytest.approx(388.3, rel=0.01)
    assert result.half_wavelength_cs == pytest.approx(367.0, rel=0.03)
    model = build_strip_model(I_SECTION, LoadCase.BENDING_MAJOR)
    stress = dict(zip(model.section.nodes, model.section.stresses, strict=True))
    # 1 N/mm2 at the extreme fibre h/2 = 150 mm, so the flange centreline (147 mm) has 0.98.
    assert max(stress.values()) == pytest.approx(147.0 / 150.0)
    assert min(stress.values()) == pytest.approx(-147.0 / 150.0)


def test_stocky_i_section_compression() -> None:
    result = run_buckling(STOCKY_I, E, NU)
    assert _local(result) == pytest.approx(2087.0, rel=0.01)
    assert result.half_wavelength_cs == pytest.approx(405.0, rel=0.03)


def test_square_tube_internal_plate_k_is_four() -> None:
    # Centreline 100 x 100: outer 101, wall 1.
    model = build_strip_model(RHS(101, 101, 1))
    stress = solve_signature(model.section, E, NU, [100.0], classify=False).load_factors[0]
    assert _k(float(stress), 100.0, 1.0) == pytest.approx(4.0, rel=0.005)


def test_six_and_twelve_strips_agree() -> None:
    six = signature._analyse(build_strip_model(I_SECTION, strips=6), E, NU)
    twelve = signature._analyse(build_strip_model(I_SECTION, strips=12), E, NU)
    assert _local(six) == pytest.approx(_local(twelve), rel=0.005)


def test_long_half_wavelength_is_minor_axis_euler_stress() -> None:
    model = build_strip_model(I_SECTION)
    area = inertia = 0.0  # about the vertical centroidal axis, x = 0
    for i, j, t in model.section.elements:
        (x0, y0), (x1, y1) = model.section.nodes[i], model.section.nodes[j]
        length = math.hypot(x1 - x0, y1 - y0)
        area += t * length
        inertia += t * length * (((x0 + x1) / 2.0) ** 2 + (x1 - x0) ** 2 / 12.0)
    long = 10_000.0
    euler = math.pi**2 * E * inertia / (area * long**2)
    stress = solve_signature(model.section, E, NU, [long], classify=False).load_factors[0]
    assert float(stress) == pytest.approx(euler, rel=0.01)


# ----- the rule on every template -----

# (section, case, sigma_cr,cs, half-wavelength): from the runs of docs/pycufsm-spike.md and this
# module, to 1 % for the stress.
RULE_CASES: list[tuple[Template, LoadCase, float, float]] = [
    (I_SECTION, LoadCase.COMPRESSION, 209.2, 231.0),
    (I_SECTION, LoadCase.BENDING_MAJOR, 388.3, 367.0),
    (I_SECTION, LoadCase.BENDING_MINOR, 820.3, 214.0),
    (STOCKY_I, LoadCase.COMPRESSION, 2087.0, 405.0),
    (CHANNEL, LoadCase.COMPRESSION, 436.2, 185.0),
    (CHANNEL, LoadCase.BENDING_MAJOR, 830.3, 225.0),
    (T_SECTION, LoadCase.COMPRESSION, 145.4, 318.0),
    (T_SECTION, LoadCase.BENDING_MINOR, 1448.5, 162.0),
    (RHS_SECTION, LoadCase.COMPRESSION, 388.9, 162.0),
    (RHS_SECTION, LoadCase.BENDING_MAJOR, 1545.2, 99.0),
    (RHS_SECTION, LoadCase.BENDING_MINOR, 435.0, 153.0),
]


@pytest.mark.parametrize(("section", "case", "sigma", "length"), RULE_CASES)
def test_rule_gives_the_first_local_scale_minimum(
    section: Template, case: LoadCase, sigma: float, length: float
) -> None:
    result = run_buckling(section, E, NU, case)
    assert _local(result) == pytest.approx(sigma, rel=0.01)
    assert result.half_wavelength_cs == pytest.approx(length, rel=0.03)
    assert result.rule is not None
    assert result.no_value_reason is None
    first = result.minima[0]
    assert first.scale is WavelengthScale.LOCAL
    assert first.half_wavelength <= LOCAL_SCALE_MULTIPLE * max(result.plate_widths)
    assert any("No split" in note and "B.5.2(2)" in note for note in result.notes)


def test_local_scale_minima_lie_well_inside_the_multiple() -> None:
    """Every local minimum of the spike and template sections is at 2.2 widest plates or less;
    the lipped channel's distortional minimum (810 mm, plate 200 mm) is at 4.05."""
    for section, case, _sigma, _length in RULE_CASES:
        first = run_buckling(section, E, NU, case).minima[0]
        assert first.over_widest_plate < 2.3
    assert 2.3 < LOCAL_SCALE_MULTIPLE < 4.0


def test_square_tube_second_minimum_is_not_used() -> None:
    result = run_buckling(RHS(100, 100, 1), E, NU)
    assert [m.scale for m in result.minima] == [WavelengthScale.LOCAL, WavelengthScale.LONG]
    assert _local(result) == pytest.approx(result.minima[0].critical_stress)
    assert any("not used" in note for note in result.notes)


def _lipped_channel_model() -> StripModel:
    """200 x 75 x 20 x 1.5 lipped channel (CUFSM's classic check, not a template)."""
    path = [(75.0, -80.0), (75.0, -100.0), (0.0, -100.0), (0.0, 100.0), (75.0, 100.0), (75.0, 80.0)]
    nodes: list[tuple[float, float]] = []
    for (x0, y0), (x1, y1) in itertools.pairwise(path):
        nodes += [(x0 + (x1 - x0) * k / 6, y0 + (y1 - y0) * k / 6) for k in range(6)]
    nodes.append(path[-1])
    elements = tuple((i, i + 1, 1.5) for i in range(len(nodes) - 1))
    section = StripSection(tuple(nodes), elements, tuple(1.0 for _ in nodes))
    widths = (20.0, 75.0, 200.0, 75.0, 20.0)
    return StripModel(section, widths, SectionType.CHANNEL, LoadCase.COMPRESSION, 200.0, 75.0)


def test_lipped_channel_distortional_minimum_is_long_scale_and_not_used() -> None:
    """The one known distortional minimum: 810 mm against a widest plate of 200 mm (4.05), where
    the local minimum is at 155 mm (0.78)."""
    result = signature._analyse(_lipped_channel_model(), E, NU)
    local, distortional = result.minima[0], result.minima[1]
    assert local.scale is WavelengthScale.LOCAL
    assert local.critical_stress == pytest.approx(56.9, rel=0.01)
    assert local.half_wavelength == pytest.approx(155.0, rel=0.05)
    assert distortional.scale is WavelengthScale.LONG
    assert distortional.critical_stress == pytest.approx(141.4, rel=0.01)
    assert distortional.half_wavelength == pytest.approx(810.0, rel=0.05)
    assert distortional.over_widest_plate > LOCAL_SCALE_MULTIPLE
    assert result.sigma_cr_cs == pytest.approx(local.critical_stress)


# ----- no value -----


def test_stocky_t_section_has_no_minimum() -> None:
    result = run_buckling(STOCKY_T, E, NU)
    assert result.minima == ()
    assert result.sigma_cr_cs is None
    assert result.rule is None
    assert result.no_value_reason is not None
    assert "B.9" in result.no_value_reason
    assert "stocky" in result.no_value_reason
    assert len(result.trace) == 0


def test_angle_has_no_local_minimum() -> None:
    result = run_buckling(ANGLE, E, NU)
    assert result.sigma_cr_cs is None
    assert result.no_value_reason is not None
    assert "torsion" in result.no_value_reason
    assert "B.9" in result.no_value_reason


# ----- trace, curve, cache -----


def test_trace_names_clause_solver_and_minimum() -> None:
    result = run_buckling(I_SECTION, E, NU)
    step = result.trace.get("σ_cr,cs")
    assert step.clause == "B.5.2(2)"
    assert step.value == pytest.approx(_local(result))
    assert "pyCUFSM" in step.description
    assert result.solver_version in step.description
    assert "ℓ" in step.description
    assert step.source is not None
    assert "B.5.2(2)" in step.source.citation
    length = result.trace.get("ℓ_cr,cs")
    assert length.value == pytest.approx(result.half_wavelength_cs)


def test_curve_is_80_log_spaced_lengths_from_the_narrowest_plate_to_the_overall_size() -> None:
    result = run_buckling(I_SECTION, E, NU)
    lengths = result.half_wavelengths
    assert len(lengths) == len(result.critical_stresses) == 80
    assert lengths[0] == pytest.approx(0.2 * 100.0)  # outstand of the flange, 100 mm
    assert lengths[-1] == pytest.approx(50.0 * 300.0)
    ratios = [b / a for a, b in itertools.pairwise(lengths)]
    assert max(ratios) == pytest.approx(min(ratios))
    assert result.section_type is SectionType.I_SECTION
    assert result.load_case is LoadCase.COMPRESSION


def test_second_call_is_a_cache_hit() -> None:
    signature.clear_cache()
    first = run_buckling(CHANNEL, E, NU)
    _, misses = signature.cache_info()
    second = run_buckling(CHANNEL, E, NU)
    hits, misses_after = signature.cache_info()
    assert second is first
    assert hits >= 1
    assert misses_after == misses
    # A dimension that does not enter the model (the root radius) hits the same entry.
    third = run_buckling(Channel(200, 75, 4, 6, ROLLED, r=12), E, NU)
    assert third is first
    # A different E is a different entry.
    assert run_buckling(CHANNEL, 195_000.0, NU) is not first


# ----- errors -----


def test_chs_is_not_modelled() -> None:
    with pytest.raises(NotApplicableError, match=r"B\.11"):
        run_buckling(CHS(100, 2), E, NU)


@pytest.mark.parametrize(
    ("section", "case"),
    [
        (CHANNEL, LoadCase.BENDING_MINOR),
        (T_SECTION, LoadCase.BENDING_MAJOR),
        (ANGLE, LoadCase.BENDING_MAJOR),
        (ANGLE, LoadCase.BENDING_MINOR),
    ],
)
def test_axis_that_is_not_one_of_symmetry_names_b633(
    section: Channel | TSection | Angle, case: LoadCase
) -> None:
    with pytest.raises(NotApplicableError, match=r"B\.6\.3\.3"):
        run_buckling(section, E, NU, case)


def test_impossible_shape_and_material_are_rejected() -> None:
    with pytest.raises(InvalidSectionError):
        run_buckling(ISection(10, 200, 4, 6, ROLLED, r=0), E, NU)
    with pytest.raises(InvalidSectionError):
        run_buckling(RHS(100, 100, 60), E, NU)
    with pytest.raises(InvalidMaterialError):
        run_buckling(I_SECTION, -1.0, NU)
    with pytest.raises(InvalidMaterialError):
        run_buckling(I_SECTION, E, 0.6)
