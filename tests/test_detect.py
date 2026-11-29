"""Detection of the type and the symmetry of a custom section from its nodes and links."""

import math

import pytest

from stainless_csm.core.enums import SectionType
from stainless_csm.core.errors import InvalidSectionError
from stainless_csm.sections.detect import (
    INTERNAL,
    OUTSTAND,
    DetectedSection,
    detect_custom_section,
)
from stainless_csm.sections.properties import CustomLink, CustomNode

Point = tuple[float, float]


def draw(
    points: list[Point], links: list[tuple[int, int, float]]
) -> tuple[list[CustomNode], list[CustomLink]]:
    """Nodes numbered 1.. in the order given; links as (from, to, thickness)."""
    nodes = [CustomNode(i, x, y) for i, (x, y) in enumerate(points, start=1)]
    return nodes, [CustomLink(a, b, t) for a, b, t in links]


def detect(points: list[Point], links: list[tuple[int, int, float]]) -> DetectedSection:
    return detect_custom_section(*draw(points, links))


def i_section(
    top: float = 100.0, bottom: float = 100.0, t_top: float = 10.0, t_bottom: float = 10.0
) -> DetectedSection:
    """Web 200 high and 6 thick at x = 0; flanges centred on it."""
    return detect(
        [(0, 0), (0, 200), (-bottom / 2, 0), (bottom / 2, 0), (-top / 2, 200), (top / 2, 200)],
        [(1, 2, 6), (3, 1, t_bottom), (1, 4, t_bottom), (5, 2, t_top), (2, 6, t_top)],
    )


# --- the shapes --------------------------------------------------------------------------------


def test_doubly_symmetric_i_section() -> None:
    d = i_section()
    assert d.shape is SectionType.I_SECTION
    assert d.reason is None
    assert d.description == "I-section"
    assert d.symmetric_about_y and d.symmetric_about_z
    assert d.major_axis == "y" and not d.web_horizontal
    assert d.dimensions["h"] == pytest.approx(210)  # overall: the flange rectangles add t_f/2
    assert d.dimensions["b"] == pytest.approx(100)
    assert d.dimensions["t_w"] == 6 and d.dimensions["t_f"] == 10
    assert d.h_over_b == pytest.approx(2.1)


def test_i_section_with_unequal_flange_widths_is_still_an_i_section() -> None:
    d = i_section(top=60, bottom=140)
    assert d.shape is SectionType.I_SECTION
    assert d.description == "I-section with unequal flanges"
    assert not d.symmetric_about_y  # not symmetric about its major axis: B.6.3.3
    assert d.symmetric_about_z
    assert (d.dimensions["b1"], d.dimensions["b2"]) == (140, 60)  # lower end of the web first
    assert d.dimensions["b"] == pytest.approx(140)
    assert any("unequal" in n or "wide" in n for n in d.notes)


def test_i_section_with_unequal_flange_thicknesses_keeps_the_shape_and_loses_symmetry() -> None:
    d = i_section(t_top=14, t_bottom=8)
    assert d.shape is SectionType.I_SECTION
    assert not d.symmetric_about_y and d.symmetric_about_z
    assert "t_f" not in d.dimensions
    assert d.dimensions["t_f1"] == 8 and d.dimensions["t_f2"] == 14
    assert any("different thicknesses" in n for n in d.notes)


def test_the_example_of_the_website_is_an_unequal_flange_i_section() -> None:
    d = detect(
        [(0, 0), (0, 280), (-47, 280), (47, 280), (-97, 0), (97, 0)],
        [(1, 2, 6), (3, 2, 10), (2, 4, 10), (5, 1, 10), (1, 6, 10)],
    )
    assert d.shape is SectionType.I_SECTION
    assert not d.symmetric_about_y and d.symmetric_about_z
    assert d.dimensions["b1"] == pytest.approx(194)
    assert d.dimensions["b2"] == pytest.approx(94)
    assert d.dimensions["t_f"] == 10 and d.dimensions["t_w"] == 6


def test_i_section_with_the_web_off_centre_is_symmetric_about_y_only() -> None:
    d = detect(
        [(0, 0), (0, 200), (-20, 0), (80, 0), (-20, 200), (80, 200)],
        [(1, 2, 6), (3, 1, 10), (1, 4, 10), (5, 2, 10), (2, 6, 10)],
    )
    assert d.shape is SectionType.I_SECTION
    assert d.symmetric_about_y and not d.symmetric_about_z
    assert any("not centred" in n for n in d.notes)


def test_a_web_drawn_as_two_links_is_one_plate() -> None:
    d = detect(
        [(0, 0), (0, 200), (-50, 0), (50, 0), (-50, 200), (50, 200), (0, 100)],
        [(1, 7, 6), (7, 2, 6), (3, 1, 10), (1, 4, 10), (5, 2, 10), (2, 6, 10)],
    )
    assert d.shape is SectionType.I_SECTION
    assert d.symmetric_about_y and d.symmetric_about_z
    web = [p for p in d.plates if p.role == INTERNAL]
    assert len(web) == 1 and web[0].links == (0, 1) and web[0].length == pytest.approx(200)
    assert d.plate_roles == (INTERNAL, INTERNAL, OUTSTAND, OUTSTAND, OUTSTAND, OUTSTAND)


