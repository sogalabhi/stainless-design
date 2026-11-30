"""Classification of cross-sections, EN 1993-1-4:2025, 7.5(1), Tables 7.2 to 7.4.

``classify_geometry`` classifies a :class:`~stainless_csm.normal_method.plates.Geometry` for one
action (compression, bending about the major axis, bending about the minor axis). The choices that
are not the standard's are listed here and repeated in the notes of every result:

* Compression: Table 7.2 "part subject to compression" and Table 7.3 "part in pure compression".
* Major-axis bending: the web is a "part subject to bending", the compressed flange is pure
  compression. Hollow sections: the walls across the bending axis are in bending (psi = -1), the
  others in uniform compression.
* Minor-axis bending of an I-section or T-section: the flange outstands carry the elastic stress
  ratio of the gross section (alpha_c = 1, Class 3 with 17 or 21 eps sqrt(k_sigma)); the web or
  stem lies on the neutral axis and is Class 1. Channel minor-axis bending, T-section major-axis
  bending and every angle use the (conservative) uniform-compression limits.
* Angles: Table 7.4 only has a Class 3 limit, so an angle is Class 3 at best.
* The "other sections" rows are used unless ``welded`` (welded, excluding laser welded).
"""

import math
from dataclasses import dataclass
from typing import Literal

from stainless_csm.core import units
from stainless_csm.core.trace import CalcStep, Source, code
from stainless_csm.normal_method.plates import (
    LABEL,
    Action,
    Geometry,
    epsilon,
    k_sigma_outstand,
)


@dataclass(frozen=True)
class ElementClassification:
    """One plate group (or one angle criterion) against the limits of Tables 7.2 to 7.4."""

    name: str
    kind: Literal["internal", "outstand", "angle", "tube"]
    c: float
    t: float
    c_over_t: float
    stress: str
    limit_class1: float | None
    limit_class2: float | None
    limit_class3: float | None
    element_class: int
    table: str


@dataclass(frozen=True)
class NormalClassification:
    """Classification of a section for one action (7.5)."""

    designation: str
    grade: str
    action: Action
    welded: bool
    fy: float
    epsilon: float
    elements: tuple[ElementClassification, ...]
    section_class: int
    trace: tuple[CalcStep, ...]
    notes: tuple[str, ...]
    label: str = LABEL


def step(
    symbol: str,
    description: str,
    clause: str,
    formula: str,
    substituted: str,
    value: float,
    unit: str,
    source: Source | None = None,
) -> CalcStep:
    return CalcStep(
        symbol,
        description,
        clause,
        formula,
        substituted,
        value,
        unit,
        source=source or code(clause),
    )


def class_from(ratio: float, limits: tuple[float | None, float | None, float | None]) -> int:
    for number, limit in enumerate(limits, 1):
        if limit is not None and ratio <= limit + 1e-12:
            return number
    return 4


def internal_limits(
    action: Action, shape: str, welded: bool, eps: float, group: str = "web"
) -> tuple[tuple[float, float, float], str, str]:
    """Limits of Table 7.2 (Class 1, 2, 3), the stress case used, and "bending" or "compression"."""
    hollow_bending = shape in ("SHS", "RHS") and (
        (action == "bending_major" and group == "web")
        or (action == "bending_minor" and group == "flange")
    )
    if hollow_bending or (action == "bending_major" and shape in ("I", "channel")):
        class3 = 87.0 if welded else 99.0
        axis = "minor" if action == "bending_minor" else "major"
        return (
            (72 * eps, 76 * eps, class3 * eps),
            f"bending about the {axis} axis (psi = -1)",
            "bending",
        )
    class3 = 35.4 if welded else 37.0
    return (33 * eps, 35 * eps, class3 * eps), "uniform compression", "compression"


