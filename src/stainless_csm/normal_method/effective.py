"""Effective cross-section properties, EN 1993-1-4:2025, 8.2.2(5) with Formulas (8.1) to (8.5).

``effective_geometry`` removes the ineffective strips of every compressed plate of a
:class:`~stainless_csm.normal_method.plates.Geometry`, for compression (psi = 1 on every plate) or
for bending (the stress ratio of each plate is iterated on the effective section; the weaker
bending sense is kept). The properties are the gross area and second moments of the geometry minus
the strips.
"""

from dataclasses import dataclass
from typing import Literal

from stainless_csm.core import units
from stainless_csm.core.errors import InvalidSectionError
from stainless_csm.core.trace import CalcStep, code
from stainless_csm.normal_method.classification import step
from stainless_csm.normal_method.plates import (
    CONVERGENCE,
    ELASTIC_MODULUS,
    LABEL,
    POISSON,
    SCI,
    Action,
    Geometry,
    Solved,
    effective_props,
    epsilon,
    solve_bending,
    solve_compression,
)


@dataclass(frozen=True)
class PlateEffective:
    """Effective width result of one plate (8.2.2(5))."""

    name: str
    kind: Literal["internal", "outstand"]
    c: float
    t: float
    psi: float | None  # None: the plate has no compressed part
    k_sigma: float | None
    lambda_p: float | None
    rho: float
    rho_other_fabrication: float
    removed_width: float


@dataclass(frozen=True)
class EffectiveSection:
    """Effective properties for one action (8.2.2). Resistances use them only for Class 4."""

    designation: str
    grade: str
    action: Action
    welded: bool
    fy: float
    epsilon: float
    area_gross: float
    area_eff: float
    w_el: float | None  # gross elastic modulus of the axis (bending only)
    w_eff: float | None  # bending only
    e_n_major: float | None  # compression only: shift of the centroid along the section depth
    e_n_minor: float | None  # compression only: shift along the width
    iterations: int
    converged: bool
    plates: tuple[PlateEffective, ...]
    trace: tuple[CalcStep, ...]
    notes: tuple[str, ...]
    label: str = LABEL


def plate_results(geom: Geometry, solved: Solved) -> tuple[PlateEffective, ...]:
    return tuple(
        PlateEffective(
            p.name,
            p.kind,
            p.c,
            p.t,
            o.psi,
            o.k_sigma,
            o.lambda_p,
            o.rho,
            o.rho_other,
            o.strip.width if o.strip else 0.0,
        )
        for p, o in zip(geom.plates, solved.outcomes, strict=True)
    )


