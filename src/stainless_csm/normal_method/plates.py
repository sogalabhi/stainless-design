"""Plate model of the normal method (EN 1993-1-4:2025, 7.5 and 8.2.2): factors and effective widths.

This is the geometry-driven part of the classification and effective-section rules: the buckling
factors k_sigma, the reduction factors rho of Formulas (8.1) to (8.4), the material parameter
epsilon, the plates of a section (a :class:`Geometry`) and the iteration that removes the
ineffective strips. Nothing here knows where a section comes from: the section templates of the CSM
engine (``normal_method.templates``) and the catalogue sections of the comparison study
(``comparison.en_normal``) both build a :class:`Geometry`.

Units: N, mm, N/mm2.

EN 1993-1-5 is NOT available. The buckling factor k_sigma and the position of the ineffective
widths (stress ratio psi, Tables 4.1 and 4.2) are taken from the SCI Design Manual for Structural
Stainless Steel, 4th edition, Tables 5.3 (internal) and 5.4 (outstand), which reproduce
EN 1993-1-5:2006 Tables 4.1 and 4.2. The 2024 edition of EN 1993-1-5 (6.4.1) has not been checked.
This is flagged in the ``source`` of every k_sigma step.
"""

import math
from dataclasses import dataclass
from typing import Literal

from stainless_csm.core.errors import InvalidMaterialError
from stainless_csm.core.trace import Source, SourceKind

LABEL = "cross-section level; no member buckling"

ELASTIC_MODULUS = 200_000.0  # N/mm2, EN 1993-1-4:2025, 5.1.5(1)
POISSON = 0.3  # EN 1993-1-4:2025, 5.1.5(1)

Action = Literal["compression", "bending_major", "bending_minor"]

SCI_CITATION = (
    "SCI Design Manual, Tables 5.3/5.4 (= EN 1993-1-5:2006 Tables 4.1, 4.2); "
    "2024 edition not checked"
)
SCI = Source(SourceKind.TEXTBOOK, SCI_CITATION)
_TOL = 1e-9
SP6_AREA_SOURCE = Source(SourceKind.INPUT, "SP 6(1):1964 printed area")
_MAX_PASSES = 100
_DAMP_AFTER = 20
CONVERGENCE = 1e-6

# ---------------------------------------------------------------------------------------------
# Buckling factors (SCI manual Tables 5.3 and 5.4) and reduction factors (8.1) to (8.4)
# ---------------------------------------------------------------------------------------------


def k_sigma_internal(psi: float) -> float:
    """k_sigma of an internal element, SCI Table 5.3, for -3 <= psi <= 1."""
    if not -3.0 - _TOL <= psi <= 1.0 + _TOL:
        raise ValueError(f"psi must be between -3 and 1 for an internal element, got {psi!r}.")
    if psi >= 1.0 - _TOL:
        return 4.0
    if psi > _TOL:
        return 8.2 / (1.05 + psi)
    if abs(psi) <= _TOL:
        return 7.81
    if psi > -1.0 + _TOL:
        return 7.81 - 6.29 * psi + 9.78 * psi**2
    if psi >= -1.0 - _TOL:
        return 23.9
    return 5.98 * (1.0 - psi) ** 2


def k_sigma_outstand(psi: float, *, tip_compressed: bool) -> float:
    """k_sigma of an outstand element, SCI Table 5.4.

    ``tip_compressed`` True: the larger compressive stress sigma_1 is at the free edge and
    psi = sigma_2 / sigma_1 is the ratio at the supported edge (-3 <= psi <= 1): 0,43; 0,57; 0,85;
    0,57 - 0,21 psi + 0,07 psi^2. False: sigma_1 is at the supported edge and psi is the ratio at
    the free edge (-1 <= psi <= 1): 0,43; 0,578 / (psi + 0,34); 1,70; 1,7 - 5 psi + 17,1 psi^2;
    23,8.
    """
    low = -3.0 if tip_compressed else -1.0
    if not low - _TOL <= psi <= 1.0 + _TOL:
        raise ValueError(f"psi must be between {low:g} and 1 for this outstand case, got {psi!r}.")
    if tip_compressed:
        return 0.57 - 0.21 * psi + 0.07 * psi**2
    if psi >= 1.0 - _TOL:
        return 0.43
    if psi > _TOL:
        return 0.578 / (psi + 0.34)
    if abs(psi) <= _TOL:
        return 1.70
    if psi > -1.0 + _TOL:
        return 1.7 - 5.0 * psi + 17.1 * psi**2
    return 23.8


