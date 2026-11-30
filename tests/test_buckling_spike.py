"""Spike of plan.md 4g: does pyCUFSM reproduce the prototype values of the finite strip method?

E 200 000 N/mm2, nu 0.3, centreline models, six strips per plate unless stated. The load factor
under a 1 N/mm2 stress pattern is the critical stress itself.
"""

from __future__ import annotations

import itertools
import math

import numpy as np
import pytest

from stainless_csm.buckling.solver import (
    SolverError,
    StripSection,
    solve_signature,
)

# pyCUFSM 0.2.0 triggers NumPy's one-element-array deprecation thousands of times per run.
pytestmark = pytest.mark.filterwarnings(
    "ignore:Conversion of an array with ndim > 0 to a scalar:DeprecationWarning"
)

E = 200_000.0
NU = 0.3


# ----- section builders (test fixtures; the engine's strip_model.py comes after the spike) -----


def _chain(points: list[tuple[float, float]], strips: int) -> list[tuple[float, float]]:
    """Points of a polyline, each plate divided into the same number of strips."""
    out: list[tuple[float, float]] = []
    for (x0, y0), (x1, y1) in itertools.pairwise(points):
        for k in range(strips):
            f = k / strips
            out.append((x0 + (x1 - x0) * f, y0 + (y1 - y0) * f))
    out.append(points[-1])
    return out


def _i_section(
    h: float, b: float, tw: float, tf: float, *, strips: int = 6, bending: bool = False
) -> StripSection:
    """Doubly symmetric I-section on its centrelines; stress 1 at the extreme fibre in bending."""
    yf = (h - tf) / 2.0
    nodes = _chain([(0.0, -yf), (0.0, yf)], strips)
    elements = [(i, i + 1, tw) for i in range(strips)]
    bottom, top = 0, strips
    for y, junction in ((-yf, bottom), (yf, top)):
        ids: list[int] = []
        for k in range(strips + 1):
            if k == strips // 2:
                ids.append(junction)
            else:
                nodes.append((-b / 2.0 + b * k / strips, y))
                ids.append(len(nodes) - 1)
        elements += [(i, j, tf) for i, j in itertools.pairwise(ids)]
    stress = [(y / (h / 2.0) if bending else 1.0) for _, y in nodes]
    return StripSection(tuple(nodes), tuple(elements), tuple(stress))


def _lipped_channel(h: float, b: float, c: float, t: float, *, strips: int = 6) -> StripSection:
    path = [(b, -h / 2 + c), (b, -h / 2), (0.0, -h / 2), (0.0, h / 2), (b, h / 2), (b, h / 2 - c)]
    nodes = _chain(path, strips)
    elements = tuple((i, i + 1, t) for i in range(len(nodes) - 1))
    return StripSection(tuple(nodes), elements, tuple(1.0 for _ in nodes))


def _square_tube(side: float, t: float, *, strips: int = 6) -> StripSection:
    corners = [(0.0, 0.0), (side, 0.0), (side, side), (0.0, side), (0.0, 0.0)]
    nodes = _chain(corners, strips)[:-1]
    n = len(nodes)
    elements = tuple((i, (i + 1) % n, t) for i in range(n))
    return StripSection(tuple(nodes), elements, tuple(1.0 for _ in nodes))


def _outstand(b: float, t: float, *, strips: int = 6) -> StripSection:
    nodes = _chain([(0.0, 0.0), (b, 0.0)], strips)
    elements = tuple((i, i + 1, t) for i in range(strips))
    return StripSection(tuple(nodes), elements, tuple(1.0 for _ in nodes), held=(0,))


def _lambda_min(section: StripSection, lo: float, hi: float) -> tuple[float, float]:
    """Minimum of the signature curve on [lo, hi] by golden-section search (length, stress)."""
    inv = (math.sqrt(5.0) - 1.0) / 2.0

    def f(length: float) -> float:
        return float(solve_signature(section, E, NU, [length], classify=False).load_factors[0])

    a, b = lo, hi
    c, d = b - inv * (b - a), a + inv * (b - a)
    fc, fd = f(c), f(d)
    while b - a > 0.05:
        if fc < fd:
            b, d, fd = d, c, fc
            c = b - inv * (b - a)
            fc = f(c)
        else:
            a, c, fc = c, d, fd
            d = a + inv * (b - a)
            fd = f(d)
    x = (a + b) / 2.0
    return x, f(x)


def _k(stress: float, b: float, t: float) -> float:
    return stress * b**2 * 12.0 * (1.0 - NU**2) / (math.pi**2 * E * t**2)


# ----- plates -----