def outstand_limits(
    action: Action, shape: str, welded: bool, eps: float, geom: Geometry
) -> tuple[tuple[float, float, float], str, str]:
    """Limits of Table 7.3 (Class 1, 2, 3), the stress case used, and "bending" or "compression"."""
    if action == "bending_minor" and shape in ("I", "T"):
        plate = next(p for p in geom.plates if p.group == "flange outstand")
        axis = geom.minor
        z_root = plate.a[0] - axis.z_c
        z_tip = plate.b[0] - axis.z_c
        tip_is_far = abs(z_tip) >= abs(z_root)
        psi = (z_root / z_tip) if tip_is_far else (z_tip / z_root)
        psi = max(-3.0 if tip_is_far else -1.0, min(1.0, psi))
        k = k_sigma_outstand(psi, tip_compressed=tip_is_far)
        class3 = (17.0 if welded else 21.0) * eps * math.sqrt(k)
        return (
            (9 * eps, 10 * eps, class3),
            f"bending about the minor axis (alpha_c = 1; elastic psi = {psi:.3f}, "
            f"k_sigma = {k:.3f})",
            "bending",
        )
    class3 = 11.5 if welded else 14.0
    return (9 * eps, 10 * eps, class3 * eps), "uniform compression", "compression"


def _unstressed(geom: Geometry, plate_group: str, action: Action) -> bool:
    """A web (I-section) or stem (T-section) in minor-axis bending lies on the neutral axis."""
    return action == "bending_minor" and (
        (geom.shape == "I" and plate_group == "web")
        or (geom.shape == "T" and plate_group == "stem")
    )


