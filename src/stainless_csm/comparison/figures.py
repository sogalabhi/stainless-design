"""Figures of the comparison study (matplotlib, object-oriented API, no GUI backend).

Every ``fig_*``-style function takes plain data objects, returns the ``Figure`` and never touches
the disk; ``save`` writes ``<stem>.png`` (200 dpi) and ``<stem>.svg``. ``demo_all`` builds every
figure from real data of ``design`` and ``cost`` and writes them to ``docs/comparison/figures``.

Design rules (dataviz skill): one colour per material in every figure (``MATERIAL_COLOURS``, five
slots validated for lightness, chroma, adjacent colour-blind separation and 3:1 contrast on white),
a marker shape per material as the second channel, the CSM variant of a material as the same
colour hatched, dotted or outlined, direct labels instead of legends where there are few series,
text always in the ink colour (never in a series colour), hairline grid, no top or right spine,
16:9 canvases with 12 pt as the smallest text (the source line is 10 pt), units on every axis.
Sequential class colours (``CLASS_COLOURS``) are one hue, light to dark, and every class colour is
also written as a number on the drawing. Cost components use greys so that they cannot be mistaken
for a material.

Scope of every figure: cross-section level, IS 800:2026 for mild steel and EN 1993-1-4:2025 for
stainless steel (``SOURCE_LINE``). Sections drawn are the idealised ones of ``sections`` (I with
a straight web and two rectangular flanges, hollow as a sharp-cornered box); the wall thickness is
drawn at least 2 % of the larger dimension so that thin walls stay visible, and the figure says so.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from matplotlib import rc_context
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import Circle, Patch, Polygon, Rectangle

from stainless_csm.comparison import cost as cost_mod
from stainless_csm.comparison import design as d
from stainless_csm.comparison import en_normal
from stainless_csm.comparison.sections import CatalogueSection, load_catalogue

Action = Literal["compression", "bending_major", "bending_minor"]

SOURCE_LINE = "cross-section level; IS 800:2026, EN 1993-1-4:2025"

# ----------------------------------------------------------------------------------------------
# Palette
# ----------------------------------------------------------------------------------------------

INK = "#191919"
INK2 = "#555555"
GRID = "#e4e4e4"
AXIS = "#9a9a9a"
SURFACE = "#ffffff"

# One colour per material, the same in every figure. Light-mode values of the validated palette
# (dataviz palette.md): orange, blue, aqua, violet, magenta; adjacent CVD separation >= 16 (OKLab
# x100), normal vision >= 20, contrast on white >= 3:1.
MATERIAL_COLOURS: dict[str, str] = {
    "E250": "#e76624",
    "1.4301": "#257de0",
    "1.4404": "#00a888",
    "1.4162": "#6a4ce2",
    "1.4462": "#e24d8b",
}
MATERIAL_MARKERS: dict[str, str] = {
    "E250": "s",
    "1.4301": "o",
    "1.4404": "^",
    "1.4162": "D",
    "1.4462": "v",
}
MATERIAL_ORDER: tuple[str, ...] = ("E250", "1.4301", "1.4404", "1.4162", "1.4462")
_MATERIAL_NAMES = {
    "E250": "Mild steel E250",
    "1.4301": "1.4301 (304)",
    "1.4404": "1.4404 (316L)",
    "1.4162": "1.4162 (lean duplex)",
    "1.4462": "1.4462 (duplex)",
}
_FALLBACK_COLOUR = "#7a7a7a"

# Section classes 1 to 4, one hue (violet), light to dark; the number is also written on drawings.
CLASS_COLOURS: dict[int, str] = {1: "#e2dcf8", 2: "#b5a8ee", 3: "#7c63d9", 4: "#33208a"}
CLASS_NAMES: dict[int, str] = {1: "Class 1", 2: "Class 2", 3: "Class 3", 4: "Class 4"}

# Cost components (greys, not material colours).
COST_COLOURS: dict[str, str] = {
    "material": "#3b4651",
    "fabrication": "#8895a2",
    "protection": "#dde2e7",
}

CANVAS = (12.0, 6.75)  # inches, 16:9

_RC: Any = {
    "font.size": 14,
    "axes.titlesize": 15,
    "axes.labelsize": 14,
    "xtick.labelsize": 13,
    "ytick.labelsize": 13,
    "legend.fontsize": 13,
    "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE,
    "savefig.facecolor": SURFACE,
    "text.color": INK,
    "axes.labelcolor": INK,
    "xtick.color": INK2,
    "ytick.color": INK2,
    "axes.edgecolor": AXIS,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "grid.color": GRID,
    "grid.linewidth": 1.0,
    "lines.linewidth": 2.4,
    "lines.solid_capstyle": "round",
    "lines.solid_joinstyle": "round",
    "hatch.linewidth": 1.0,
    "svg.fonttype": "path",
}


def _norm_key(key: str) -> str:
    """Material key as used by ``design`` (the cost module calls E250 ``mild_e250``)."""
    return "E250" if key.lower() in ("mild_e250", "e250", "is2062 e250") else key


def material_colour(key: str) -> str:
    return MATERIAL_COLOURS.get(_norm_key(key), _FALLBACK_COLOUR)


def material_marker(key: str) -> str:
    return MATERIAL_MARKERS.get(_norm_key(key), "o")


def material_name(key: str) -> str:
    return _MATERIAL_NAMES.get(_norm_key(key), key)


def _text_on(colour: str) -> str:
    """Ink or white, whichever reads on the fill."""
    r, g, b = (int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5))
    return INK if 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.55 else "#ffffff"


def _new_figure(width: float = CANVAS[0], height: float = CANVAS[1]) -> Figure:
    with rc_context(_RC):
        return Figure(figsize=(width, height), layout=None)


def _style_axes(ax: Axes, *, grid: Literal["x", "y", "both", "none"] = "y") -> None:
    ax.set_axisbelow(True)
    if grid != "none":
        ax.grid(True, axis=grid, linewidth=1.0, color=GRID)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
        ax.spines[side].set_linewidth(1.0)
    ax.tick_params(length=4, color=AXIS, labelsize=13)


def _source(fig: Figure, extra: str = "") -> None:
    text = SOURCE_LINE if not extra else f"{SOURCE_LINE}; {extra}"
    fig.text(0.012, 0.012, text, fontsize=10, color=INK2, ha="left", va="bottom")


def save(fig: Figure, stem: str, outdir: str | Path) -> tuple[Path, Path]:
    """Write ``<stem>.png`` (200 dpi) and ``<stem>.svg`` into ``outdir`` (created if needed)."""
    folder = Path(outdir)
    folder.mkdir(parents=True, exist_ok=True)
    png = folder / f"{stem}.png"
    svg = folder / f"{stem}.svg"
    fig.savefig(png, dpi=200, facecolor=SURFACE)
    fig.savefig(svg, facecolor=SURFACE)
    return png, svg


def _spread(values: Sequence[float], min_gap: float, lo: float, hi: float) -> list[float]:
    """Move label positions apart so that neighbours are at least ``min_gap`` apart, in order."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    pos = [values[i] for i in order]
    for k in range(1, len(pos)):
        pos[k] = max(pos[k], pos[k - 1] + min_gap)
    over = pos[-1] - hi if pos else 0.0
    if over > 0:
        pos = [p - over for p in pos]
        for k in range(len(pos) - 2, -1, -1):
            pos[k] = min(pos[k], pos[k + 1] - min_gap)
    pos = [max(p, lo) for p in pos]
    out = [0.0] * len(values)
    for rank, i in enumerate(order):
        out[i] = pos[rank]
    return out


def _swatch_legend(
    fig: Figure,
    entries: Sequence[tuple[str, str, str | None]],
    *,
    y: float = 0.955,
    x: float = 0.5,
    ncol: int | None = None,
) -> None:
    """A single row of colour swatches with ink text; entries are (label, colour, hatch)."""
    handles = [
        Patch(facecolor=c, edgecolor=INK2 if h else c, hatch=h, label=lab, linewidth=0.8)
        for lab, c, h in entries
    ]
    fig.legend(
        handles=handles,
        loc="center",
        bbox_to_anchor=(x, y),
        ncol=ncol or len(handles),
        frameon=False,
        fontsize=13,
        handlelength=1.4,
        handleheight=1.0,
        columnspacing=1.8,
        labelcolor=INK,
    )


# ----------------------------------------------------------------------------------------------
# Section geometry (idealised, origin at the centre, mm)
# ----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class _Wall:
    element: Literal["flange", "web"]
    x: float
    y: float
    w: float
    h: float


def _check_drawable(section: CatalogueSection) -> None:
    if section.shape not in ("I", "SHS", "RHS"):
        raise ValueError(f"cannot draw a {section.shape} section; supported: I, SHS, RHS")


def _dims(section: CatalogueSection) -> tuple[float, float, float, float]:
    """(D, B, flange thickness, web thickness) in mm."""
    _check_drawable(section)
    assert section.h is not None and section.b is not None
    tf = section.tf if section.tf is not None else section.t
    tw = section.tw if section.tw is not None else section.t
    assert tf is not None and tw is not None
    return section.h, section.b, tf, tw


def _vis(t: float, size: float) -> float:
    """Drawn thickness: never thinner than 2 % of the larger dimension."""
    return max(t, 0.02 * size)


def _exaggerated(section: CatalogueSection) -> bool:
    big, wide, tf, tw = _dims(section)
    size = max(big, wide)
    return _vis(tf, size) > tf + 1e-9 or _vis(tw, size) > tw + 1e-9


def _walls(section: CatalogueSection) -> list[_Wall]:
    big, wide, tf, tw = _dims(section)
    size = max(big, wide)
    vf, vw = _vis(tf, size), _vis(tw, size)
    if section.shape == "I":
        return [
            _Wall("flange", -wide / 2, big / 2 - vf, wide, vf),
            _Wall("flange", -wide / 2, -big / 2, wide, vf),
            _Wall("web", -vw / 2, -big / 2 + vf, vw, big - 2 * vf),
        ]
    return [
        _Wall("flange", -wide / 2, big / 2 - vf, wide, vf),
        _Wall("flange", -wide / 2, -big / 2, wide, vf),
        _Wall("web", -wide / 2, -big / 2 + vf, vw, big - 2 * vf),
        _Wall("web", wide / 2 - vw, -big / 2 + vf, vw, big - 2 * vf),
    ]