def rho_internal(lambda_p: float, psi: float, *, welded: bool) -> float:
    """rho of an internal compression element: Formula (8.1) (welded) or (8.3) (other sections)."""
    if welded:
        limit = 0.328 + math.sqrt(0.100 - 0.003 * psi)
        if lambda_p <= limit:
            return 1.0
        return min(1.0, (0.655 * lambda_p - 0.003 * (3.0 + psi)) / lambda_p**2)
    limit = 0.386 + math.sqrt(0.089 - 0.02 * psi)
    if lambda_p <= limit:
        return 1.0
    return min(1.0, (0.772 * lambda_p - 0.02 * (3.0 + psi)) / lambda_p**2)


def rho_outstand(lambda_p: float, *, welded: bool) -> float:
    """rho of an outstand compression element: Formula (8.2) (welded) or (8.4) (other sections)."""
    if welded:
        if lambda_p <= 0.639:
            return 1.0
        return min(1.0, (0.655 * lambda_p - 0.01) / lambda_p**2)
    if lambda_p <= 0.748:
        return 1.0
    return min(1.0, (lambda_p - 0.188) / lambda_p**2)


def epsilon(fy: float) -> float:
    """Material parameter, EN 1993-1-4:2025, 5.1.5(3), Formula (5.2): sqrt(235 / f_y)."""
    if not math.isfinite(fy) or fy <= 0:
        raise InvalidMaterialError(f"f_y must be a positive number, got {fy!r}.")
    return math.sqrt(235.0 / fy)


# ---------------------------------------------------------------------------------------------
# Geometry: plates and gross properties
# ---------------------------------------------------------------------------------------------

_Point = tuple[float, float]


@dataclass(frozen=True)
class Plate:
    """A flat plate. ``a`` is the root (outstand) or one end (internal); ``b`` the other end.

    ``c`` is the flat width of Tables 7.2 to 7.4; ``b_bar`` the width of Formula (8.5), which is
    also the distance a to b (so it equals c except for angles).
    """

    name: str
    group: str
    kind: Literal["internal", "outstand"]
    t: float
    c: float
    b_bar: float
    a: _Point
    b: _Point


@dataclass(frozen=True)
class Axis:
    z_from: Literal["x", "y"]  # which coordinate is the distance across the bending axis
    z_c: float
    z_lo: float
    z_hi: float
    inertia: float
    w_el: float


@dataclass(frozen=True)
class Geometry:
    """The plates and gross properties of one section, as the classification and the effective
    widths need them.

    ``shape`` is "I", "channel", "T", "equal_angle", "angle", "SHS" or "RHS" (the rules of Tables
    7.2 to 7.4 depend on it). ``angle_legs`` is (h, b, t) for an angle (Table 7.4). ``area`` and
    the second moments of the axes are the gross values the effective properties are taken from:
    the printed ones for a catalogue section, the computed ones for a template. ``area_label`` and
    ``area_source`` say which, for the working.
    """

    shape: str
    plates: tuple[Plate, ...]
    area: float
    major: Axis
    minor: Axis
    flat_notes: tuple[str, ...]
    designation: str = ""
    is_hollow: bool = False
    angle_legs: tuple[float, float, float] | None = None
    area_label: str = "Gross area (SP 6(1) printed)"
    area_clause: str = "input"
    area_source: Source = SP6_AREA_SOURCE


@dataclass(frozen=True)
class Strip:
    area: float
    x: float
    y: float
    width: float
    t: float
    vertical: bool


@dataclass(frozen=True)
class Outcome:
    psi: float | None
    k_sigma: float | None
    lambda_p: float | None
    rho: float
    rho_other: float
    strip: Strip | None
    clamped: bool


def _direction(p: _Point, q: _Point) -> _Point:
    dx, dy = q[0] - p[0], q[1] - p[1]
    length = math.hypot(dx, dy)
    return dx / length, dy / length


