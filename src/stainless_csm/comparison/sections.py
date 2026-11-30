"""SP 6(1) catalogue sections (Tables I, II and III) with section properties.

Source of the dimensions and printed properties: SP 6(1):1964, Section A, Table I
(rolled beams), Table II (rolled channels) and Table III (rolled equal angles), read
from ``stainless_csm/data/sp6_1_sections.json``. Bulb angles, tee bars and unequal
angles are not loaded.

Printed values (``mass_per_m``, ``area_mm2``, ``w_el_*``, ``second_moment_*``) are the
handbook values converted to mm, mm2, mm3 and mm4 (cm -> x10, cm2 -> x100, cm3 -> x1000,
cm4 -> x10000).

Idealisation used for the computed values (geometry only, not from any standard):

* I-section: two rectangular flanges b x tf (tf is the printed mean thickness of the
  sloping flange) and a web of depth h - 2 tf and thickness tw. Root radii and the
  flange taper are ignored.
* Channel: the same, with the web at the back of the flange width (flanges b wide from
  the back of the web).
* Equal angle: two legs, one A x t and one (A - t) x t, so the corner is counted once;
  root and toe radii are ignored.

The idealised area is NOT scaled to the printed area. ``ideal_area_ratio`` (idealised /
printed) is reported so that the study can show the error of the idealisation.
``w_pl_*`` is the plastic modulus of the idealised section (equal-area axis),
``surface_area_per_m`` the perimeter of the idealised outline (both faces of every
plate, per metre of length, in m2/m).

Axes for angles: ``w_el_major`` and ``w_el_minor`` are both the printed Zxx, the modulus
about the axis parallel to a leg (Zxx = Zyy for an equal angle) and ``w_pl_*`` is the
plastic modulus about that same axis. ``second_moment_*`` are Ixx = Iyy. The principal-
axis values are in ``i_uu`` and ``i_vv``.

Plate-element widths (flat widths for classification) are NOT decided here, since IS 800
and EN 1993-1-4 define them differently. ``flange_outstand_raw``,
``web_clear_depth_raw`` and the root radius ``r1`` are exposed for each standard to
decide.
"""

import itertools
import json
from dataclasses import dataclass
from functools import cache
from importlib.resources import files
from typing import Any, Literal

Shape = Literal["I", "channel", "equal_angle"]

_TABLE_KEY: dict[str, str] = {
    "I": "table_I_beams",
    "channel": "table_II_channels",
    "equal_angle": "table_III_equal_angles",
}

_IDEALISATION_NOTES: dict[str, str] = {
    "I": (
        "Idealised as two flanges b x tf and a web (h - 2 tf) x tw; root radii and flange "
        "taper ignored; idealised area not scaled to the printed area."
    ),
    "channel": (
        "Idealised as two flanges b x tf (from the back of the web) and a web (h - 2 tf) x tw; "
        "root radii and flange taper ignored; idealised area not scaled to the printed area."
    ),
    "equal_angle": (
        "Idealised as two legs, A x t and (A - t) x t; radii ignored; idealised area not "
        "scaled to the printed area; moduli about the axis parallel to a leg."
    ),
}

_Rect = tuple[float, float, float, float]  # x0, x1, y0, y1


@dataclass(frozen=True)
class CatalogueSection:
    """One row of SP 6(1) Table I, II or III, with printed and computed properties."""

    designation: str
    shape: Shape
    table: str
    series: str | None
    # Raw printed dimensions (mm).
    h: float | None
    b: float | None
    tf: float | None
    tw: float | None
    r1: float
    r2: float
    t: float | None
    leg: float | None
    flange_slope_deg: float | None
    # Printed properties, converted.
    mass_per_m: float
    area_mm2: float
    printed_zxx_mm3: float
    printed_zyy_mm3: float | None
    # Elastic properties (printed Z, I).
    w_el_major: float
    w_el_minor: float
    second_moment_major: float
    second_moment_minor: float
    i_uu: float | None
    i_vv: float | None
    # Computed from the idealised geometry.
    w_pl_major: float
    w_pl_minor: float
    idealised_area_mm2: float
    surface_area_per_m: float
    notes: tuple[str, ...]

    @property
    def ideal_area_ratio(self) -> float:
        """Idealised area divided by printed area."""
        return self.idealised_area_mm2 / self.area_mm2

    @property
    def flange_outstand_raw(self) -> float:
        """Raw outstand, no radius deducted.

        (b - tw)/2 for an I-section, b - tw for a channel, A - t for an angle.
        """
        if self.shape == "I":
            assert self.b is not None and self.tw is not None
            return (self.b - self.tw) / 2
        if self.shape == "channel":
            assert self.b is not None and self.tw is not None
            return self.b - self.tw
        assert self.leg is not None and self.t is not None
        return self.leg - self.t

    @property
    def web_clear_depth_raw(self) -> float | None:
        """Raw clear web depth h - 2 tf, no radius deducted (None for an angle)."""
        if self.shape == "equal_angle":
            return None
        assert self.h is not None and self.tf is not None
        return self.h - 2 * self.tf


