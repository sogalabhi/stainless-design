"""The strip model of a section template: plate centrelines with sharp corners.

The model is built from the typed overall dimensions only. Root radii, weld legs, the outer corner
radius and the flat widths c of 8.2.2(5) do not enter it (plan.md, 4g). The circular hollow section
is not modelled: B.11 gives sigma_cr,c.

Axes: x across the section (to the right), y up. Stress is positive in compression, in N/mm2, with
1 N/mm2 either on every node (compression) or at the extreme compression fibre of the real section
(bending), so the load factor of the solve is the critical stress there.

| Shape   | Centreline model                                                                     |
|---------|--------------------------------------------------------------------------------------|
| I       | flanges at y = +-(h - t_f)/2, width b; the web x = 0 between the flange centrelines  |
| Channel | web x = 0 between the flange centrelines; flanges b - t_w/2 long, to +x              |
| T       | flange at y = 0, width b; the stem from the flange centreline down, h - t_f/2 long   |
| Angle   | legs h - t/2 (up) and b - t/2 (right) meeting at (t/2, t/2)                          |
| RHS     | the (b - t) x (h - t) centreline rectangle                                           |
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass
from enum import Enum

from stainless_csm.buckling.solver import StripSection
from stainless_csm.core.enums import SectionType
from stainless_csm.core.errors import InvalidSectionError, NotApplicableError
from stainless_csm.sections.templates import CHS, RHS, Angle, Channel, ISection, Template, TSection

STRIPS_PER_PLATE = 6


class LoadCase(Enum):
    """The stress pattern the section is buckled under."""

    COMPRESSION = "compression"
    BENDING_MAJOR = "bending, major axis"
    BENDING_MINOR = "bending, minor axis"


@dataclass(frozen=True, slots=True)
class StripModel:
    """The strip section, and the width of each plate (its centreline length, in mm).

    An I-section or T-section flange is two plates (the two outstands from the web). `height` and
    `width` are the overall dimensions of the real section, which set the longest half-wavelength.
    """

    section: StripSection
    plate_widths: tuple[float, ...]
    section_type: SectionType
    load_case: LoadCase
    height: float
    width: float

    @property
    def narrowest_plate(self) -> float:
        return min(self.plate_widths)

    @property
    def widest_plate(self) -> float:
        return max(self.plate_widths)


class _Builder:
    """Collects nodes (shared where plates meet), strips and plate widths."""

    def __init__(self, strips: int) -> None:
        self.strips = strips
        self.nodes: list[tuple[float, float]] = []
        self.elements: list[tuple[int, int, float]] = []
        self.widths: list[float] = []
        self._index: dict[tuple[int, int], int] = {}

    def _node(self, x: float, y: float) -> int:
        key = (round(x * 1e6), round(y * 1e6))
        if key not in self._index:
            self._index[key] = len(self.nodes)
            self.nodes.append((x, y))
        return self._index[key]

    def plate(
        self, p0: tuple[float, float], p1: tuple[float, float], t: float, *, half: bool = False
    ) -> None:
        """A plate from p0 to p1, divided into equal strips; nodes at the same point are shared.

        `half` is an outstand that is one half of a flange: the flange keeps the same number of
        strips as any other plate, split between its two halves.
        """
        n = self.strips // 2 if half else self.strips
        ids = [
            self._node(
                p0[0] + (p1[0] - p0[0]) * k / n,
                p0[1] + (p1[1] - p0[1]) * k / n,
            )
            for k in range(n + 1)
        ]
        self.elements += [(a, b, t) for a, b in itertools.pairwise(ids)]
        self.widths.append(math.dist(p0, p1))


def _positive(name: str, value: float) -> None:
    if not math.isfinite(value) or value <= 0:
        raise InvalidSectionError(f"{name} must be a positive number, got {value!r}.")


def _stress(
    nodes: list[tuple[float, float]], case: LoadCase, extreme: float | None, vertical: bool
) -> tuple[float, ...]:
    """1 N/mm2 everywhere (compression) or linear about the centroidal axis, 1 at `extreme`.

    `vertical` is True when the stress varies with y (bending about the horizontal axis).
    """
    if case is LoadCase.COMPRESSION or extreme is None:
        return tuple(1.0 for _ in nodes)
    return tuple((y if vertical else x) / extreme for x, y in nodes)


def _not_modelled(section_type: SectionType, case: LoadCase) -> NotApplicableError:
    return NotApplicableError(
        f"A finite strip analysis of a {section_type.value} under {case.value} is not built: "
        "the axis is not an axis of symmetry, so B.6.3.3 applies (the finite strip bending "
        "case covers axes of symmetry only). Use the plate route or a typed sigma_cr,cs."
    )


def build_strip_model(
    template: Template, case: LoadCase = LoadCase.COMPRESSION, strips: int = STRIPS_PER_PLATE
) -> StripModel:
    """The strip model of a template under a stress case.

    Raises NotApplicableError for a circular hollow section (B.11 gives sigma_cr,c) and for a
    bending axis that is not an axis of symmetry (B.6.3.3); InvalidSectionError for dimensions that
    cannot make the shape.
    """
    if strips < 2 or strips % 2:
        raise ValueError("strips per plate must be an even number of at least 2")
    kind = _section_type(template)
    if isinstance(template, CHS):
        raise NotApplicableError(
            "A circular hollow section is not modelled by finite strips: B.11 gives its "
            "sigma_cr,c directly."
        )
    bld = _Builder(strips)
    extreme: float | None = None
    vertical = True
    if isinstance(template, ISection):
        h, b, tw, tf = template.h, template.b, template.tw, template.tf
        _check_i_like("I-section", h, b, tw, tf)
        yf = (h - tf) / 2.0
        bld.plate((0.0, -yf), (0.0, yf), tw)
        # Each flange is two outstands from the web, so the junction is a node.
        for y in (-yf, yf):
            bld.plate((0.0, y), (-b / 2.0, y), tf, half=True)
            bld.plate((0.0, y), (b / 2.0, y), tf, half=True)
        if case is LoadCase.BENDING_MAJOR:
            extreme, vertical = h / 2.0, True
        elif case is LoadCase.BENDING_MINOR:
            extreme, vertical = b / 2.0, False
    elif isinstance(template, Channel):
        h, b, tw, tf = template.h, template.b, template.tw, template.tf
        _check_i_like("channel", h, b, tw, tf)
        yf = (h - tf) / 2.0
        bld.plate((0.0, -yf), (0.0, yf), tw)
        for y in (-yf, yf):
            bld.plate((0.0, y), (b - tw / 2.0, y), tf)
        if case is LoadCase.BENDING_MAJOR:
            extreme, vertical = h / 2.0, True
        elif case is LoadCase.BENDING_MINOR:
            raise _not_modelled(kind, case)
    elif isinstance(template, TSection):
        h, b, tw, tf = template.h, template.b, template.tw, template.tf
        for name, value in (("h", h), ("b", b), ("t_w", tw), ("t_f", tf)):
            _positive(name, value)
        if tf >= h or tw >= b:
            raise InvalidSectionError(
                "The flange or stem is thicker than the section is deep or wide."
            )
        bld.plate((0.0, 0.0), (-b / 2.0, 0.0), tf, half=True)
        bld.plate((0.0, 0.0), (b / 2.0, 0.0), tf, half=True)
        bld.plate((0.0, 0.0), (0.0, -(h - tf / 2.0)), tw)
        if case is LoadCase.BENDING_MINOR:
            extreme, vertical = b / 2.0, False
        elif case is LoadCase.BENDING_MAJOR:
            raise _not_modelled(kind, case)
    elif isinstance(template, Angle):
        h, b, t = template.h, template.b, template.t
        for name, value in (("h", h), ("b", b), ("t", t)):
            _positive(name, value)
        if t >= b:
            raise InvalidSectionError("The thickness is not less than the shorter leg.")
        bld.plate((t / 2.0, t / 2.0), (t / 2.0, h), t)
        bld.plate((t / 2.0, t / 2.0), (b, t / 2.0), t)
        if case is not LoadCase.COMPRESSION:
            raise _not_modelled(kind, case)
    else:
        h, b, t = template.h, template.b, template.t
        for name, value in (("h", h), ("b", b), ("t", t)):
            _positive(name, value)
        if 2.0 * t >= min(h, b):
            raise InvalidSectionError("The wall is too thick: 2 t must be less than h and b.")
        x, y = (b - t) / 2.0, (h - t) / 2.0
        corners = [(-x, -y), (x, -y), (x, y), (-x, y), (-x, -y)]
        for p0, p1 in itertools.pairwise(corners):
            bld.plate(p0, p1, t)
        # Major axis is the one the larger of h and b lies across.
        if case is LoadCase.BENDING_MAJOR:
            extreme, vertical = (h / 2.0, True) if h >= b else (b / 2.0, False)
        elif case is LoadCase.BENDING_MINOR:
            extreme, vertical = (b / 2.0, False) if h >= b else (h / 2.0, True)
    stresses = _stress(bld.nodes, case, extreme, vertical)
    section = StripSection(tuple(bld.nodes), tuple(bld.elements), stresses)
    return StripModel(section, tuple(bld.widths), kind, case, template.h, template.b)


def _section_type(template: Template) -> SectionType:
    if isinstance(template, ISection):
        return SectionType.I_SECTION
    if isinstance(template, Channel):
        return SectionType.CHANNEL
    if isinstance(template, TSection):
        return SectionType.T_SECTION
    if isinstance(template, Angle):
        return SectionType.ANGLE
    if isinstance(template, RHS):
        return SectionType.RHS
    return SectionType.CHS


def _check_i_like(name: str, h: float, b: float, tw: float, tf: float) -> None:
    for label, value in (("h", h), ("b", b), ("t_w", tw), ("t_f", tf)):
        _positive(label, value)
    if 2.0 * tf >= h:
        raise InvalidSectionError(f"The two flanges of the {name} fill the whole height h.")
    if tw >= b:
        raise InvalidSectionError(f"The web of the {name} is not thinner than the flange width b.")