def test_a_web_of_two_thicknesses_is_not_merged() -> None:
    d = detect(
        [(0, 0), (0, 200), (-50, 0), (50, 0), (-50, 200), (50, 200), (0, 100)],
        [(1, 7, 6), (7, 2, 8), (3, 1, 10), (1, 4, 10), (5, 2, 10), (2, 6, 10)],
    )
    assert d.shape is None
    assert d.reason is not None


def test_i_section_turned_a_quarter_has_its_major_axis_along_z() -> None:
    d = detect(
        [(0, 0), (200, 0), (0, -50), (0, 50), (200, -50), (200, 50)],
        [(1, 2, 6), (3, 1, 10), (1, 4, 10), (5, 2, 10), (2, 6, 10)],
    )
    assert d.shape is SectionType.I_SECTION
    assert d.web_horizontal and d.major_axis == "z"
    assert d.dimensions["h"] == pytest.approx(210)  # along the web
    assert d.dimensions["b"] == pytest.approx(100)
    assert any("turned" in n for n in d.notes)


def test_channel() -> None:
    d = detect(
        [(0, 0), (0, 200), (60, 0), (60, 200)],
        [(3, 1, 10), (1, 2, 6), (2, 4, 10)],
    )
    assert d.shape is SectionType.CHANNEL
    assert d.description == "channel"
    assert d.symmetric_about_y and not d.symmetric_about_z  # symmetric about the major axis
    assert d.major_axis == "y"
    assert d.dimensions["t_w"] == 6 and d.dimensions["t_f"] == 10
    assert d.plate_roles == (OUTSTAND, INTERNAL, OUTSTAND)


def test_channel_with_unequal_flanges_is_still_a_channel_and_loses_its_symmetry() -> None:
    d = detect(
        [(0, 0), (0, 200), (60, 0), (40, 200)],
        [(3, 1, 10), (1, 2, 6), (2, 4, 10)],
    )
    assert d.shape is SectionType.CHANNEL
    assert d.description == "channel with unequal flanges"
    assert not d.symmetric_about_y and not d.symmetric_about_z


def test_t_section() -> None:
    d = detect(
        [(0, 0), (0, 100), (-50, 100), (50, 100)],
        [(1, 2, 8), (3, 2, 10), (2, 4, 10)],
    )
    assert d.shape is SectionType.T_SECTION
    assert not d.symmetric_about_y and d.symmetric_about_z  # symmetric about the stem
    assert d.major_axis == "y"
    assert d.dimensions["t_w"] == 8 and d.dimensions["t_f"] == 10
    assert d.plate_roles == (OUTSTAND, OUTSTAND, OUTSTAND)


def test_t_section_upside_down_is_a_t_section() -> None:
    d = detect(
        [(0, 100), (0, 0), (-50, 0), (50, 0)],
        [(1, 2, 8), (3, 2, 10), (2, 4, 10)],
    )
    assert d.shape is SectionType.T_SECTION
    assert not d.symmetric_about_y and d.symmetric_about_z


def test_equal_angle_is_symmetric_about_its_diagonal_only() -> None:
    d = detect([(0, 0), (80, 0), (0, 80)], [(2, 1, 8), (1, 3, 8)])
    assert d.shape is SectionType.ANGLE
    assert d.legs_equal is True
    assert d.description == "equal-leg angle"
    assert not d.symmetric_about_y and not d.symmetric_about_z
    assert d.symmetric_about_diagonal
    assert any("45°" in n and "principal axes u-v" in n for n in d.notes)
    assert d.dimensions["t"] == 8
    assert d.plate_roles == (OUTSTAND, OUTSTAND)


def test_unequal_angle_and_equal_legs_of_different_thickness() -> None:
    unequal = detect([(0, 0), (60, 0), (0, 100)], [(2, 1, 8), (1, 3, 8)])
    assert unequal.shape is SectionType.ANGLE
    assert unequal.legs_equal is False and not unequal.symmetric_about_diagonal
    assert unequal.dimensions["h"] > unequal.dimensions["b"]
    thick = detect([(0, 0), (80, 0), (0, 80)], [(2, 1, 8), (1, 3, 12)])
    assert thick.shape is SectionType.ANGLE and thick.legs_equal is False
    assert "t" not in thick.dimensions


def test_angle_in_any_of_its_four_positions() -> None:
    for corner, a, b in (((0, 0), (80, 0), (0, 80)), ((80, 80), (0, 80), (80, 0))):
        d = detect([corner, a, b], [(2, 1, 8), (1, 3, 8)])
        assert d.shape is SectionType.ANGLE and d.legs_equal is True