def _element_key(name: str) -> Literal["flange", "web"]:
    low = name.lower()
    return "flange" if ("flange" in low or "top" in low) else "web"


def _max_thickness(section: CatalogueSection) -> float:
    _, _, tf, tw = _dims(section)
    return max(tf, tw)


def _epsilon(section: CatalogueSection, material: d.Material) -> tuple[float, float]:
    """(epsilon, f_y) as the standard of the material defines them."""
    fy = material.fy_at(_max_thickness(section))
    if material.is_stainless:
        return en_normal.epsilon(fy), fy
    return math.sqrt(250.0 / fy), fy


def _dim_line(
    ax: Axes,
    p0: tuple[float, float],
    p1: tuple[float, float],
    text: str,
    *,
    offset: tuple[float, float] = (0.0, 0.0),
    rotation: float = 0.0,
    ha: str = "center",
    va: str = "center",
    fontsize: float = 12,
) -> None:
    ax.annotate(
        "",
        xy=p1,
        xytext=p0,
        arrowprops={
            "arrowstyle": "<->",
            "lw": 1.2,
            "color": INK2,
            "shrinkA": 0,
            "shrinkB": 0,
            "mutation_scale": 11,
        },
    )
    mx, my = (p0[0] + p1[0]) / 2 + offset[0], (p0[1] + p1[1]) / 2 + offset[1]
    ax.text(
        mx, my, text, rotation=rotation, ha=ha, va=va, fontsize=fontsize, color=INK,
        bbox={"facecolor": SURFACE, "edgecolor": "none", "pad": 1.5},
    )  # fmt: skip


def _badge(ax: Axes, x: float, y: float, radius: float, cls: int) -> None:
    ax.add_patch(
        Circle((x, y), radius, facecolor=CLASS_COLOURS[cls], edgecolor=INK, linewidth=1.3, zorder=6)
    )
    ax.text(
        x, y, str(cls), ha="center", va="center", fontsize=14, fontweight="bold",
        color=_text_on(CLASS_COLOURS[cls]), zorder=7,
    )  # fmt: skip


def _draw_class_section(
    ax: Axes,
    section: CatalogueSection,
    elements: Mapping[str, d.ElementClass],
    *,
    dimensions: bool,
) -> None:
    """The outline coloured by class, class badges and (optionally) D, B, t and c."""
    big, wide, tf, tw = _dims(section)
    size = max(big, wide)
    for wall in _walls(section):
        cls = elements[wall.element].element_class
        ax.add_patch(
            Rectangle(
                (wall.x, wall.y), wall.w, wall.h, facecolor=CLASS_COLOURS[cls], edgecolor=INK,
                linewidth=1.2, zorder=3,
            )
        )  # fmt: skip
    g = 0.075 * size
    rad = 0.055 * size
    is_i = section.shape == "I"
    flange, web = elements["flange"], elements["web"]
    if is_i:
        # badges: flange above the left outstand, web beside the web on the right
        if dimensions:
            _badge(ax, -wide / 4 - rad * 0.2, big / 2 + g * 1.15, rad, flange.element_class)
        else:
            _badge(
                ax, wide / 2 + 1.6 * rad, big / 2 - _vis(tf, size) / 2, rad, flange.element_class
            )
        _badge(ax, wide * 0.27, 0.0, rad, web.element_class)
    else:
        _badge(ax, 0.0, big / 2 - _vis(tf, size) - 1.3 * rad, rad, flange.element_class)
        _badge(ax, wide / 2 - _vis(tw, size) - 1.3 * rad, 0.0, rad, web.element_class)
    if dimensions:
        _dim_line(
            ax, (-wide / 2 - g, -big / 2), (-wide / 2 - g, big / 2), f"D = {big:g}",
            offset=(-0.045 * size, 0), rotation=90,
        )  # fmt: skip
        _dim_line(
            ax, (-wide / 2, -big / 2 - g), (wide / 2, -big / 2 - g), f"B = {wide:g}",
            offset=(0, -0.05 * size),
        )  # fmt: skip
        if is_i:
            cf = flange.c
            _dim_line(
                ax, (wide / 2 - cf, big / 2 + g), (wide / 2, big / 2 + g), f"c = {cf:.1f}",
                offset=(0, 0.05 * size),
            )  # fmt: skip
            cw = web.c
            _dim_line(
                ax, (-tw / 2 - 0.05 * size, -cw / 2), (-tw / 2 - 0.05 * size, cw / 2),
                f"c = {cw:.1f}", offset=(-0.045 * size, 0), rotation=90,
            )  # fmt: skip
            ax.annotate(
                f"t_f = {tf:g}", xy=(wide / 2, big / 2 - tf / 2),
                xytext=(wide / 2 + 0.12 * size, big / 2 - 0.05 * size), fontsize=12,
                color=INK, va="center",
                arrowprops={"arrowstyle": "-", "color": INK2, "lw": 1.0},
            )  # fmt: skip
            ax.annotate(
                f"t_w = {tw:g}", xy=(tw / 2, -0.28 * big),
                xytext=(wide / 2 + 0.12 * size, -0.28 * big), fontsize=12, color=INK,
                va="center", arrowprops={"arrowstyle": "-", "color": INK2, "lw": 1.0},
            )  # fmt: skip
        else:
            cf = flange.c
            _dim_line(
                ax, (-cf / 2, big / 2 + g), (cf / 2, big / 2 + g), f"c = {cf:.1f}",
                offset=(0, 0.05 * size),
            )  # fmt: skip
            cw = web.c
            _dim_line(
                ax, (wide / 2 + g, -cw / 2), (wide / 2 + g, cw / 2), f"c = {cw:.1f}",
                offset=(0.05 * size, 0), rotation=90,
            )  # fmt: skip
            ax.annotate(
                f"t = {tf:g}", xy=(wide / 2 - tw / 2, -0.32 * big),
                xytext=(wide / 2 + 0.17 * size, -0.32 * big), fontsize=12, color=INK,
                va="center", arrowprops={"arrowstyle": "-", "color": INK2, "lw": 1.0},
            )  # fmt: skip
    pad_l = 0.20 * size if dimensions else 0.08 * size
    pad_r = 0.45 * size if dimensions else (0.16 * size if is_i else 0.08 * size)
    pad_v = 0.19 * size if dimensions else 0.11 * size
    ax.set_xlim(-wide / 2 - pad_l, wide / 2 + pad_r)
    ax.set_ylim(-big / 2 - pad_v, big / 2 + pad_v)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")


def _class_elements(
    section: CatalogueSection,
    material: d.Material,
    action: Action,
    welded: bool | None,
) -> dict[str, d.ElementClass]:
    """Element classes keyed by 'flange' and 'web' (every wall of the drawing needs one)."""
    _check_drawable(section)
    out: dict[str, d.ElementClass] = {}
    for el in d.element_classes(section, material, action, welded=welded):
        out.setdefault(_element_key(el.name), el)
    if "flange" not in out:
        out["flange"] = out["web"]  # an I-section in minor bending has the flange only
    if "web" not in out:
        out["web"] = out["flange"]
    return out


def _fmt_limit(value: float | None) -> str:
    return "-" if value is None else f"{value:.1f}"


def _class_legend(fig: Figure, y: float = 0.075) -> None:
    _swatch_legend(
        fig,
        [(f"{CLASS_NAMES[k]}", CLASS_COLOURS[k], None) for k in (1, 2, 3, 4)],
        y=y,
        x=0.45,
    )


# ----------------------------------------------------------------------------------------------
# 1. Section sketch coloured by class
# ----------------------------------------------------------------------------------------------


def section_class_sketch(
    section: CatalogueSection,
    material: d.Material,
    action: Action = "compression",
    *,
    welded: bool | None = None,
) -> Figure:
    """To-scale idealised outline of an I, SHS, RHS or plate-box section, each plate coloured by
    the class it reaches for ``material`` and ``action``.

    ``section``: an I, SHS or RHS ``CatalogueSection`` (``design.make_plate_box`` works).
    ``material``: a ``design.Material``; the class comes from ``design.element_classes``, so
    mild steel follows IS 800:2026 Table 2 and stainless steel EN 1993-1-4:2025 Tables 7.2 to 7.4.
    The text block gives c/t, the limit of the class reached, epsilon and the table of the standard.
    """
    elements = _class_elements(section, material, action, welded)
    eps, fy = _epsilon(section, material)
    fig = _new_figure()
    with rc_context(_RC):
        gs = fig.add_gridspec(1, 2, width_ratios=[1.25, 1.0], left=0.03, right=0.985,
                              top=0.90, bottom=0.14, wspace=0.04)  # fmt: skip
        ax = fig.add_subplot(gs[0])
        _draw_class_section(ax, section, elements, dimensions=True)
        if _exaggerated(section):
            ax.text(
                0.0, -0.02, "wall thickness drawn thicker than scale", transform=ax.transAxes,
                fontsize=12, color=INK2, ha="left", va="top",
            )  # fmt: skip
        txt = fig.add_subplot(gs[1])
        txt.axis("off")
        txt.set_xlim(0, 1)
        txt.set_ylim(0, 1)
        y = 0.97
        txt.add_patch(
            Rectangle((0.0, y - 0.035), 0.035, 0.045, facecolor=material_colour(material.key),
                      edgecolor="none", transform=txt.transAxes)
        )  # fmt: skip
        txt.text(0.06, y, f"{material_name(material.key)}", fontsize=16, fontweight="bold",
                 va="top")  # fmt: skip
        y -= 0.075
        txt.text(0.0, y, f"{section.designation}   ({action.replace('_', ' ')})", fontsize=14,
                 va="top")  # fmt: skip
        y -= 0.085
        for key in ("flange", "web"):
            el = elements[key]
            cls = el.element_class
            txt.add_patch(
                Rectangle((0.0, y - 0.075), 0.05, 0.075, facecolor=CLASS_COLOURS[cls],
                          edgecolor=INK, linewidth=1.0, transform=txt.transAxes)
            )  # fmt: skip
            txt.text(0.025, y - 0.0375, str(cls), ha="center", va="center", fontsize=13,
                     fontweight="bold", color=_text_on(CLASS_COLOURS[cls]))  # fmt: skip
            limit = (
                f"Class {cls} limit {_fmt_limit(_class_limit(el, cls))}"
                if cls <= 3
                else f"above the Class 3 limit {_fmt_limit(el.limit_class3)}"
            )
            txt.text(0.08, y, f"{el.name}: c/t = {el.ratio:.1f}", fontsize=14, va="top")
            txt.text(0.08, y - 0.058, limit, fontsize=13, va="top", color=INK2)
            y -= 0.17
        section_class = max(e.element_class for e in elements.values())
        txt.text(0.0, y, f"Section class: {section_class}", fontsize=15, fontweight="bold",
                 va="top")  # fmt: skip
        y -= 0.085
        txt.text(0.0, y, f"epsilon = {eps:.3f}   (f_y = {fy:g} N/mm2)", fontsize=13, va="top")
        y -= 0.06
        txt.text(0.0, y, "limits in c/t already include epsilon", fontsize=12, va="top",
                 color=INK2)  # fmt: skip
        y -= 0.07
        tables = list(dict.fromkeys(e.table for e in elements.values()))
        txt.text(
            0.0, y, _wrap("Source: " + "; ".join(tables), 46), fontsize=12, va="top", color=INK2
        )
        _class_legend(fig)
        _source(fig, "idealised section")
    return fig