def effective_geometry(
    geom: Geometry,
    grade_designation: str,
    f_y: float,
    fy_steps: list[CalcStep],
    fy_notes: list[str],
    *,
    action: Action = "compression",
    welded: bool = False,
) -> EffectiveSection:
    """Effective properties of the section for one action, 8.2.2(5), whatever its class.

    Compression: psi = 1 on every plate, A_eff and the neutral-axis shifts e_N. Bending: the
    stress ratio is iterated on the effective section, W_eff of the weaker bending sense.
    """
    if geom.shape == "angle":
        raise InvalidSectionError(
            "The effective properties of an unequal angle are about its principal axes, which "
            "this module does not iterate."
        )
    eps = epsilon(f_y)
    notes = list(fy_notes)
    trace: list[CalcStep] = [
        *fy_steps,
        step(
            "epsilon",
            "Material parameter",
            "5.1.5(3)",
            "sqrt(235 / f_y)",
            f"sqrt(235 / {f_y:g})",
            eps,
            units.DIMENSIONLESS,
            code("5.1.5(3), Formula (5.2)"),
        ),
    ]
    notes.extend(geom.flat_notes)
    notes.append(
        f"E = {ELASTIC_MODULUS:g} N/mm2 and nu = {POISSON:g} (5.1.5(1)); lambda_p from (8.5) "
        "(27,7 already contains them)."
    )
    other = not welded
    axis_label: str | None
    w_el: float | None
    w_eff: float | None
    e_major: float | None
    e_minor: float | None
    if action == "compression":
        solved = solve_compression(geom, eps, welded)
        alt = solve_compression(geom, eps, other)
        axis_major = geom.major
        axis_minor = geom.minor
        z_minor = effective_props(geom, axis_minor, list(solved.strips))[1]
        e_major = solved.z_eff - axis_major.z_c
        e_minor = z_minor - axis_minor.z_c
        w_el = w_eff = None
        alt_text = f"A_eff = {alt.area_eff:.6g} mm2"
        axis_label = None
        if geom.shape == "equal_angle":
            e_minor = e_major
    else:
        axis_label = "major" if action == "bending_major" else "minor"
        axis = geom.major if (axis_label == "major" or geom.shape == "equal_angle") else geom.minor
        solved = solve_bending(geom, axis, eps, welded)
        alt = solve_bending(geom, axis, eps, other)
        w_el, w_eff = axis.w_el, solved.w_eff
        e_major = e_minor = None
        alt_text = f"W_eff = {alt.w_eff:.6g} mm3"
        if geom.shape == "equal_angle" and axis_label == "minor":
            notes.append(
                "Equal angle: both axes are the axis parallel to a leg; the major result is used."
            )
        notes.append(
            f"Bending: {solved.iterations} pass(es) on the weaker sense, neutral axis "
            f"{'converged' if solved.converged else 'DID NOT converge'} "
            f"(tolerance {CONVERGENCE:g} of depth); "
            f"alternative fabrication needed {alt.iterations} pass(es)."
        )
        if not solved.converged:
            notes.append("The iteration did not converge in 100 passes; the last pass is reported.")
    plates = plate_results(geom, solved)
    for p, po in zip(plates, plate_results(geom, alt), strict=True):
        if p.psi is None:
            continue
        if p.rho < 1.0 or po.rho < 1.0:
            notes.append(
                f"{p.name}: rho = {p.rho:.4f} (welded={welded}), "
                f"{po.rho:.4f} (welded={other}); psi = {p.psi:.3f}, lambda_p = {p.lambda_p:.4f}."
            )
    notes.append(f"With welded={other}: {alt_text} (welded={welded} used).")
    if geom.shape == "equal_angle":
        notes.append(
            "Angle effective legs: b-bar = h = A for each leg, the strip is removed from that "
            "length "
            "(corner overlap ignored); bending is about the axis parallel to a leg."
        )
    if any(o.clamped for o in solved.outcomes):
        notes.append(
            "psi outside the tabulated range of k_sigma was clamped to the range limit (k_sigma is "
            "then equal to or below the true value)."
        )
    leg = geom.angle_legs[0] if geom.angle_legs else 0.0
    sci_flagged = False
    for p in plates:
        if p.psi is None or p.k_sigma is None or p.lambda_p is None:
            continue
        sym = f"rho({p.name})"
        if not sci_flagged:
            sci_flagged = True
        trace.append(
            step(
                f"k_sigma({p.name})",
                f"Buckling factor, psi = {p.psi:.4f}",
                "8.2.2(5)",
                "SCI Table 5.3 (internal) / 5.4 (outstand)",
                f"psi = {p.psi:.4f}",
                p.k_sigma,
                units.DIMENSIONLESS,
                SCI,
            )
        )
        trace.append(
            step(
                f"lambda_p({p.name})",
                "Relative plate slenderness",
                "8.2.2(5), Formula (8.5)",
                "(b-bar / t) / (27,7 eps sqrt(k_sigma))",
                f"({p.c:.4g} / {p.t:.4g}) / (27,7 x {eps:.4f} x sqrt({p.k_sigma:.4f}))"
                if geom.shape != "equal_angle"
                else f"b-bar / t = {leg:g} / {p.t:.4g}, k_sigma = {p.k_sigma:.4f}",
                p.lambda_p,
                units.DIMENSIONLESS,
                code("8.2.2(5), Formula (8.5)"),
            )
        )
        formula = {
            (True, "internal"): "(8.1)",
            (True, "outstand"): "(8.2)",
            (False, "internal"): "(8.3)",
            (False, "outstand"): "(8.4)",
        }[(welded, p.kind)]
        trace.append(
            step(
                sym,
                f"Reduction factor, Formula {formula}",
                f"8.2.2(5), Formula {formula}",
                f"rho from Formula {formula}",
                f"lambda_p = {p.lambda_p:.4f}",
                p.rho,
                units.DIMENSIONLESS,
                code(f"8.2.2(5), Formula {formula}"),
            )
        )
    trace.append(
        step(
            "A",
            geom.area_label,
            geom.area_clause,
            "printed value" if geom.area_clause == "input" else "from the section properties",
            f"{geom.area:.6g}",
            geom.area,
            "mm2",
            geom.area_source,
        )
    )
    trace.append(
        step(
            "A_eff",
            "Effective area: gross minus ineffective strips",
            "8.2.2(2)",
            "A - sum(ineffective widths x t)",
            f"{geom.area:.6g} - {geom.area - solved.area_eff:.6g}",
            solved.area_eff,
            "mm2",
        )
    )
    if w_eff is not None:
        trace.append(
            step(
                "W_eff",
                f"Effective elastic modulus, {axis_label} axis (weaker sense)",
                "8.2.2(2)",
                "I_eff / max distance to an extreme fibre",
                f"{solved.i_eff:.6g} / {solved.i_eff / w_eff:.6g}",
                w_eff,
                "mm3",
            )
        )
    return EffectiveSection(
        geom.designation,
        grade_designation,
        action,
        welded,
        f_y,
        eps,
        geom.area,
        solved.area_eff,
        w_el,
        w_eff,
        e_major,
        e_minor,
        solved.iterations,
        solved.converged,
        plates,
        tuple(trace),
        tuple(notes),
    )