def test_internal_plate_k_is_four() -> None:
    stress = solve_signature(_square_tube(100.0, 1.0), E, NU, [100.0], classify=False)
    assert _k(stress.load_factors[0], 100.0, 1.0) == pytest.approx(4.0, rel=0.005)


@pytest.mark.parametrize("length", [500.0, 2000.0, 10000.0])
def test_outstand_k(length: float) -> None:
    result = solve_signature(_outstand(100.0, 1.0), E, NU, [length], classify=False)
    expected = 0.425 + (100.0 / length) ** 2
    assert _k(result.load_factors[0], 100.0, 1.0) == pytest.approx(expected, rel=0.01)


# ----- I-section -----


def test_i_section_compression_first_minimum() -> None:
    length, stress = _lambda_min(_i_section(300, 200, 4, 6), 150.0, 350.0)
    assert stress == pytest.approx(209.2, rel=0.01)
    assert length == pytest.approx(231.0, rel=0.03)


def test_i_section_major_axis_bending_first_minimum() -> None:
    length, stress = _lambda_min(_i_section(300, 200, 4, 6, bending=True), 250.0, 500.0)
    assert stress == pytest.approx(388.3, rel=0.01)
    assert length == pytest.approx(367.0, rel=0.03)


def test_stocky_i_section_compression_minimum() -> None:
    length, stress = _lambda_min(_i_section(200, 200, 9, 15), 300.0, 500.0)
    assert stress == pytest.approx(2087.0, rel=0.01)
    assert length == pytest.approx(405.0, rel=0.03)


def test_long_half_wavelength_is_minor_axis_euler_stress() -> None:
    section = _i_section(300, 200, 4, 6)
    area = 0.0
    inertia = 0.0  # about the minor (vertical) axis, centroid on x = 0
    for i, j, t in section.elements:
        (x0, y0), (x1, y1) = section.nodes[i], section.nodes[j]
        length = math.hypot(x1 - x0, y1 - y0)
        area += t * length
        inertia += t * length * (((x0 + x1) / 2.0) ** 2 + (x1 - x0) ** 2 / 12.0)
    long = 10_000.0
    euler = math.pi**2 * E * inertia / (area * long**2)
    result = solve_signature(section, E, NU, [long], classify=False)
    assert result.load_factors[0] == pytest.approx(euler, rel=0.01)


# ----- lipped channel (CUFSM's classic check) -----


def test_lipped_channel_minima() -> None:
    section = _lipped_channel(200, 75, 20, 1.5)
    local = _lambda_min(section, 100.0, 250.0)
    distortional = _lambda_min(section, 500.0, 1300.0)
    assert local[1] == pytest.approx(56.9, rel=0.01)
    assert local[0] == pytest.approx(155.0, rel=0.05)
    assert distortional[1] == pytest.approx(141.4, rel=0.01)
    assert distortional[0] == pytest.approx(810.0, rel=0.05)


def test_six_and_twelve_strips_agree() -> None:
    for six, twelve, lo, hi in (
        (_i_section(300, 200, 4, 6), _i_section(300, 200, 4, 6, strips=12), 150.0, 350.0),
        (_lipped_channel(200, 75, 20, 1.5), _lipped_channel(200, 75, 20, 1.5, strips=12), 100, 250),
    ):
        assert _lambda_min(six, lo, hi)[1] == pytest.approx(
            _lambda_min(twelve, lo, hi)[1], rel=0.005
        )


# ----- shapes and classification -----


def test_shape_has_one_row_per_node_and_largest_entry_one() -> None:
    section = _i_section(300, 200, 4, 6)
    result = solve_signature(section, E, NU, [231.0], classify=False)
    assert result.shapes.shape == (1, len(section.nodes), 4)
    assert np.abs(result.shapes).max() == pytest.approx(1.0)


def test_channel_shares_sum_to_one() -> None:
    result = solve_signature(_lipped_channel(200, 75, 20, 1.5), E, NU, [155.0, 810.0])
    assert result.shares is not None
    assert result.shares.sum(axis=1) == pytest.approx([1.0, 1.0])
    # Local buckling at the first minimum, mostly distortional/global at the second.
    assert int(np.argmax(result.shares[0])) == 2


def test_i_section_cannot_be_classified_by_pycufsm() -> None:
    """Recorded failure of the spike: pyCUFSM 0.2.0 cFSM breaks on a three-strip junction.

    If this test starts to fail, pyCUFSM was fixed: run the spike again (docs/pycufsm-spike.md).
    """
    with pytest.raises(SolverError):
        solve_signature(_i_section(300, 200, 4, 6), E, NU, [231.0])