def _class_limit(el: d.ElementClass, cls: int) -> float | None:
    return {1: el.limit_class1, 2: el.limit_class2, 3: el.limit_class3}[cls]


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def _wrap(text: str, width: int) -> str:
    words, lines, line = text.split(), [], ""
    for word in words:
        if line and len(line) + 1 + len(word) > width:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    if line:
        lines.append(line)
    return "\n".join(lines)


# ----------------------------------------------------------------------------------------------
# 2. Same section, several materials
# ----------------------------------------------------------------------------------------------


def class_comparison(
    section: CatalogueSection,
    materials: Sequence[d.Material],
    action: Action = "compression",
    *,
    welded: bool | None = None,
) -> Figure:
    """The same section drawn once per material, side by side, with c/t against the limits.

    ``materials``: two to four ``design.Material`` (for example E250, 1.4301, 1.4462). Each panel
    is coloured by the class of every plate for that material; the text below lists c/t and the
    Class 1, 2 and 3 limits (epsilon included), so the stricter stainless limits are readable.
    """
    if not materials:
        raise ValueError("at least one material is needed")
    n = len(materials)
    fig = _new_figure()
    with rc_context(_RC):
        gs = fig.add_gridspec(2, n, height_ratios=[1.35, 1.0], left=0.02, right=0.99, top=0.84,
                              bottom=0.13, hspace=0.04, wspace=0.06)  # fmt: skip
        for k, material in enumerate(materials):
            elements = _class_elements(section, material, action, welded)
            eps, fy = _epsilon(section, material)
            ax = fig.add_subplot(gs[0, k])
            _draw_class_section(ax, section, elements, dimensions=False)
            ax.set_title(material_name(material.key), fontsize=16, fontweight="bold", pad=20)
            # material colour as a small bar under the title text
            ax.plot([0.25, 0.75], [1.012, 1.012], transform=ax.transAxes, color=material_colour(
                material.key), lw=5, solid_capstyle="butt", clip_on=False)  # fmt: skip
            tx = fig.add_subplot(gs[1, k])
            tx.axis("off")
            tx.set_xlim(0, 1)
            tx.set_ylim(0, 1)
            y = 0.97
            tx.text(0.02, y, f"f_y = {fy:g} N/mm2,  epsilon = {eps:.3f}", fontsize=13, va="top",
                    color=INK2)  # fmt: skip
            y -= 0.14
            for key in ("flange", "web"):
                el = elements[key]
                tx.text(0.02, y, f"{el.name}:  c/t = {el.ratio:.1f}  (Class {el.element_class})",
                        fontsize=13, va="top", fontweight="bold")  # fmt: skip
                lim = " / ".join(_fmt_limit(v) for v in (el.limit_class1, el.limit_class2,
                                                         el.limit_class3))  # fmt: skip
                tx.text(0.02, y - 0.095, f"limits 1 / 2 / 3:  {lim}", fontsize=13, va="top")
                y -= 0.26
            tx.text(0.02, y, f"section class {max(e.element_class for e in elements.values())}",
                    fontsize=14, va="top", fontweight="bold")  # fmt: skip
        fig.suptitle(f"{section.designation}, {action.replace('_', ' ')}", x=0.5, y=0.99,
                     fontsize=15, va="top")  # fmt: skip
        _class_legend(fig)
        _source(fig, "idealised section")
    return fig


# ----------------------------------------------------------------------------------------------
# 3. Effective width diagram
# ----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class _PlateSpec:
    """One plate for the effective-width drawing; positions are along the plate from edge 0."""

    name: str
    kind: Literal["internal", "outstand"]
    c: float
    t: float
    psi: float | None
    rho: float
    lambda_p: float | None
    k_sigma: float | None
    # origin of the plate on the drawing, unit direction along the plate (support edge first for
    # an outstand, compression edge first for a bent web), thickness direction is the normal
    origin: tuple[float, float]
    direction: tuple[float, float]


def _effective_intervals(
    kind: str, c: float, psi: float | None, rho: float
) -> tuple[list[tuple[float, float]], float]:
    """Effective strips along the plate (EN 1993-1-5 Tables 4.1 and 4.2) and the width ``bc``
    of the compressed part. ``psi`` is None when the plate is not compressed (fully effective)."""
    if psi is None:
        return [(0.0, c)], 0.0
    if kind == "outstand":
        bc = c if psi >= 0 else c / (1 - psi)
        be = rho * bc
        spans = [(0.0, be)]
        if psi < 0:
            spans.append((bc, c))
        return spans, bc
    if psi >= 1 - 1e-9:
        be = rho * c
        return [(0.0, be / 2), (c - be / 2, c)], c
    if psi >= 0:
        be = rho * c
        be1 = 2.0 / (5.0 - psi) * be
        return [(0.0, be1), (c - (be - be1), c)], c
    bc = c / (1 - psi)
    be = rho * bc
    return [(0.0, 0.4 * be), (bc - 0.6 * be, c)], bc


def _plate_specs(
    section: CatalogueSection,
    material: d.Material,
    action: Action,
    welded: bool,
) -> list[_PlateSpec]:
    """Plates of the section with their effective width data, positioned on the outline."""
    big, wide, tf, tw = _dims(section)
    out: list[_PlateSpec] = []
    if material.is_stainless:
        assert material.grade is not None
        eff = en_normal.effective_section(section, material.grade, action=action, welded=welded)
        raw: list[tuple[Any, ...]] = [
            (p.name, p.kind, p.c, p.t, p.psi, p.rho, p.lambda_p, p.k_sigma) for p in eff.plates
        ]
    else:
        if action != "compression":
            raise ValueError("the IS 800 slender-element rule is drawn for compression only")
        raw = []
        for el in d.element_classes(section, material, "compression"):
            be = min(el.c, el.limit_class3 or el.c)
            rho = be / el.c
            names = _is800_instances(section, el.name)
            for nm in names:
                kind = "outstand" if "outstand" in nm else "internal"
                raw.append((nm, kind, el.c, el.t, 1.0, rho, None, None))
    for name, kind, c, t, psi, rho, lam, k in raw:
        origin, direction = _plate_placement(section, name, c, big, wide, tf, tw)
        out.append(_PlateSpec(name, kind, c, t, psi, rho, lam, k, origin, direction))
    return out


def _is800_instances(section: CatalogueSection, name: str) -> list[str]:
    low = name.lower()
    if section.shape == "I":
        if "flange" in low:
            return [
                f"{s} {v} flange outstand" for v in ("top", "bottom") for s in ("left", "right")
            ]
        return ["web"]
    if "flange" in low or "top" in low:
        return ["top flange", "bottom flange"]
    return ["left web", "right web"]