def _plastic_modulus(rects: list[_Rect], axis: Literal["x", "y"]) -> float:
    """Plastic modulus about the equal-area axis parallel to ``axis`` (x: horizontal axis)."""
    if axis == "x":
        spans = [(y0, y1, x1 - x0) for x0, x1, y0, y1 in rects]
    else:
        spans = [(x0, x1, y1 - y0) for x0, x1, y0, y1 in rects]
    total = sum((hi - lo) * w for lo, hi, w in spans)
    cuts = sorted({c for lo, hi, _ in spans for c in (lo, hi)})
    # Walk up the cut levels to find the level with half the area below.
    below = 0.0
    pna = cuts[0]
    for lower, upper in itertools.pairwise(cuts):
        width = sum(w for lo, hi, w in spans if lo <= lower and hi >= upper)
        piece = width * (upper - lower)
        if below + piece >= total / 2 - 1e-9:
            pna = lower + (total / 2 - below) / width
            break
        below += piece
    modulus = 0.0
    for lo, hi, w in spans:
        for a, c in ((lo, min(hi, pna)), (max(lo, pna), hi)):
            if c > a:
                modulus += w * (c - a) * abs((a + c) / 2 - pna)
    return modulus


def _geometry(shape: Shape, row: dict[str, Any]) -> tuple[list[_Rect], float]:
    """Idealised rectangles (x0, x1, y0, y1) in mm and the outline perimeter in mm."""
    if shape == "equal_angle":
        a, t = float(row["A"]), float(row["t"])
        rects = [(0.0, a, 0.0, t), (0.0, t, t, a)]
        return rects, 4 * a
    h, b, tf, tw = (float(row[k]) for k in ("h", "b", "tf", "tw"))
    web_depth = h - 2 * tf
    x_web = (b - tw) / 2 if shape == "I" else 0.0
    rects = [
        (0.0, b, 0.0, tf),
        (0.0, b, h - tf, h),
        (x_web, x_web + tw, tf, tf + web_depth),
    ]
    return rects, 2 * h + 4 * b - 2 * tw


def _build(shape: Shape, row: dict[str, Any]) -> CatalogueSection:
    rects, perimeter = _geometry(shape, row)
    ideal_area = sum((x1 - x0) * (y1 - y0) for x0, x1, y0, y1 in rects)
    area = float(row["a"]) * 100.0
    zxx = float(row["Zxx"]) * 1000.0
    if shape == "equal_angle":
        zyy: float | None = None
        w_el_minor = zxx
        i_major = i_minor = float(row["Ixx"]) * 1e4
        i_uu: float | None = float(row["Iuu"]) * 1e4
        i_vv: float | None = float(row["Ivv"]) * 1e4
        w_pl = _plastic_modulus(rects, "x")
        w_pl_minor = w_pl
        leg: float | None = float(row["A"])
        t: float | None = float(row["t"])
        h = b = tf = tw = None
        slope = None
    else:
        zyy = float(row["Zyy"]) * 1000.0
        w_el_minor = zyy
        i_major = float(row["Ixx"]) * 1e4
        i_minor = float(row["Iyy"]) * 1e4
        i_uu = i_vv = None
        w_pl = _plastic_modulus(rects, "x")
        w_pl_minor = _plastic_modulus(rects, "y")
        leg = t = None
        h, b, tf, tw = (float(row[k]) for k in ("h", "b", "tf", "tw"))
        slope = float(row["slope"])
    return CatalogueSection(
        designation=row["designation"],
        shape=shape,
        table=_TABLE_KEY[shape],
        series=row.get("series"),
        h=h,
        b=b,
        tf=tf,
        tw=tw,
        r1=float(row["r1"]),
        r2=float(row["r2"]),
        t=t,
        leg=leg,
        flange_slope_deg=slope,
        mass_per_m=float(row["w"]),
        area_mm2=area,
        printed_zxx_mm3=zxx,
        printed_zyy_mm3=zyy,
        w_el_major=zxx,
        w_el_minor=w_el_minor,
        second_moment_major=i_major,
        second_moment_minor=i_minor,
        i_uu=i_uu,
        i_vv=i_vv,
        w_pl_major=w_pl,
        w_pl_minor=w_pl_minor,
        idealised_area_mm2=ideal_area,
        surface_area_per_m=perimeter / 1000.0,
        notes=(_IDEALISATION_NOTES[shape],),
    )


@cache
def _read_catalogue() -> dict[str, Any]:
    text = files("stainless_csm.data").joinpath("sp6_1_sections.json").read_text(encoding="utf-8")
    data: dict[str, Any] = json.loads(text)
    return data


def load_catalogue(
    shapes: tuple[Shape, ...] = ("I", "channel", "equal_angle"),
) -> list[CatalogueSection]:
    """Sections of the chosen shapes, in printed order (duplicate designations differ in mass)."""
    data = _read_catalogue()
    return [_build(shape, row) for shape in shapes for row in data[_TABLE_KEY[shape]]]