def test_rectangular_hollow_section() -> None:
    d = detect(
        [(0, 0), (100, 0), (100, 50), (0, 50)],
        [(1, 2, 4), (2, 3, 4), (3, 4, 4), (4, 1, 4)],
    )
    assert d.shape is SectionType.RHS
    assert d.symmetric_about_y and d.symmetric_about_z
    assert d.dimensions["t"] == 4
    assert d.dimensions["b"] == pytest.approx(104)  # the vertical walls add t each side
    assert d.dimensions["h"] == pytest.approx(54)
    assert set(d.plate_roles) == {INTERNAL}


def test_rhs_with_walls_of_different_thickness() -> None:
    d = detect(
        [(0, 0), (100, 0), (100, 50), (0, 50)],
        [(1, 2, 4), (2, 3, 4), (3, 4, 6), (4, 1, 4)],
    )
    assert d.shape is SectionType.RHS
    assert "t" not in d.dimensions
    assert not d.symmetric_about_y  # the top wall is thicker
    assert d.symmetric_about_z


# --- what is not an Annex B shape --------------------------------------------------------------


def test_a_rotated_rhs_is_none_with_a_reason() -> None:
    angle = math.radians(30)
    corners = [(0, 0), (100, 0), (100, 50), (0, 50)]
    rotated = [
        (x * math.cos(angle) - y * math.sin(angle), x * math.sin(angle) + y * math.cos(angle))
        for x, y in corners
    ]
    d = detect(rotated, [(1, 2, 4), (2, 3, 4), (3, 4, 4), (4, 1, 4)])
    assert d.shape is None
    assert d.reason is not None and "neither horizontal nor vertical" in d.reason
    assert d.description == "not one of the Annex B shapes"
    assert d.notes[0] == d.reason


def test_a_z_section_is_none() -> None:
    d = detect([(0, 0), (0, 200), (60, 0), (-60, 200)], [(3, 1, 10), (1, 2, 6), (2, 4, 10)])
    assert d.shape is None and d.reason is not None and "Z-section" in d.reason


def test_a_cross_a_lipped_channel_and_a_single_plate_are_none() -> None:
    cross = detect(
        [(0, 0), (50, 0), (-50, 0), (0, 50), (0, -50)],
        [(1, 2, 5), (1, 3, 5), (1, 4, 5), (1, 5, 5)],
    )
    assert cross.shape is None and cross.reason
    lipped = detect(
        [(0, 0), (0, 100), (50, 0), (50, 20), (50, 100), (50, 80)],
        [(1, 2, 4), (1, 3, 4), (3, 4, 4), (2, 5, 4), (5, 6, 4)],
    )
    assert lipped.shape is None and lipped.reason
    plate = detect([(0, 0), (100, 0)], [(1, 2, 5)])
    assert plate.shape is None and plate.reason and "single flat plate" in plate.reason
    assert plate.plate_roles == ("free",)


def test_two_separate_pieces_are_none() -> None:
    d = detect(
        [(0, 0), (50, 0), (0, 100), (50, 100)],
        [(1, 2, 5), (3, 4, 5)],
    )
    assert d.shape is None and d.reason is not None and "2 separate pieces" in d.reason


def test_a_closed_loop_with_a_plate_running_on_is_none() -> None:
    d = detect(
        [(0, 0), (50, 0), (100, 0), (100, 50), (0, 50)],
        [(1, 2, 4), (2, 3, 6), (3, 4, 4), (4, 5, 4), (5, 1, 4)],
    )
    assert d.shape is None and d.reason is not None


def test_symmetry_is_still_reported_for_a_shape_that_is_none() -> None:
    d = detect(
        [(0, 0), (50, 0), (-50, 0), (0, 50), (0, -50)],
        [(1, 2, 5), (1, 3, 5), (1, 4, 5), (1, 5, 5)],
    )
    assert d.shape is None
    assert d.symmetric_about_y and d.symmetric_about_z


# --- tolerance, nodes at one point, a bad table ---------------------------------------------------


def test_noise_inside_the_tolerance_does_not_change_the_answer() -> None:
    d = detect(
        [(0, 0), (0.0001, 200), (-50, 0.0002), (50, 0), (-50, 200.0001), (50, 200)],
        [(1, 2, 6), (3, 1, 10), (1, 4, 10), (5, 2, 10.00001), (2, 6, 10)],
    )
    assert d.shape is SectionType.I_SECTION
    assert d.symmetric_about_y and d.symmetric_about_z
    assert d.tolerance == pytest.approx(0.21, rel=0.05)


def test_two_nodes_at_the_same_point_are_one_node() -> None:
    d = detect(
        [(0, 0), (0, 200), (-50, 0), (50, 0), (-50, 200), (50, 200), (0, 0)],
        [(1, 2, 6), (3, 1, 10), (7, 4, 10), (5, 2, 10), (2, 6, 10)],
    )
    assert d.shape is SectionType.I_SECTION


def test_a_table_that_cannot_be_drawn_is_refused() -> None:
    with pytest.raises(InvalidSectionError):
        detect_custom_section([CustomNode(1, 0, 0)], [CustomLink(1, 2, 5)])
    with pytest.raises(InvalidSectionError):
        detect([(0, 0), (1, 0)], [(1, 2, 0)])