def classify_geometry(
    geom: Geometry,
    grade_designation: str,
    f_y: float,
    fy_steps: list[CalcStep],
    fy_notes: list[str],
    *,
    action: Action = "compression",
    welded: bool = False,
    other: Geometry | None = None,
    axis_label: str | None = None,
) -> NormalClassification:
    """Class of each plate and of the section for one action, 7.5 and Tables 7.2 to 7.4.

    ``fy_steps`` and ``fy_notes`` are the working and notes that say where f_y came from.
    ``other`` is the same section built for the other fabrication; with it a note says what class
    that would give. ``axis_label`` replaces "major" or "minor" in the text of a bending case.
    """
    eps = epsilon(f_y)
    trace = [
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
    notes = list(fy_notes)
    notes.extend(geom.flat_notes)
    if geom.is_hollow:
        notes.append(
            "Hollow section: every wall is an internal plate (Table 7.2); stress per wall from the "
            "gross section: uniform compression, or bending (psi = -1) for the walls whose stress "
            "varies across the flat (webs in major, flanges in minor axis bending); the "
            "'other sections' rows are used unless welded=True."
        )
    elements: list[ElementClassification] = []
    seen: set[str] = set()
    for plate in geom.plates:
        if plate.group in seen:
            continue
        seen.add(plate.group)
        ratio = plate.c / plate.t
        if _unstressed(geom, plate.group, action):
            elements.append(
                ElementClassification(
                    plate.group,
                    plate.kind,
                    plate.c,
                    plate.t,
                    ratio,
                    "on the neutral axis in minor-axis bending (not stressed)",
                    None,
                    None,
                    None,
                    1,
                    "Table 7.2" if plate.kind == "internal" else "Table 7.3",
                )
            )
            part = "I-section web" if geom.shape == "I" else "T-section stem"
            notes.append(f"{part} in minor-axis bending lies on the neutral axis: Class 1.")
            continue
        if plate.kind == "internal":
            limits, stress, _ = internal_limits(action, geom.shape, welded, eps, plate.group)
            table = "Table 7.2"
            if action == "bending_minor" and not geom.is_hollow:
                notes.append(
                    "Channel minor-axis bending: web classified with the (conservative) "
                    "uniform-compression limits."
                )
        else:
            limits, stress, _ = outstand_limits(action, geom.shape, welded, eps, geom)
            table = "Table 7.3"
            if action == "bending_minor" and geom.shape not in ("I", "T"):
                notes.append(
                    f"{geom.shape} minor-axis bending: outstands classified with the "
                    "(conservative) uniform-compression limits."
                )
            if action == "bending_major" and geom.shape == "T":
                notes.append(
                    "T-section major-axis bending: the flange and the stem are classified with "
                    "the (conservative) uniform-compression limits."
                )
        if axis_label is not None:
            stress = stress.replace("major", axis_label).replace("minor", axis_label)
        cls = class_from(ratio, limits)
        elements.append(
            ElementClassification(
                plate.group,
                plate.kind,
                plate.c,
                plate.t,
                ratio,
                stress,
                limits[0],
                limits[1],
                limits[2],
                cls,
                table,
            )
        )
    if geom.angle_legs is not None:
        h, b, t = geom.angle_legs
        for name, c, ratio, lim in (
            ("angle h/t", h, h / t, 15 * eps),
            ("angle (b + h)/(2 t)", (b + h) / 2, (b + h) / (2 * t), 11.5 * eps),
        ):
            elements.append(
                ElementClassification(
                    name,
                    "angle",
                    c,
                    t,
                    ratio,
                    "compression (angle, any action)",
                    None,
                    None,
                    lim,
                    3 if ratio <= lim + 1e-12 else 4,
                    "Table 7.4",
                )
            )
        notes.append(
            "Angles: Table 7.4 has only a Class 3 limit, so an angle is Class 3 at best; the legs "
            "are also checked as outstands of Table 7.3 (c = leg - t - r) and every action uses "
            "the uniform-compression limits (conservative)."
        )
    section_class = max(e.element_class for e in elements)
    for e in elements:
        lims = ", ".join(
            f"{v:.4g}" if v is not None else "-"
            for v in (e.limit_class1, e.limit_class2, e.limit_class3)
        )
        trace.append(
            step(
                f"class({e.name})",
                f"{e.table}, {e.stress}: c/t = {e.c_over_t:.4g}, limits Class 1/2/3 = {lims}",
                f"7.5(1), {e.table}",
                "smallest class whose limit is not exceeded",
                f"c/t = {e.c_over_t:.4g}",
                float(e.element_class),
                units.DIMENSIONLESS,
                code(f"7.5(1), {e.table}"),
            )
        )
    if other is not None:
        other_class = classify_class_only(other, action, not welded, f_y)
        notes.append(
            f"With welded={not welded} the {action} class would be {other_class} "
            f"(welded={welded} used)."
        )
    trace.append(
        step(
            "class",
            f"Section class for {action}",
            "7.5(1)",
            "largest element class",
            ", ".join(str(e.element_class) for e in elements),
            float(section_class),
            units.DIMENSIONLESS,
        )
    )
    return NormalClassification(
        geom.designation,
        grade_designation,
        action,
        welded,
        f_y,
        eps,
        tuple(elements),
        section_class,
        tuple(trace),
        tuple(notes),
    )


def classify_class_only(geom: Geometry, action: Action, welded: bool, f_y: float) -> int:
    """The section class alone, without working (for the note on the other fabrication)."""
    eps = epsilon(f_y)
    classes: list[int] = []
    seen: set[str] = set()
    for plate in geom.plates:
        if plate.group in seen:
            continue
        seen.add(plate.group)
        if _unstressed(geom, plate.group, action):
            classes.append(1)
            continue
        if plate.kind == "internal":
            limits, _, _ = internal_limits(action, geom.shape, welded, eps, plate.group)
        else:
            limits, _, _ = outstand_limits(action, geom.shape, welded, eps, geom)
        classes.append(class_from(plate.c / plate.t, limits))
    if geom.angle_legs is not None:
        h, b, t = geom.angle_legs
        ok = h / t <= 15 * eps + 1e-12 and (b + h) / (2 * t) <= 11.5 * eps + 1e-12
        classes.append(3 if ok else 4)
    return max(classes)
