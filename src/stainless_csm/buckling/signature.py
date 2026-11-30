"""Signature curve of a section template and sigma_cr,cs from it (EN 1993-1-4:2025, B.5.2(2)).

B.5.2(2) allows the elastic critical stress of the full cross-section to come from a numerical
method. This module runs the finite strip method (through ``solver.py`` only) on the strip model of
a template and reads sigma_cr,cs off the signature curve: the critical stress against the
half-wavelength of the buckled shape.

The sigma_cr,cs rule
--------------------
sigma_cr,cs is the first minimum of the curve that is at local scale: a half-wavelength of at most
``LOCAL_SCALE_MULTIPLE`` (3) times the largest plate width in the section. A plate width is the
centreline length of a plate (an I-section or T-section flange is two outstands). The multiple is
chosen from the sections of the spike (docs/pycufsm-spike.md):

- local minima fall at 0.5 to 2.2 times the largest plate: I-section 0.77 (compression) and 1.28
  (major-axis bending), stocky I-section 2.15, lipped channel 0.78, square tube 1.0, T-section 2.19;
- the distortional minimum of the lipped channel, the one minimum known to be a different mode, is
  at 4.05 times its largest plate, with the global mode beyond it;
- 3 is the geometric mean of 2.2 and 4.05 (2.98), so it sits in the middle of that gap.

A minimum beyond that is labelled "distortional or global scale" and is not used. If no minimum is
at local scale (a stocky section whose curve falls from local into global buckling without a
minimum, an angle where leg buckling and torsion are one mode) there is no value, and the result
says why. No other rule is invented.

No mode split is available: pyCUFSM's constrained finite strip (G, D, L, O) fails on the template
sections (docs/pycufsm-spike.md), so a minimum is classified by its half-wavelength only.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from functools import lru_cache

import numpy as np

from stainless_csm.buckling.solver import SOLVER_NAME, solve_signature, solver_version
from stainless_csm.buckling.strip_model import LoadCase, StripModel, build_strip_model
from stainless_csm.core import units
from stainless_csm.core.enums import SectionType
from stainless_csm.core.errors import InvalidMaterialError
from stainless_csm.core.latex import tex
from stainless_csm.core.trace import CalcStep, CalcTrace, code
from stainless_csm.sections.templates import Template

CLAUSE = "B.5.2(2)"

# Fixed numerical settings, shown in the working; not inputs.
N_LENGTHS = 80
SHORTEST_OVER_NARROWEST_PLATE = 0.2
LONGEST_OVER_LARGER_DIMENSION = 50.0
# A minimum is local scale when its half-wavelength is at most this multiple of the largest plate.
LOCAL_SCALE_MULTIPLE = 3.0
# Golden-section refinement stops when the bracket is this fraction of the half-wavelength.
_REFINE_TOLERANCE = 5.0e-4

RULE_FIRST_LOCAL_SCALE_MINIMUM = (
    "first minimum of the signature curve at local scale "
    f"(half-wavelength at most {LOCAL_SCALE_MULTIPLE:g} times the largest plate width)"
)
NO_MODE_SPLIT_NOTE = (
    "No split into global, distortional, local and other modes is available: the constrained "
    "finite strip method of the solver does not run on these sections, so a minimum is told "
    "apart by its half-wavelength only. The finite strip analysis is a numerical method that "
    f"{CLAUSE} of EN 1993-1-4:2025 allows, not a formula of the standard."
)


class WavelengthScale(Enum):
    """Scale of a minimum, from its half-wavelength alone (no mode split)."""

    LOCAL = "local scale"
    LONG = "distortional or global scale"


@dataclass(frozen=True, slots=True)
class CurveMinimum:
    """One minimum of the signature curve."""

    half_wavelength: float  # mm
    critical_stress: float  # N/mm2
    scale: WavelengthScale
    over_widest_plate: float  # half-wavelength / largest plate width


@dataclass(frozen=True, slots=True)
class BucklingResult:
    """Signature curve of a template and the sigma_cr,cs that follows from it.

    `nodes` are the centreline nodes (x, y) in mm. `half_wavelengths` (mm) and `critical_stresses`
    (N/mm2) are the curve, one value of each per half-wavelength. `sigma_cr_cs` is None when no
    minimum is at local scale; `no_value_reason` then says why and `rule` is None.
    """

    section_type: SectionType
    load_case: LoadCase
    young: float
    poisson: float
    nodes: tuple[tuple[float, float], ...]
    plate_widths: tuple[float, ...]
    half_wavelengths: tuple[float, ...]
    critical_stresses: tuple[float, ...]
    minima: tuple[CurveMinimum, ...]
    local_scale_limit: float  # mm
    sigma_cr_cs: float | None
    half_wavelength_cs: float | None
    rule: str | None
    no_value_reason: str | None
    notes: tuple[str, ...]
    trace: CalcTrace
    solver: str
    solver_version: str


def half_wavelengths_for(model: StripModel) -> np.ndarray:
    """80 half-wavelengths, log-spaced from 0.2 x the narrowest plate to 50 x the larger of the
    overall height and width."""
    low = SHORTEST_OVER_NARROWEST_PLATE * model.narrowest_plate
    high = LONGEST_OVER_LARGER_DIMENSION * max(model.height, model.width)
    return np.geomspace(low, high, N_LENGTHS)


def _stress_at(model: StripModel, young: float, poisson: float, length: float) -> float:
    result = solve_signature(model.section, young, poisson, [length], classify=False)
    return float(result.load_factors[0])


def _refine(
    model: StripModel, young: float, poisson: float, low: float, high: float
) -> tuple[float, float]:
    """Golden-section search for the minimum of the curve between two half-wavelengths."""
    inv = (math.sqrt(5.0) - 1.0) / 2.0
    a, b = low, high
    c, d = b - inv * (b - a), a + inv * (b - a)
    fc, fd = _stress_at(model, young, poisson, c), _stress_at(model, young, poisson, d)
    while b - a > _REFINE_TOLERANCE * (a + b) / 2.0:
        if fc < fd:
            b, d, fd = d, c, fc
            c = b - inv * (b - a)
            fc = _stress_at(model, young, poisson, c)
        else:
            a, c, fc = c, d, fd
            d = a + inv * (b - a)
            fd = _stress_at(model, young, poisson, d)
    return (c, fc) if fc < fd else (d, fd)


def _minima(
    model: StripModel,
    young: float,
    poisson: float,
    lengths: np.ndarray,
    stresses: np.ndarray,
    local_limit: float,
) -> tuple[CurveMinimum, ...]:
    """Interior minima of the curve, each refined, in order of half-wavelength."""
    found: list[CurveMinimum] = []
    widest = model.widest_plate
    for i in range(1, len(lengths) - 1):
        if stresses[i] < stresses[i - 1] and stresses[i] <= stresses[i + 1]:
            length, stress = _refine(model, young, poisson, lengths[i - 1], lengths[i + 1])
            if stress > stresses[i]:  # the grid point is lower than the search found
                length, stress = float(lengths[i]), float(stresses[i])
            scale = WavelengthScale.LOCAL if length <= local_limit else WavelengthScale.LONG
            found.append(CurveMinimum(float(length), float(stress), scale, float(length) / widest))
    return tuple(found)


def _no_value_reason(model: StripModel, minima: tuple[CurveMinimum, ...], limit: float) -> str:
    if minima:
        shortest = minima[0]
        return (
            f"The signature curve has no minimum at local scale (at most {limit:.0f} mm, "
            f"{LOCAL_SCALE_MULTIPLE:g} times the largest plate, {model.widest_plate:.0f} mm): its "
            f"first minimum is at {shortest.half_wavelength:.0f} mm, which is distortional or "
            "global scale. Use the plate route (B.9) or enter a sigma_cr,cs."
        )
    extra = (
        " An angle is the usual case: the leg buckles together with torsion of the section, "
        "so the curve has no local minimum."
        if model.section_type is SectionType.ANGLE
        else " A stocky section is the usual case: local buckling runs into global buckling "
        "without a minimum between them."
    )
    return (
        "The signature curve has no minimum: it falls from short to long half-wavelengths "
        f"without turning.{extra} Use the plate route (B.9) or enter a sigma_cr,cs."
    )


def _trace(
    model: StripModel, young: float, poisson: float, chosen: CurveMinimum, version: str
) -> CalcTrace:
    length, sigma = chosen.half_wavelength, chosen.critical_stress
    source = code(f"{CLAUSE}, finite strip method ({SOLVER_NAME} {version})")
    return CalcTrace(
        [
            CalcStep(
                "ℓ_cr,cs",
                "half-wavelength of the first local-scale minimum of the signature curve",
                CLAUSE,
                "minimum of σ_cr(ℓ)",
                f"{length:.1f} mm",
                length,
                units.LENGTH,
                tex(r"\ell_{cr,cs} = <v>" + r"\,\mathrm{mm}", v=length),
                source,
            ),
            CalcStep(
                "σ_cr,cs",
                "elastic critical stress of the full cross-section from a finite strip analysis "
                f"({SOLVER_NAME} {version}; E = {young:g}, ν = {poisson:g}; "
                f"{model.load_case.value}; six strips per plate; "
                f"minimum at ℓ = {length:.1f} mm)",
                CLAUSE,
                "σ_cr(ℓ) at the minimum",
                f"{sigma:.1f} N/mm²",
                sigma,
                units.STRESS,
                tex(
                    r"\sigma_{cr,cs} = \sigma_{cr}(\ell = <l>\,\mathrm{mm}) = <v>"
                    r"\,\mathrm{N/mm^2}",
                    l=length,
                    v=sigma,
                ),
                source,
            ),
        ]
    )


def _analyse(model: StripModel, young: float, poisson: float) -> BucklingResult:
    version = solver_version()
    lengths = half_wavelengths_for(model)
    curve = solve_signature(model.section, young, poisson, lengths, classify=False)
    stresses = curve.load_factors
    limit = LOCAL_SCALE_MULTIPLE * model.widest_plate
    minima = _minima(model, young, poisson, lengths, stresses, limit)
    chosen = next((m for m in minima if m.scale is WavelengthScale.LOCAL), None)
    notes = [
        NO_MODE_SPLIT_NOTE,
        "The model is the plate centrelines with sharp corners and simply supported ends; root "
        "radii, weld legs, corner radii and the flat widths c of 8.2.2(5) do not enter it.",
    ]
    reason = None
    trace = CalcTrace()
    if chosen is None:
        reason = _no_value_reason(model, minima, limit)
        notes.append(reason)
    else:
        trace = _trace(model, young, poisson, chosen, version)
        later = [m for m in minima if m is not chosen]
        if later:
            notes.append(
                "Other minima of the curve, not used: "
                + "; ".join(
                    f"{m.half_wavelength:.0f} mm ({m.critical_stress:.1f} N/mm², {m.scale.value})"
                    for m in later
                )
                + "."
            )
    return BucklingResult(
        section_type=model.section_type,
        load_case=model.load_case,
        young=young,
        poisson=poisson,
        nodes=model.section.nodes,
        plate_widths=model.plate_widths,
        half_wavelengths=tuple(float(x) for x in lengths),
        critical_stresses=tuple(float(x) for x in stresses),
        minima=minima,
        local_scale_limit=limit,
        sigma_cr_cs=None if chosen is None else chosen.critical_stress,
        half_wavelength_cs=None if chosen is None else chosen.half_wavelength,
        rule=None if chosen is None else RULE_FIRST_LOCAL_SCALE_MINIMUM,
        no_value_reason=reason,
        notes=tuple(notes),
        trace=trace,
        solver=SOLVER_NAME,
        solver_version=version,
    )


# The key is the strip model (a frozen dataclass of tuples) with E and nu, so two templates that
# give the same model share a result and a dimension that does not enter the model does not matter.
@lru_cache(maxsize=64)
def _cached(model: StripModel, young: float, poisson: float) -> BucklingResult:
    return _analyse(model, young, poisson)


def run_buckling(
    template: Template,
    young: float,
    poisson: float,
    case: LoadCase = LoadCase.COMPRESSION,
) -> BucklingResult:
    """Finite strip signature curve of a template and sigma_cr,cs by the rule above (B.5.2(2)).

    A run takes about one second; the result is cached. Raises NotApplicableError for a circular
    hollow section (B.11) or a bending axis that is not one of symmetry (B.6.3.3), and
    InvalidSectionError for dimensions that cannot make the shape.
    """
    if not math.isfinite(young) or young <= 0:
        raise InvalidMaterialError(f"Young's modulus must be a positive number, got {young!r}.")
    if not math.isfinite(poisson) or not 0 <= poisson < 0.5:
        raise InvalidMaterialError(f"Poisson's ratio must be between 0 and 0.5, got {poisson!r}.")
    model = build_strip_model(template, case)
    return _cached(model, float(young), float(poisson))


def clear_cache() -> None:
    """Forget cached results (tests)."""
    _cached.cache_clear()


def cache_info() -> tuple[int, int]:
    """(hits, misses) of the result cache."""
    info = _cached.cache_info()
    return info.hits, info.misses