def outcome(plate: Plate, sigma_a: float, sigma_b: float, eps: float, welded: bool) -> Outcome:
    s_max = max(sigma_a, sigma_b)
    if s_max <= _TOL:
        return Outcome(None, None, None, 1.0, 1.0, None, False)
    length = plate.b_bar
    clamped = False
    if plate.kind == "internal":
        psi = min(sigma_a, sigma_b) / s_max
        psi_k = max(-3.0, psi)
        clamped = psi_k != psi
        k = k_sigma_internal(psi_k)
        lam = (plate.b_bar / plate.t) / (27.7 * eps * math.sqrt(k))
        rho = rho_internal(lam, psi_k, welded=welded)
        rho_other = rho_internal(lam, psi_k, welded=not welded)
        if rho >= 1.0 - 1e-12:
            return Outcome(psi, k, lam, 1.0, rho_other, None, clamped)
        b_c = length if psi >= 0 else length / (1.0 - psi)
        b_eff = rho * b_c
        be1 = (2.0 / (5.0 - psi_k) if psi_k >= 0 else 0.4) * b_eff
        start, end = (plate.a, plate.b) if sigma_a >= sigma_b else (plate.b, plate.a)
        distance = be1 + (b_c - b_eff) / 2
    else:
        tip_compressed = sigma_b >= sigma_a
        if tip_compressed:
            psi = sigma_a / sigma_b
            psi_k = max(-3.0, psi)
        else:
            psi = sigma_b / sigma_a
            psi_k = max(-1.0, psi)
        clamped = psi_k != psi
        k = k_sigma_outstand(psi_k, tip_compressed=tip_compressed)
        lam = (plate.b_bar / plate.t) / (27.7 * eps * math.sqrt(k))
        rho = rho_outstand(lam, welded=welded)
        rho_other = rho_outstand(lam, welded=not welded)
        if rho >= 1.0 - 1e-12:
            return Outcome(psi, k, lam, 1.0, rho_other, None, clamped)
        b_c = length if psi >= 0 else length / (1.0 - psi)
        b_eff = rho * b_c
        zone_start = length - b_c if tip_compressed else 0.0
        start, end = plate.a, plate.b
        distance = zone_start + b_eff + (b_c - b_eff) / 2
    ux, uy = _direction(start, end)
    removed = b_c - b_eff
    strip = Strip(
        removed * plate.t,
        start[0] + ux * distance,
        start[1] + uy * distance,
        removed,
        plate.t,
        abs(uy) > 0.5,
    )
    return Outcome(psi, k, lam, rho, rho_other, strip, clamped)


def effective_props(geom: Geometry, axis: Axis, strips: list[Strip]) -> tuple[float, float, float]:
    """A_eff, neutral axis position z_eff and I_eff (about it) from the printed gross A and I."""
    removed = sum(s.area for s in strips)
    z_strips = [(s.y if axis.z_from == "y" else s.x) for s in strips]
    area_eff = geom.area - removed
    z_eff = geom.area * axis.z_c - sum(s.area * z for s, z in zip(strips, z_strips, strict=True))
    z_eff /= area_eff
    inertia = axis.inertia + geom.area * (axis.z_c - z_eff) ** 2
    for s, z in zip(strips, z_strips, strict=True):
        along_z = s.vertical == (axis.z_from == "y")
        own = s.t * s.width**3 / 12 if along_z else s.width * s.t**3 / 12
        inertia -= own + s.area * (z - z_eff) ** 2
    return area_eff, z_eff, inertia


@dataclass(frozen=True)
class Solved:
    area_eff: float
    z_eff: float
    i_eff: float
    w_eff: float | None
    iterations: int
    converged: bool
    outcomes: tuple[Outcome, ...]
    strips: tuple[Strip, ...]


def solve_compression(geom: Geometry, eps: float, welded: bool) -> Solved:
    outcomes = tuple(outcome(p, 1.0, 1.0, eps, welded) for p in geom.plates)
    strips = [o.strip for o in outcomes if o.strip is not None]
    area_eff, z_eff, i_eff = effective_props(geom, geom.major, strips)
    return Solved(area_eff, z_eff, i_eff, None, 1, True, outcomes, tuple(strips))


def solve_bending(geom: Geometry, axis: Axis, eps: float, welded: bool) -> Solved:
    best: Solved | None = None
    depth = axis.z_hi - axis.z_lo
    for sense in (1.0, -1.0):
        z_na = axis.z_c
        converged = False
        solved: Solved | None = None
        for count in range(1, _MAX_PASSES + 1):
            outcomes = []
            for p in geom.plates:
                za = p.a[1] if axis.z_from == "y" else p.a[0]
                zb = p.b[1] if axis.z_from == "y" else p.b[0]
                outcomes.append(outcome(p, sense * (za - z_na), sense * (zb - z_na), eps, welded))
            strips = [o.strip for o in outcomes if o.strip is not None]
            area_eff, z_eff, i_eff = effective_props(geom, axis, strips)
            far = max(axis.z_hi - z_eff, z_eff - axis.z_lo)
            # The printed Z is rounded; an effective modulus never exceeds the gross one.
            w_pass = min(i_eff / far, axis.w_el)
            solved = Solved(
                area_eff, z_eff, i_eff, w_pass, count, False, tuple(outcomes), tuple(strips)
            )
            if abs(z_eff - z_na) <= CONVERGENCE * depth:
                converged = True
                break
            z_na = z_eff if count <= _DAMP_AFTER else 0.5 * (z_na + z_eff)
        assert solved is not None
        solved = Solved(
            solved.area_eff,
            solved.z_eff,
            solved.i_eff,
            solved.w_eff,
            solved.iterations,
            converged,
            solved.outcomes,
            solved.strips,
        )
        if best is None or (solved.w_eff or 0.0) < (best.w_eff or 0.0):
            best = solved
    assert best is not None
    return best