def _plate_placement(
    section: CatalogueSection,
    name: str,
    c: float,
    big: float,
    wide: float,
    tf: float,
    tw: float,
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Start point (centre line) and direction of a plate, by the names of ``en_normal``."""
    low = name.lower()
    top = "top" in low
    left = "left" in low
    if section.shape == "I":
        if "outstand" in low:
            y = (big - tf) / 2 * (1 if top else -1)
            sgn = -1.0 if left else 1.0
            tip = wide / 2
            return (sgn * (tip - c), y), (sgn, 0.0)  # from the support towards the tip
        return (0.0, c / 2), (0.0, -1.0)  # web, compression edge (top) first
    if "flange" in low:
        y = (big - tf) / 2 * (1 if top else -1)
        return (-c / 2, y), (1.0, 0.0)
    x = (wide - tw) / 2 * (-1 if left else 1)
    return (x, c / 2), (0.0, -1.0)


def _strip_polygon(
    spec: _PlateSpec, s0: float, s1: float, thickness: float
) -> list[tuple[float, float]]:
    ox, oy = spec.origin
    dx, dy = spec.direction
    nx, ny = -dy, dx
    h = thickness / 2
    a = (ox + dx * s0, oy + dy * s0)
    b = (ox + dx * s1, oy + dy * s1)
    return [
        (a[0] + nx * h, a[1] + ny * h),
        (b[0] + nx * h, b[1] + ny * h),
        (b[0] - nx * h, b[1] - ny * h),
        (a[0] - nx * h, a[1] - ny * h),
    ]


def effective_width_diagram(
    section: CatalogueSection,
    material: d.Material,
    action: Action = "compression",
    *,
    welded: bool | None = None,
    plate: str | None = None,
) -> Figure:
    """A slender (Class 4) case: ineffective strips hatched on the section, and one plate shown
    with its effective strips, b_eff, rho, lambda_p and the stress distribution.

    Stainless steel: ``en_normal.effective_section`` (EN 1993-1-4:2025 8.2.2(5) with the
    EN 1993-1-5 strips of Tables 4.1 and 4.2, bending iterated by the module). Mild steel: the
    IS 800:2026 slender rule (effective width 37 eps t for an internal element and 13.6 eps t for
    a flange outstand, compression only, taken from the class 3 limits of ``element_classes``),
    shown with equal strips at both edges of an internal plate. ``plate`` names the plate to
    detail (default: the one with the lowest rho). Outstands are drawn with a uniform stress.
    """
    _check_drawable(section)
    w = d.is_plate_box(section) if welded is None else welded
    specs = _plate_specs(section, material, action, w)
    compressed = [p for p in specs if p.psi is not None]
    if not compressed:
        raise ValueError("no plate of this section is compressed for this action")
    if plate is None:
        chosen = min(compressed, key=lambda p: p.rho)
    else:
        found = [p for p in specs if p.name == plate]
        if not found:
            raise ValueError(f"no plate {plate!r}; plates: {[p.name for p in specs]}")
        chosen = found[0]
    big, wide, tf, tw = _dims(section)
    size = max(big, wide)
    colour = material_colour(material.key)
    eps, fy = _epsilon(section, material)

    fig = _new_figure()
    with rc_context(_RC):
        gs = fig.add_gridspec(1, 2, width_ratios=[0.8, 1.35], left=0.02, right=0.985, top=0.90,
                              bottom=0.12, wspace=0.05)  # fmt: skip
        ax = fig.add_subplot(gs[0])
        ax.set_title("Section: ineffective strips hatched", fontsize=15, pad=8)
        for wall in _walls(section):
            ax.add_patch(
                Rectangle((wall.x, wall.y), wall.w, wall.h, facecolor=colour, alpha=0.9,
                          edgecolor=INK, linewidth=1.0, zorder=3)
            )  # fmt: skip
        vis = _vis(max(tf, tw), size)
        for spec in specs:
            spans, _ = _effective_intervals(spec.kind, spec.c, spec.psi, spec.rho)
            # the ineffective part is the complement of the effective strips along 0..c
            edges = [0.0, *[v for s in spans for v in s], spec.c]
            gaps = [(edges[i], edges[i + 1]) for i in range(0, len(edges) - 1, 2)]
            for g0, g1 in gaps:
                if g1 - g0 > 1e-6:
                    ax.add_patch(
                        Polygon(_strip_polygon(spec, g0, g1, vis * 1.02), closed=True,
                                facecolor=SURFACE, edgecolor=INK, hatch="////", linewidth=1.0,
                                zorder=4)
                    )  # fmt: skip
        ax.set_xlim(-wide / 2 - 0.08 * size, wide / 2 + 0.08 * size)
        ax.set_ylim(-big / 2 - 0.16 * size, big / 2 + 0.08 * size)
        ax.set_aspect("equal", adjustable="box")
        ax.axis("off")
        ax.text(0.5, 0.02, f"{section.designation}\n{material_name(material.key)}",
                transform=ax.transAxes, ha="center", va="top", fontsize=13)  # fmt: skip

        # --- plate detail with stress diagram -----------------------------------------------
        right = gs[1].subgridspec(2, 1, height_ratios=[3.2, 1.0], hspace=0.02)
        dt = fig.add_subplot(right[0])
        info = fig.add_subplot(right[1])
        _draw_plate_detail(dt, info, chosen, colour, fy, eps, action)
        _swatch_legend(
            fig,
            [("effective", colour, None), ("ineffective (removed)", SURFACE, "////")],
            y=0.08, x=0.5,
        )  # fmt: skip
        _source(fig, "effective widths per EN 1993-1-4:2025 8.2.2(5)" if material.is_stainless
                else "IS 800:2026 Table 2 and 10.7 (slender elements)")  # fmt: skip
    return fig


def _draw_plate_detail(
    ax: Axes,
    info: Axes,
    spec: _PlateSpec,
    colour: str,
    fy: float,
    eps: float,
    action: str,
) -> None:
    c = spec.c
    spans, bc = _effective_intervals(spec.kind, c, spec.psi, spec.rho)
    psi = 1.0 if spec.psi is None else spec.psi
    height = 0.30 * c  # stress ordinate for f_y, drawing units
    plate_t = 0.045 * c  # plate thickness, exaggerated
    # plate bar: effective strips filled, ineffective hatched
    ax.add_patch(Rectangle((0, -plate_t / 2), c, plate_t, facecolor=SURFACE, edgecolor=INK,
                           hatch="////", linewidth=1.0, zorder=3))  # fmt: skip
    for a, b in spans:
        ax.add_patch(Rectangle((a, -plate_t / 2), b - a, plate_t, facecolor=colour,
                               edgecolor=INK, linewidth=1.0, zorder=4))  # fmt: skip

    # gross stress (dashed outline) and the stress carried by the effective strips (filled)
    def sigma(s: float) -> float:
        if spec.kind == "outstand":
            return 1.0
        return 1.0 - (1.0 - psi) * s / c

    xs = [i * c / 200 for i in range(201)]
    ax.plot(xs, [plate_t / 2 + 0.02 * c + height * sigma(s) for s in xs], color=INK2, lw=1.4,
            ls=(0, (5, 3)), zorder=2)  # fmt: skip
    base = plate_t / 2 + 0.02 * c
    for a, b in spans:
        pts = [(a, base)]
        pts += [
            (a + (b - a) * i / 30, base + height * sigma(a + (b - a) * i / 30)) for i in range(31)
        ]
        pts += [(b, base)]
        ax.add_patch(Polygon(pts, closed=True, facecolor=colour, alpha=0.35, edgecolor=colour,
                             linewidth=1.5, zorder=3))  # fmt: skip
    ax.axhline(base, color=INK2, lw=0.8, zorder=1)
    ax.text(-0.012 * c, base + height, "f_y", ha="right", va="center", fontsize=13)
    ax.text(
        c / 2,
        base + height * 1.12,
        "stress: gross plate (dashed), effective strips (filled)",
        ha="center",
        va="bottom",
        fontsize=12,
        color=INK2,
    )
    # dimension lines under the plate
    y1 = -plate_t / 2 - 0.10 * c
    _dim_line(ax, (0, y1), (c, y1), f"c = {c:.0f} mm", offset=(0, -0.05 * c))
    be_total = sum(b - a for a, b in spans if a < bc or spec.psi is None)
    y2 = y1 - 0.16 * c
    for a, b in spans:
        if b - a > 0.03 * c:
            tag = (
                f"b_eff/2 = {b - a:.0f}"
                if spec.psi == 1.0 and spec.kind == "internal"
                else f"{b - a:.0f}"
            )
            mid = (a + b) / 2
            narrow = b - a < 0.25 * c
            _dim_line(
                ax, (a, y2), (b, y2), tag + " mm",
                offset=((a - mid if a < c / 2 else b - mid) if narrow else 0.0, -0.05 * c),
                ha=("left" if a < c / 2 else "right") if narrow else "center", fontsize=12,
            )  # fmt: skip
    lines = [f"plate: {spec.name},  t = {spec.t:g} mm,  c/t = {c / spec.t:.1f}"]
    if spec.lambda_p is not None:
        lines.append(
            f"lambda_p = {spec.lambda_p:.3f},  k_sigma = {spec.k_sigma:.2f},  psi = {psi:.2f}"
        )
        lines.append(f"rho = {spec.rho:.3f},  b_eff = rho x b_c = {spec.rho * (bc or c):.0f} mm")
    else:
        lines.append(f"slender rule: b_eff = 37 eps t = {be_total:.0f} mm (eps = {eps:.3f})")
        lines.append(f"rho = b_eff / c = {spec.rho:.3f}")
    lines.append(f"{action.replace('_', ' ')}, f_y = {fy:g} N/mm2")
    info.text(0.0, 1.0, "\n".join(lines), ha="left", va="top", fontsize=13, linespacing=1.5)
    info.axis("off")
    ax.set_xlim(-0.08 * c, 1.04 * c)
    ax.set_ylim(y2 - 0.12 * c, base + height * 1.3)
    ax.axis("off")


# ----------------------------------------------------------------------------------------------
# 4. N-M envelopes
# ----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class EnvelopeItem:
    """One design for ``nm_envelopes``: the section and material it was checked with and, when
    available, the ``DesignResult`` (its utilisation and designation go into the label)."""

    section: CatalogueSection
    material: d.Material
    result: d.DesignResult | None = None


def find_section(result: d.DesignResult) -> CatalogueSection:
    """The ``CatalogueSection`` behind a ``DesignResult`` (plate boxes: rebuilt from the label)."""
    if result.origin == "plate box":
        dims = result.designation.removeprefix(d.PLATE_BOX_PREFIX).split("x")
        return d.make_plate_box(float(dims[0]), float(dims[1]), float(dims[2]))
    for s in d._catalogue(d.DEFAULT_CATALOGUE_SHAPES):
        if s.designation == result.designation and s.h == result.depth and s.b == result.width:
            return s
    raise ValueError(f"section {result.designation!r} not found in the catalogue")


def envelope_items(
    requirement: d.Requirement,
    materials: Sequence[d.Material],
    finder: Callable[[d.Material, d.Requirement], d.SearchResult] = d.lightest_catalogue,
) -> list[EnvelopeItem]:
    """The lightest passing design per material for one requirement, ready for ``nm_envelopes``."""
    items: list[EnvelopeItem] = []
    for m in materials:
        best = finder(m, requirement).best
        if best is not None:
            items.append(EnvelopeItem(find_section(best), m, best))
    return items


def nm_envelopes(
    items: Sequence[EnvelopeItem],
    requirement: d.Requirement,
    *,
    normalise: bool = False,
    n_points: int = 25,
) -> Figure:
    """N-M capacity envelopes (``design.capacity_envelope``, compression with major-axis moment)
    of the designs chosen for one requirement, with the load point and each utilisation.

    ``items``: one ``EnvelopeItem`` per material. Absolute axes (M in kN m, N in kN) by default;
    ``normalise=True`` divides each design by its own N_Rd and M_Rd and marks the load point on
    each. ``requirement`` is the load case (tension case C has no compression envelope).
    """
    if requirement.is_tension:
        raise ValueError("the N-M envelope is for compression; case C is tension")
    if not items:
        raise ValueError("no designs to draw")
    fig = _new_figure()
    with rc_context(_RC):
        ax = fig.add_axes((0.085, 0.14, 0.64, 0.76))
        _style_axes(ax, grid="both")
        n_ed, m_ed = requirement.n_ed / 1e3, requirement.m_ed / 1e6
        curves: list[tuple[list[float], list[float], float, float]] = []
        for item in items:
            env = d.capacity_envelope(item.section, item.material, n_points)
            n_rd, m_rd = env[0][0], env[-1][1]
            xs = [m / 1e6 for _, m in env]
            ys = [n / 1e3 for n, _ in env]
            if normalise:
                xs = [x / (m_rd / 1e6) for x in xs]
                ys = [y / (n_rd / 1e3) for y in ys]
            curves.append((xs, ys, n_rd / 1e3, m_rd / 1e6))
        xmax = max(max(c[0]) for c in curves)
        ymax = max(max(c[1]) for c in curves)
        ends: list[tuple[float, float, str]] = []
        for item, (xs, ys, n_rd, m_rd) in zip(items, curves, strict=True):
            col = material_colour(item.material.key)
            ax.plot(xs, ys, color=col, lw=2.6, zorder=3)
            ax.fill_between(xs, ys, color=col, alpha=0.07, zorder=1)
            k = int(len(xs) * 0.55)
            if normalise:
                px, py = m_ed / m_rd, n_ed / n_rd
                ax.plot([px], [py], marker=material_marker(item.material.key), ms=9, mfc=col,
                        mec=SURFACE, mew=2, ls="none", zorder=5)  # fmt: skip
            res = item.result
            label = material_name(item.material.key)
            if res is not None:
                label += f"\n{res.designation}, u = {res.utilisation:.2f}"
            ends.append((xs[k], ys[k], label))
        if not normalise:
            ax.plot([m_ed], [n_ed], marker="o", ms=12, mfc=INK, mec=SURFACE, mew=2, ls="none",
                    zorder=6)  # fmt: skip
            ax.annotate(
                f"load: N = {n_ed:g} kN, M = {m_ed:g} kN m", xy=(m_ed, n_ed),
                xytext=(m_ed + 0.04 * xmax, n_ed + 0.07 * ymax), fontsize=13, color=INK,
                arrowprops={"arrowstyle": "-", "color": INK, "lw": 1.0}, zorder=6,
            )  # fmt: skip
        ax.set_xlim(0, xmax * 1.04)
        ax.set_ylim(0, ymax * 1.08)
        ax.set_xlabel("M / M_Rd" if normalise else "Major-axis moment M (kN m)")
        ax.set_ylabel("N / N_Rd" if normalise else "Axial compression N (kN)")
        # direct labels in a column to the right of the axes, joined to the curves
        top = ymax * 1.0
        ys_lab = _spread([e[1] for e in ends], 0.17 * ymax, 0.1 * ymax, top)
        for (px, py, text), ly, item in zip(ends, ys_lab, items, strict=True):
            col = material_colour(item.material.key)
            ax.annotate(
                text, xy=(px, py), xytext=(xmax * 1.07, ly), textcoords="data", fontsize=13,
                va="center", ha="left", color=INK, annotation_clip=False,
                arrowprops={"arrowstyle": "-", "color": col, "lw": 1.6, "shrinkB": 0},
            )  # fmt: skip
            ax.plot([px], [py], marker=material_marker(item.material.key), ms=8, mfc=col,
                    mec=SURFACE, mew=1.5, ls="none", zorder=4, clip_on=False)  # fmt: skip
        fig.text(0.085, 0.955, _cap(requirement.label) + ": capacity envelope of the "
                 "lightest section per material", fontsize=15, va="center")  # fmt: skip
        _source(fig, "linear N-M interaction of the study for EN 1993-1-4")
    return fig


# ----------------------------------------------------------------------------------------------
# 5, 6. Mass against load, mass ratio
# ----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class MassPoint:
    """The mass of the lightest passing design of one material for one requirement.

    ``case`` is "A", "B", "C" or "D"; ``level`` is kN for A, C and D and kN m for B;
    ``material`` is the ``Material.key`` ("E250", "1.4301", ...); ``mass_per_m`` in kg/m;
    ``method`` is "normal" (EN 1993-1-4 / IS 800) or "csm".
    """

    case: str
    level: float
    material: str
    mass_per_m: float
    method: str = "normal"
    designation: str = ""


def mass_table(
    materials: Sequence[d.Material],
    requirements: Sequence[d.Requirement],
    finder: Callable[[d.Material, d.Requirement], d.SearchResult] = d.lightest_catalogue,
    method: str = "normal",
) -> list[MassPoint]:
    """Mass points from a search (``lightest_catalogue`` or ``lightest_plate_box``); a material
    for which nothing passes is left out."""
    out: list[MassPoint] = []
    for m in materials:
        for r in requirements:
            best = finder(m, r).best
            if best is not None:
                out.append(
                    MassPoint(r.case, r.level, m.key, best.mass_per_m, method, best.designation)
                )
    return out


_CASE_TITLE = {
    "A": "A  axial compression",
    "B": "B  major-axis bending",
    "C": "C  axial tension",
    "D": "D  compression, M = 0.1 m x N",
}


def _load_unit(case: str) -> str:
    return "M_Ed (kN m)" if case == "B" else "N_Ed (kN)"


def mass_vs_load(
    table: Sequence[MassPoint],
    case: str,
    *,
    csm_table: Sequence[MassPoint] | None = None,
    shade_material: str | None = None,
) -> Figure:
    """Mass per metre against load level, one line per material, labelled at the right end.

    ``table``: ``MassPoint`` rows with ``method="normal"`` (rows of other cases are ignored).
    ``csm_table``: optional rows of the CSM design (``method="csm"``), drawn dotted with open
    markers in the colour of the material. ``shade_material``: material key for which the
    saving between the normal method and the CSM is shaded (needs ``csm_table``).
    """
    fig = _new_figure()
    with rc_context(_RC):
        ax = fig.add_axes((0.085, 0.14, 0.72, 0.78))
        _style_axes(ax, grid="y")
        series: dict[str, list[tuple[float, float]]] = {}
        for p in table:
            if p.case == case and p.method == "normal":
                series.setdefault(_norm_key(p.material), []).append((p.level, p.mass_per_m))
        if not series:
            raise ValueError(f"no rows for case {case!r}")
        csm_series: dict[str, list[tuple[float, float]]] = {}
        for p in csm_table or ():
            if p.case == case:
                csm_series.setdefault(_norm_key(p.material), []).append((p.level, p.mass_per_m))
        ends: list[tuple[str, float, float]] = []
        for key in MATERIAL_ORDER:
            if key not in series:
                continue
            pts = sorted(series[key])
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            col = material_colour(key)
            ax.plot(xs, ys, color=col, marker=material_marker(key), ms=9, mfc=col, mec=SURFACE,
                    mew=2, zorder=3)  # fmt: skip
            ends.append((key, xs[-1], ys[-1]))
            if key in csm_series:
                cpts = sorted(csm_series[key])
                cx, cy = [p[0] for p in cpts], [p[1] for p in cpts]
                ax.plot(cx, cy, color=col, ls=(0, (1.2, 2.2)), lw=2.6, marker=material_marker(key),
                        ms=9, mfc=SURFACE, mec=col, mew=2, zorder=3)  # fmt: skip
                if shade_material is not None and _norm_key(shade_material) == key:
                    common = sorted(set(xs) & set(cx))
                    if common:
                        yn = [dict(pts)[x] for x in common]
                        yc = [dict(cpts)[x] for x in common]
                        ax.fill_between(common, yc, yn, color=col, alpha=0.18, zorder=1)
                        mid = len(common) // 2
                        ax.annotate(
                            "CSM saving", xy=(common[mid], (yn[mid] + yc[mid]) / 2),
                            xytext=(common[mid] - 0.12 * (xs[-1] - xs[0]),
                                    yn[mid] + 0.1 * max(ys)), fontsize=13, color=INK,
                            arrowprops={"arrowstyle": "-", "color": INK2, "lw": 1.0},
                        )  # fmt: skip
        ymax = max(e[2] for e in ends)
        ax.set_ylim(0, ymax * 1.12)
        ax.set_xlim(min(p[0] for v in series.values() for p in v) * 0.9,
                    max(p[0] for v in series.values() for p in v) * 1.03)  # fmt: skip
        positions = _spread([e[2] for e in ends], 0.075 * ymax, 0.0, ymax * 1.1)
        x_end = ax.get_xlim()[1]
        for (key, _, y), ly in zip(ends, positions, strict=True):
            ax.annotate(
                material_name(key), xy=(x_end, y), xytext=(x_end + 0.02 * (x_end - ax.get_xlim()[0]), ly),  # noqa: E501
                fontsize=13, va="center", ha="left", color=INK, annotation_clip=False,
                arrowprops={"arrowstyle": "-", "color": material_colour(key), "lw": 1.2, "shrinkA": 0, "shrinkB": 0}  # noqa: E501,
            )  # fmt: skip
        ax.set_xlabel(f"Design load {_load_unit(case)}")
        ax.set_ylabel("Mass per metre (kg/m)")
        title = f"Case {_CASE_TITLE.get(case, case)}: lightest section per material"
        if csm_series:
            title += "  (solid: normal method, dotted: CSM)"
        fig.text(0.085, 0.955, title, fontsize=15, va="center")
        _source(fig, "lightest passing section of the catalogue")
    return fig


def mass_ratio_bars(table: Sequence[MassPoint], method: str = "normal") -> Figure:
    """Mass of each stainless grade relative to mild steel E250 (= 1.0), per case and level.

    One panel per case present in ``table``, one group of bars per level, one bar per stainless
    grade (bars missing where a grade or E250 has no passing design). ``method`` selects the rows
    ("normal" or "csm"); the mild steel reference is always taken from the "normal" rows.
    """
    mild: dict[tuple[str, float], float] = {}
    rows: dict[tuple[str, float, str], float] = {}
    for p in table:
        key = _norm_key(p.material)
        if key == "E250" and p.method == "normal":
            mild[(p.case, p.level)] = p.mass_per_m
        elif key != "E250" and p.method == method:
            rows[(p.case, p.level, key)] = p.mass_per_m
    cases = [c for c in "ABCD" if any(k[0] == c for k in rows)]
    if not cases:
        raise ValueError("no stainless rows for the requested method")
    grades = [k for k in MATERIAL_ORDER if k != "E250" and any(r[2] == k for r in rows)]
    fig = _new_figure()
    with rc_context(_RC):
        ncols = 2 if len(cases) > 1 else 1
        nrows = math.ceil(len(cases) / ncols)
        axes = fig.subplots(nrows, ncols, squeeze=False)
        fig.subplots_adjust(left=0.075, right=0.985, top=0.86, bottom=0.12, hspace=0.5, wspace=0.2)
        flat = [a for row in axes for a in row]
        hatch = "///" if method == "csm" else None
        top = max(
            (v / mild[(c, lv)] for (c, lv, _), v in rows.items() if (c, lv) in mild), default=1.0
        )
        for ax, case in zip(flat, cases, strict=False):
            _style_axes(ax, grid="y")
            levels = sorted({k[1] for k in rows if k[0] == case})
            width = 0.8 / len(grades)
            for gi, g in enumerate(grades):
                for li, lv in enumerate(levels):
                    v = rows.get((case, lv, g))
                    m0 = mild.get((case, lv))
                    if v is None or m0 is None:
                        continue
                    x = li + (gi - (len(grades) - 1) / 2) * width
                    col = material_colour(g)
                    ax.bar(x, v / m0, width * 0.88, color=col if not hatch else SURFACE,
                           edgecolor=col, hatch=hatch, linewidth=1.4 if hatch else 0, zorder=3)  # fmt: skip # noqa: E501
            ax.axhline(1.0, color=INK, lw=1.4, zorder=4)
            ax.set_xticks(range(len(levels)))
            ax.set_xticklabels([f"{lv:g}" for lv in levels])
            ax.set_xlabel(f"Design load {_load_unit(case)}")
            ax.set_ylabel("Mass ratio to E250")
            ax.set_ylim(0, max(1.15, top * 1.08))
            ax.set_title(f"Case {_CASE_TITLE[case]}", fontsize=14, loc="left")
        for ax in flat[len(cases) :]:
            ax.axis("off")
        _swatch_legend(
            fig,
            [(material_name(g), material_colour(g), hatch) for g in grades],
            y=0.955,
        )
        fig.text(0.985, 0.915, "line: mild steel E250 = 1.0", ha="right", fontsize=12, color=INK2)
        _source(fig, "lightest passing section of the catalogue")
    return fig


# ----------------------------------------------------------------------------------------------
# 7. Cumulative cost with break-even
# ----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class CostCurve:
    """Cumulative cost per metre of member (``cost.LifeCycle.cumulative``: index 0 is the initial
    cost, then the running present value year by year).

    ``label`` is unique and is the key into ``break_even``; ``material`` is the material key;
    ``environment`` is "inland" or "coastal" (one panel each); ``text`` is the direct label.
    """

    label: str
    material: str
    environment: str
    cumulative: Sequence[float]
    text: str = ""


def _be_key(year: int | None) -> int:
    return 10**6 if year is None else year


def _fmt_inr(value: float) -> str:
    return f"{value:,.0f}"


def cumulative_cost(
    curves: Sequence[CostCurve],
    break_even: Mapping[str, int | None],
    note: str = "",
) -> Figure:
    """Cumulative cost per metre against years, one panel per environment.

    Mild steel starts lower and steps up at every repaint and inspection; stainless starts higher
    and rises slowly. ``break_even`` maps the ``label`` of a stainless curve to the first year in
    which it is at or below the mild steel curve of its panel (None: not within the life), drawn as
    a labelled vertical line.
    """
    envs = list(dict.fromkeys(c.environment for c in curves))
    if not envs:
        raise ValueError("no curves")
    fig = _new_figure()
    with rc_context(_RC):
        axes = fig.subplots(1, len(envs), squeeze=False, sharey=True)[0]
        fig.subplots_adjust(left=0.095, right=0.97, top=0.86, bottom=0.14, wspace=0.08)
        ymax = max(max(c.cumulative) for c in curves)
        for ax, env in zip(axes, envs, strict=True):
            _style_axes(ax, grid="y")
            here = [c for c in curves if c.environment == env]
            ends: list[tuple[float, float, str, CostCurve]] = []
            life = max(len(c.cumulative) for c in here) - 1
            for c in here:
                yrs = list(range(len(c.cumulative)))
                col = material_colour(c.material)
                ax.step(yrs, c.cumulative, where="post", color=col, lw=2.6, zorder=3)
                ax.plot([0], [c.cumulative[0]], marker=material_marker(c.material), ms=9, mfc=col,
                        mec=SURFACE, mew=2, ls="none", zorder=4, clip_on=False)  # fmt: skip
                ends.append((yrs[-1], c.cumulative[-1], c.text or c.label, c))
            ax.set_xlim(-0.01 * life, 1.22 * life)
            ax.set_xticks(range(0, life + 1, 10 if life <= 50 else 20))
            ax.set_ylim(0, ymax * 1.08)
            pos = _spread([e[1] for e in ends], 0.07 * ymax, 0.0, ymax * 1.05)
            for (x, y, text, _c), ly in zip(ends, pos, strict=True):
                ax.annotate(
                    text, xy=(x, y), xytext=(x + 0.015 * life, ly), fontsize=13, ha="left",
                    va="center", color=INK, annotation_clip=False,
                )  # fmt: skip
            for k_be, c in enumerate(
                sorted(
                    (x for x in here if x.label in break_even),
                    key=lambda x: _be_key(break_even[x.label]),
                )
            ):
                year = break_even.get(c.label)
                if c.label in break_even:
                    if year is not None:
                        col = material_colour(c.material)
                        ax.plot(
                            [year, year],
                            [0, c.cumulative[year]],
                            color=col,
                            lw=1.4,
                            ls=(0, (4, 3)),
                            zorder=2,
                        )
                        ax.annotate(
                            f"{c.material}\nbreak-even year {year}", xy=(year, 0),
                            xytext=(year + (0.015 if k_be % 2 else -0.015) * life, ymax * 0.07),
                            fontsize=13, ha="left" if k_be % 2 else "right", va="center",
                            color=INK,
                        )  # fmt: skip
                        ax.plot([year], [dict(enumerate(c.cumulative))[year]], marker="o", ms=10,
                                mfc=SURFACE, mec=col, mew=2.4, ls="none", zorder=5)  # fmt: skip
                    else:
                        ax.text(
                            0.98,
                            0.04 + 0.07 * k_be,
                            f"{c.text or c.label}: no break-even within {life} years",
                            transform=ax.transAxes,
                            ha="right",
                            fontsize=13,
                            color=INK2,
                        )
            ax.set_xlabel("Time (years)")
            ax.set_title(env.capitalize(), fontsize=15, loc="left")
        axes[0].set_ylabel("Cumulative cost per metre (INR/m, present value)")
        for ax in axes:
            ax.yaxis.set_major_formatter(lambda v, _p: f"{v:,.0f}")
        fig.text(0.095, 0.955, "Cumulative cost per metre of member", fontsize=15, va="center")
        _source(fig, note or "present value, no residual value")
    return fig


# ----------------------------------------------------------------------------------------------
# 8. Cost breakdown
# ----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class CostBreakdown:
    """One bar of ``cost_breakdown_bars``: a design's initial cost and, optionally, its
    life-cycle total (INR per metre when the length used was 1 m)."""

    label: str
    material: str
    initial: cost_mod.InitialCost
    lifecycle_total: float | None = None


def cost_breakdown_bars(initial_costs: Sequence[CostBreakdown], note: str = "") -> Figure:
    """Initial cost split into material, fabrication and protection for each design, with the
    life-cycle total as an outline behind the stacked bar."""
    if not initial_costs:
        raise ValueError("no designs")
    fig = _new_figure()
    with rc_context(_RC):
        ax = fig.add_axes((0.29, 0.15, 0.66, 0.70))
        _style_axes(ax, grid="x")
        n = len(initial_costs)
        ypos = list(range(n))[::-1]
        xmax = max(max(c.initial.total, c.lifecycle_total or 0.0) for c in initial_costs)
        for y, c in zip(ypos, initial_costs, strict=True):
            if c.lifecycle_total is not None:
                ax.barh(y, c.lifecycle_total, height=0.62, facecolor="none", edgecolor=INK,
                        linewidth=1.8, zorder=2)  # fmt: skip
                ax.text(c.lifecycle_total + 0.012 * xmax, y, f"life-cycle {_fmt_inr(c.lifecycle_total)}",  # noqa: E501
                        va="center", ha="left", fontsize=13)  # fmt: skip
            left = 0.0
            for name, value in (
                ("material", c.initial.material),
                ("fabrication", c.initial.fabrication),
                ("protection", c.initial.protection_cost),
            ):
                if value <= 0:
                    continue
                ax.barh(y, value, left=left, height=0.46, color=COST_COLOURS[name],
                        edgecolor=SURFACE, linewidth=1.6, hatch="///" if name == "protection" else None,  # noqa: E501
                        zorder=3)  # fmt: skip
                left += value
            ax.text(0, y + 0.34, f"initial {_fmt_inr(left)}", va="bottom", ha="left", fontsize=13)
            col = material_colour(c.material)
            ax.add_patch(Rectangle((-0.042, y - 0.2), 0.02, 0.4, transform=ax.get_yaxis_transform(),
                                   facecolor=col, edgecolor="none", clip_on=False))  # fmt: skip
        ax.set_yticks(ypos)
        ax.set_yticklabels([c.label for c in initial_costs], fontsize=13)
        ax.tick_params(axis="y", length=0, pad=36)
        ax.set_ylim(-0.6, n - 0.4)
        ax.set_xlim(0, xmax * 1.28)
        ax.set_xlabel("Cost per metre of member (INR/m)")
        ax.xaxis.set_major_formatter(lambda v, _p: f"{v:,.0f}")
        _swatch_legend(
            fig,
            [("material", COST_COLOURS["material"], None),
             ("fabrication and erection", COST_COLOURS["fabrication"], None),
             ("protection", COST_COLOURS["protection"], "///")],
            y=0.945, x=0.57,
        )  # fmt: skip
        fig.text(0.012, 0.945, "Initial cost", fontsize=15, va="center")
        if any(c.lifecycle_total is not None for c in initial_costs):
            fig.text(0.985, 0.885, "outline: life-cycle total", fontsize=13, color=INK2, ha="right")
        _source(fig, note or "cost inputs of docs/comparison/cost-data.md")
    return fig


# ----------------------------------------------------------------------------------------------
# 9. Sensitivity
# ----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class SensitivityRow:
    """One parameter of the tornado: the life-cycle cost ratio stainless / mild steel when the
    parameter is at its low setting and at its high setting (everything else at the base)."""

    parameter: str
    low_label: str
    high_label: str
    ratio_low: float
    ratio_high: float


def sensitivity_bars(rows: Sequence[SensitivityRow], base_ratio: float, note: str = "") -> Figure:
    """Tornado of the life-cycle cost ratio stainless / mild steel.

    Bars run from ``base_ratio`` (solid line) to the ratio at each setting; the dashed line at
    1.0 is equal cost, so a bar that crosses it changes the answer. Rows are sorted by span.
    """
    if not rows:
        raise ValueError("no rows")
    ordered = sorted(rows, key=lambda r: abs(r.ratio_high - r.ratio_low), reverse=True)
    fig = _new_figure()
    with rc_context(_RC):
        ax = fig.add_axes((0.20, 0.15, 0.74, 0.70))
        _style_axes(ax, grid="x")
        n = len(ordered)
        ypos = list(range(n))[::-1]
        lows = [r.ratio_low for r in ordered] + [r.ratio_high for r in ordered] + [base_ratio, 1.0]
        span = max(lows) - min(lows)
        xlo, xhi = min(lows) - 0.28 * span, max(lows) + 0.28 * span
        dark, light = COST_COLOURS["material"], "#a9b4bf"
        for y, r in zip(ypos, ordered, strict=True):
            for val, label, colr in ((r.ratio_low, r.low_label, dark),
                                     (r.ratio_high, r.high_label, light)):  # fmt: skip
                if abs(val - base_ratio) < 1e-9:
                    ax.text(
                        base_ratio + 0.012 * span,
                        y,
                        f"{label}  {val:.2f}  (base)",
                        ha="left",
                        va="center",
                        fontsize=13,
                        zorder=6,
                        bbox={"facecolor": SURFACE, "edgecolor": "none", "pad": 1.5},
                    )
                    continue
                ax.barh(y, val - base_ratio, left=base_ratio, height=0.5, color=colr,
                        edgecolor=SURFACE, linewidth=1.4, zorder=3)  # fmt: skip
                right = val >= base_ratio
                ax.text(
                    val + (0.012 if right else -0.012) * span,
                    y,
                    f"{label}  {val:.2f}",
                    ha="left" if right else "right",
                    va="center",
                    fontsize=13,
                    zorder=6,
                    bbox={"facecolor": SURFACE, "edgecolor": "none", "pad": 1.5},
                )
        ax.axvline(base_ratio, color=INK, lw=1.6, zorder=4)
        ax.axvline(1.0, color=INK2, lw=1.4, ls=(0, (4, 3)), zorder=2)
        ax.text(
            base_ratio,
            n - 0.35,
            f"base {base_ratio:.2f}",
            ha="center",
            va="bottom",
            fontsize=13,
            bbox={"facecolor": SURFACE, "edgecolor": "none", "pad": 1.5},
            zorder=6,
        )
        if abs(1.0 - base_ratio) > 0.12 * span:
            ax.text(
                1.0,
                n - 0.35,
                "equal cost",
                ha="center",
                va="bottom",
                fontsize=13,
                color=INK2,
                bbox={"facecolor": SURFACE, "edgecolor": "none", "pad": 1.5},
                zorder=6,
            )
        ax.set_yticks(ypos)
        ax.set_yticklabels([r.parameter for r in ordered], fontsize=14)
        ax.tick_params(axis="y", length=0, pad=8)
        ax.set_ylim(-0.6, n - 0.1 + 0.4)
        ax.set_xlim(xlo, xhi)
        ax.set_xlabel("Life-cycle cost, stainless steel / mild steel (ratio)")
        _swatch_legend(
            fig, [("low setting", dark, None), ("high setting", light, None)], y=0.945, x=0.57
        )
        fig.text(0.012, 0.945, "Sensitivity of the life-cycle cost ratio", fontsize=15, va="center")
        _source(fig, note or "one parameter varied at a time")
    return fig


# ----------------------------------------------------------------------------------------------
# 10. Class map
# ----------------------------------------------------------------------------------------------


def _section_class(section: CatalogueSection, material: d.Material, action: Action) -> int | None:
    try:
        return max(e.element_class for e in d.element_classes(section, material, action))
    except (NotImplementedError, ValueError):
        return None


def class_map(
    catalogue: Sequence[CatalogueSection],
    materials: Sequence[d.Material],
    action: Action = "compression",
) -> Figure:
    """Heat map of the section class: rows are catalogue sections (one panel per shape group, I,
    SHS and RHS, ordered by mass), columns are materials.

    The colour is the class of the least favourable plate (``design.element_classes``); a white
    cell means the section could not be classified. Shows where stainless steel becomes Class 3 or
    4 while mild steel stays Class 1 or 2 (and the reverse for the thin-walled hollow sections).
    """
    groups: list[tuple[str, list[CatalogueSection]]] = []
    for shape, label in (("I", "Rolled I"), ("SHS", "SHS"), ("RHS", "RHS")):
        rows = sorted((s for s in catalogue if s.shape == shape), key=lambda s: s.mass_per_m)
        if rows:
            groups.append((label, rows))
    if not groups or not materials:
        raise ValueError("no sections or materials to map")
    fig = _new_figure()
    with rc_context(_RC):
        axes = fig.subplots(
            1, len(groups), squeeze=False, gridspec_kw={"width_ratios": [1.0] * len(groups)}
        )[0]
        fig.subplots_adjust(left=0.115, right=0.99, top=0.74, bottom=0.12, wspace=0.55)
        for ax, (label, rows) in zip(axes, groups, strict=True):
            for j, m in enumerate(materials):
                for i, s in enumerate(rows):
                    cls = _section_class(s, m, action)
                    if cls is None:
                        continue
                    ax.add_patch(Rectangle((j, i), 1, 1, facecolor=CLASS_COLOURS[cls],
                                           edgecolor=SURFACE, linewidth=0.5))  # fmt: skip
            ax.set_xlim(0, len(materials))
            ax.set_ylim(len(rows), 0)
            ax.set_aspect("auto")
            ax.xaxis.tick_top()
            ax.set_xticks([j + 0.5 for j in range(len(materials))])
            ax.set_xticklabels(
                [m.key for m in materials],
                fontsize=12,
                rotation=50,
                ha="left",
                rotation_mode="anchor",
            )
            step = max(1, len(rows) // 6)
            ticks = list(range(0, len(rows), step))
            ax.set_yticks([i + 0.5 for i in ticks])
            ax.set_yticklabels([_short_designation(rows[i]) for i in ticks], fontsize=12)
            ax.tick_params(length=0, pad=12, axis="x")
            ax.tick_params(length=0, axis="y")
            for side in ax.spines.values():
                side.set_visible(False)
            ax.set_title(label, fontsize=15, pad=72, loc="left")
            for j, m in enumerate(materials):
                ax.plot([j + 0.12, j + 0.88], [-0.015 * len(rows)] * 2, color=material_colour(m.key),  # noqa: E501
                        lw=4, solid_capstyle="butt", clip_on=False, transform=ax.transData)  # fmt: skip # noqa: E501
        fig.text(
            0.008, 0.43, "Sections by mass, light to heavy", rotation=90, va="center", fontsize=14
        )
        _swatch_legend(
            fig,
            [(f"{CLASS_NAMES[k]}", CLASS_COLOURS[k], None) for k in (1, 2, 3, 4)],
            y=0.945, x=0.5,
        )  # fmt: skip
        fig.text(0.012, 0.045, f"class of the least favourable plate, {action.replace('_', ' ')}",
                 fontsize=12, color=INK2)  # fmt: skip
        _source(fig, "idealised sections, catalogue of SP 6(1) and IS 4923")
    return fig


def _short_designation(s: CatalogueSection) -> str:
    if s.shape == "I":
        return s.designation
    return s.designation.replace(".0", "").replace(" x ", "x")


# ----------------------------------------------------------------------------------------------
# 11. CSM saving against slenderness
# ----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class SavingPoint:
    """One design for ``saving_vs_slenderness``.

    ``slenderness`` is lambda_p,cs of the governing plate (or c/(t eps)); ``saving`` is the mass
    saving of the CSM design over the normal method as a fraction (0.12 is 12 %); ``material`` is
    the material key.
    """

    material: str
    slenderness: float
    saving: float
    label: str = ""


def saving_vs_slenderness(
    csm_table: Sequence[SavingPoint], *, slenderness_label: str = "Plate slenderness lambda_p,cs"
) -> Figure:
    """CSM mass saving over the normal method against section slenderness: one point per design
    and load case, one colour and marker shape per material (labelled at the right, no legend
    box). Points are not joined: each belongs to a different section and load."""
    if not csm_table:
        raise ValueError("no points")
    fig = _new_figure()
    with rc_context(_RC):
        ax = fig.add_axes((0.085, 0.14, 0.70, 0.78))
        _style_axes(ax, grid="both")
        by_mat: dict[str, list[SavingPoint]] = {}
        for p in csm_table:
            by_mat.setdefault(_norm_key(p.material), []).append(p)
        ymax = max(p.saving for p in csm_table) * 100
        ymin = min(0.0, min(p.saving for p in csm_table) * 100 * 1.1)
        keys = [k for k in MATERIAL_ORDER if k in by_mat]
        for key in keys:
            pts = by_mat[key]
            col = material_colour(key)
            ax.plot(
                [p.slenderness for p in pts],
                [p.saving * 100 for p in pts],
                ls="none",
                marker=material_marker(key),
                ms=10,
                mfc=col,
                mec=SURFACE,
                mew=1.5,
                alpha=0.9,
                zorder=3,
            )
        xmax = max(p.slenderness for p in csm_table)
        ax.set_xlim(0, xmax * 1.04)
        ax.set_ylim(ymin, ymax * 1.08 + 1)
        ax.axhline(0, color=INK2, lw=1.0)
        # one label per material in a column at the right, marker beside the text
        ytop = 0.95
        for i, key in enumerate(keys):
            yy = ytop - i * 0.075
            ax.plot(
                [1.035],
                [yy],
                transform=ax.transAxes,
                marker=material_marker(key),
                ms=10,
                mfc=material_colour(key),
                mec=SURFACE,
                mew=1.5,
                ls="none",
                clip_on=False,
            )
            ax.text(1.055, yy, material_name(key), transform=ax.transAxes, va="center", fontsize=13)
        ax.set_xlabel(slenderness_label + " (-)")
        ax.set_ylabel("Mass saving of CSM over the normal method (%)")
        fig.text(0.085, 0.955, "CSM saving against slenderness", fontsize=15, va="center")
        _source(fig, "continuous strength method, EN 1993-1-4 Annex")
    return fig


# ----------------------------------------------------------------------------------------------
# Demo: every figure from real data
# ----------------------------------------------------------------------------------------------

DEFAULT_OUTDIR = Path(__file__).resolve().parents[3] / "docs" / "comparison" / "figures"


def _cost_designs(
    materials: Sequence[d.Material], requirement: d.Requirement
) -> tuple[list[cost_mod.DesignCase], dict[str, d.DesignResult]]:
    cases: list[cost_mod.DesignCase] = []
    chosen: dict[str, d.DesignResult] = {}
    for m in materials:
        best = d.lightest_catalogue(m, requirement).best
        if best is None:
            continue
        for env in ("inland", "coastal"):
            if m.is_stainless:
                key, protection = m.key, "none"
            else:
                key, protection = "mild_e250", "paint"
            label = f"{material_name(m.key)}, {env}"
            cases.append(
                cost_mod.DesignCase(
                    label, key, best.mass_per_m, best.surface_area_per_m,
                    protection, env,  # type: ignore[arg-type]
                )
            )  # fmt: skip
            chosen[label] = best
    return cases, chosen


def demo_all(outdir: str | Path = DEFAULT_OUTDIR) -> list[Path]:
    """Build every figure from real data and write PNG and SVG files into ``outdir``.

    Figure 5 draws CSM lines and figure 11 needs CSM data only when
    ``stainless_csm.comparison.csm_design`` exists; otherwise they are drawn without it or
    skipped. Returns the PNG paths."""
    out: list[Path] = []

    def emit(fig: Figure, stem: str) -> None:
        out.append(save(fig, stem, outdir)[0])

    mild = d.mild_steel()
    s1, s4 = d.stainless("1.4301"), d.stainless("1.4462")
    mats = d.study_materials()
    catalogue = {s.designation: s for s in load_catalogue(("I",))}
    i_section = catalogue["ISMB 250"]
    rhs = next(
        s for s in load_catalogue(("SHS", "RHS")) if s.designation.startswith("150.0 x 150.0 x 5.0")
    )
    box = d.make_plate_box(400, 300, 4)

    emit(section_class_sketch(i_section, s4), "01_section_class_i_1-4462")
    emit(section_class_sketch(box, s1), "01_section_class_box_1-4301")
    emit(class_comparison(i_section, (mild, s1, s4)), "02_class_comparison_i")
    emit(class_comparison(rhs, (mild, s1, s4)), "02_class_comparison_shs")
    emit(effective_width_diagram(box, s1), "03_effective_width_box_1-4301")
    emit(effective_width_diagram(box, mild), "03_effective_width_box_e250")

    requirement = d.Requirement("D", 1000)
    emit(nm_envelopes(envelope_items(requirement, (mild, s1, s4)), requirement),
         "04_nm_envelopes_case_d")  # fmt: skip

    requirements = [d.Requirement("A", lv) for lv in d.LEVELS_KN]
    requirements += [d.Requirement("B", lv) for lv in d.LEVELS_KNM]
    requirements += [d.Requirement("C", lv) for lv in d.LEVELS_KN]
    requirements += [d.Requirement("D", lv) for lv in d.LEVELS_KN]
    table = mass_table(mats, requirements)
    csm_table = _csm_mass_table(mats, requirements)
    for case in "ABCD":
        emit(mass_vs_load(table, case), f"05_mass_vs_load_case_{case.lower()}")
    if csm_table:
        emit(
            mass_vs_load(table, "A", csm_table=csm_table, shade_material="1.4462"),
            "05_mass_vs_load_case_a_csm",
        )
    emit(mass_ratio_bars(table), "06_mass_ratio_bars")

    req_cost = d.Requirement("A", 1000)
    designs, _chosen = _cost_designs((mild, s1, s4), req_cost)
    labels = [c.label for c in designs]
    pairs = [(f"{material_name('E250')}, {e}", f"{material_name(g)}, {e}")
             for e in ("inland", "coastal") for g in ("1.4301", "1.4462")]  # fmt: skip
    matrix = cost_mod.run_matrix(designs, pairs)
    life = cost_mod.design_lives()[1]
    rate = cost_mod.discount_rates()[0]
    note = f"base prices, discount rate {rate:.1%}, {life} years, per metre of member"
    curves: list[CostCurve] = []
    be: dict[str, int | None] = {}
    for lab in labels:
        row = matrix.row(lab, "base", rate, life)
        curves.append(
            CostCurve(lab, row.design.material_key, row.design.environment,
                      row.life_cycle.cumulative, _norm_key(row.design.material_key))
        )  # fmt: skip
    for b in matrix.break_even:
        if b.scenario == "base" and abs(b.discount_rate - rate) < 1e-12 and b.years == life:
            be[b.stainless_label] = b.year
    emit(cumulative_cost(curves, be, note), "07_cumulative_cost")

    bars = [
        CostBreakdown(lab, row.design.material_key, row.initial, row.life_cycle.total)
        for lab in labels
        for row in (matrix.row(lab, "base", rate, life),)
        if lab.endswith("coastal")
    ]
    emit(cost_breakdown_bars(bars, note), "08_cost_breakdown")
    emit(*_sensitivity_figure(matrix))

    emit(class_map(_full_catalogue(), mats), "10_class_map")
    pts = _csm_saving_points(mats, requirements)
    if pts:
        emit(saving_vs_slenderness(pts), "11_csm_saving_vs_slenderness")
    return out


def _full_catalogue() -> list[CatalogueSection]:
    return [*load_catalogue(("I",)), *load_catalogue(("SHS", "RHS"))]


def _sensitivity_figure(matrix: cost_mod.Matrix) -> tuple[Figure, str]:
    mild_lab, st_lab = "Mild steel E250, coastal", "1.4301 (304), coastal"
    mild_in, st_in = "Mild steel E250, inland", "1.4301 (304), inland"

    def ratio(sc: str, r: float, yrs: int, a: str = mild_lab, b: str = st_lab) -> float:
        return (
            matrix.row(b, sc, r, yrs).life_cycle.total / matrix.row(a, sc, r, yrs).life_cycle.total
        )

    low_r, base_r, high_r = cost_mod.discount_rates()
    lives = cost_mod.design_lives()
    life = lives[0]
    rows = [
        SensitivityRow("Price set", "low prices", "high prices",
                       ratio("low", base_r, life), ratio("high", base_r, life)),
        SensitivityRow("Discount rate", f"{low_r:.1%}", f"{high_r:.0%}",
                       ratio("base", low_r, life), ratio("base", high_r, life)),
        SensitivityRow("Design life", f"{lives[0]} years", f"{lives[1]} years",
                       ratio("base", base_r, lives[0]), ratio("base", base_r, lives[1])),
        SensitivityRow("Environment", "inland", "coastal",
                       ratio("base", base_r, life, mild_in, st_in), ratio("base", base_r, life)),
    ]  # fmt: skip
    fig = sensitivity_bars(
        rows,
        ratio("base", base_r, life),
        f"1.4301 against E250, base: coastal, {base_r:.0%}, {life} years, base prices",
    )
    return fig, "09_sensitivity"


# --- optional CSM data ------------------------------------------------------------------------


def _csm_module() -> Any | None:
    try:
        import importlib

        return importlib.import_module("stainless_csm.comparison.csm_design")
    except ImportError:
        return None


def _csm_mass_table(
    materials: Sequence[d.Material], requirements: Sequence[d.Requirement]
) -> list[MassPoint]:
    """CSM mass points when ``csm_design.lightest_catalogue_csm`` exists; otherwise empty."""
    mod = _csm_module()
    finder = getattr(mod, "lightest_catalogue_csm", None) if mod is not None else None
    if finder is None:
        return []
    return mass_table([m for m in materials if m.is_stainless], requirements, finder, "csm")


def _csm_saving_points(
    materials: Sequence[d.Material], requirements: Sequence[d.Requirement]
) -> list[SavingPoint]:
    """Saving of the CSM design over the normal method against lambda_p,cs of the CSM section
    (``csm_design.csm_gain_table``, catalogue and plate box); empty without ``csm_design``."""
    mod = _csm_module()
    table = getattr(mod, "csm_gain_table", None) if mod is not None else None
    if table is None:
        return []
    out: list[SavingPoint] = []
    reqs = [r for r in requirements if not r.is_tension]
    for row in table([m for m in materials if m.is_stainless], reqs):
        res = row.csm
        if row.saving_pct is None or res is None or res.lambda_p_cs is None:
            continue
        out.append(
            SavingPoint(
                row.material, res.lambda_p_cs, row.saving_pct / 100.0, row.csm_section or ""
            )
        )
    return out


if __name__ == "__main__":  # pragma: no cover
    for path in demo_all():
        print(path)


__all__ = [
    "CLASS_COLOURS",
    "MATERIAL_COLOURS",
    "MATERIAL_MARKERS",
    "SOURCE_LINE",
    "CostBreakdown",
    "CostCurve",
    "EnvelopeItem",
    "MassPoint",
    "SavingPoint",
    "SensitivityRow",
    "class_comparison",
    "class_map",
    "cost_breakdown_bars",
    "cumulative_cost",
    "demo_all",
    "effective_width_diagram",
    "envelope_items",
    "find_section",
    "mass_ratio_bars",
    "mass_table",
    "mass_vs_load",
    "material_colour",
    "nm_envelopes",
    "save",
    "saving_vs_slenderness",
    "section_class_sketch",
    "sensitivity_bars",
]
