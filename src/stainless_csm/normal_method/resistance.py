"""Resistances of the normal method, EN 1993-1-4:2025, 8.2.4, Formula (8.8): the bending moment.

M_c,Rd = M_Rk / gamma_M0 with M_Rk = W_pl f_y (Class 1 or 2), W_el f_y (Class 3) or W_eff f_y
(Class 4). The class comes from :mod:`~stainless_csm.normal_method.classification`, W_eff from
:mod:`~stainless_csm.normal_method.effective`. gamma_M0 is a typed input (8.1(1) NOTE recommends
1,10, the National Annex may differ): this module never supplies a value.
"""

import math
from dataclasses import dataclass
from typing import Literal

from stainless_csm.core import units
from stainless_csm.core.errors import InvalidMaterialError
from stainless_csm.core.trace import CalcStep, Source, SourceKind, code
from stainless_csm.normal_method.classification import classify_geometry, step
from stainless_csm.normal_method.effective import effective_geometry
from stainless_csm.normal_method.plates import LABEL, Action, Geometry


@dataclass(frozen=True)
class Resistance:
    """A design resistance N_Rd (N) or M_Rd (N mm) with the class and property behind it."""

    symbol: str
    value: float
    unit: str
    section_class: int | None  # None for tension
    basis: str
    section_property: float
    fy: float
    gamma_m0: float
    trace: tuple[CalcStep, ...]
    notes: tuple[str, ...]
    label: str = LABEL


def require_gamma(gamma_m0: float) -> None:
    if not math.isfinite(gamma_m0) or gamma_m0 <= 0:
        raise InvalidMaterialError(f"gamma_M0 must be a positive number, got {gamma_m0!r}.")


def gamma_step(gamma_m0: float) -> CalcStep:
    return step(
        "gamma_M0",
        "Partial factor, typed by the caller",
        "8.1(1)",
        "typed by the caller",
        f"{gamma_m0:g}",
        gamma_m0,
        units.DIMENSIONLESS,
        Source(SourceKind.INPUT, "gamma_m0 argument (8.1(1) NOTE recommends 1,10)"),
    )


def bending_resistance_geometry(
    geom: Geometry,
    grade_designation: str,
    f_y: float,
    fy_steps: list[CalcStep],
    fy_notes: list[str],
    gamma_m0: float,
    *,
    axis: Literal["major", "minor"],
    w_el: float,
    w_pl: float,
    w_pl_note: str,
    welded: bool = False,
    other: Geometry | None = None,
    cls: int | None = None,
    axis_label: str | None = None,
) -> Resistance:
    """M_c,Rd about one axis, 8.2.4, Formula (8.8): W_pl (Class 1, 2), W_el (3), W_eff (4).

    ``w_el`` and ``w_pl`` are the gross moduli about the axis; ``cls`` forces a class (tests).
    """
    require_gamma(gamma_m0)
    action: Action = "bending_major" if axis == "major" else "bending_minor"
    c = classify_geometry(
        geom,
        grade_designation,
        f_y,
        fy_steps,
        fy_notes,
        action=action,
        welded=welded,
        other=other,
        axis_label=axis_label,
    )
    used = c.section_class if cls is None else cls
    notes = list(c.notes)
    extra: tuple[CalcStep, ...] = ()
    if used <= 2:
        modulus, basis, symbol = w_pl, "W_pl f_y", "W_pl"
        notes.append(w_pl_note)
    elif used == 3:
        modulus, basis, symbol = w_el, "W_el f_y", "W_el"
    else:
        eff = effective_geometry(
            geom, grade_designation, f_y, fy_steps, fy_notes, action=action, welded=welded
        )
        assert eff.w_eff is not None
        modulus, basis, symbol = eff.w_eff, "W_eff f_y", "W_eff"
        notes.extend(eff.notes)
        extra = eff.trace
    value = modulus * c.fy / gamma_m0
    name = f"M_c,Rd,{axis}"
    trace = (
        *c.trace,
        *extra,
        gamma_step(gamma_m0),
        step(
            name,
            f"Bending resistance about the {axis} axis, Class {used}",
            "8.2.4(1)",
            f"{symbol} f_y / gamma_M0",
            f"{modulus:.6g} x {c.fy:g} / {gamma_m0:g}",
            value,
            units.MOMENT,
            code("8.2.4(1), Formula (8.8)"),
        ),
    )
    notes.append(
        "Class 3 uses W_el f_y; 8.2.1(3) excludes the semi-compact rules of EN 1993-1-1 Annex B."
    )
    return Resistance(
        name, value, units.MOMENT, used, basis, modulus, c.fy, gamma_m0, trace, tuple(notes)
    )
