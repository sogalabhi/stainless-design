"""Figures of the normal method against the CSM report (stainless steel only).

Same drawing helpers as ``figures`` (palette, axes style, section sketches, effective-width
diagram), with the source line changed to the stainless-only scope: EN 1993-1-4:2025, 8.2 (normal
method) against Annex B (CSM), cross-section level. No mild steel, no cost.

New here: the mass against load figure with the CSM (best-of and pure) next to the normal method,
the N-M interaction of the CSM (B.6.4) next to the 8.2.9 envelope of the same section, the
signature curve of the finite strip method against the plate value of B.9, and the secant modulus
of 9.1 and 9.2. ``demo_all`` writes the set to ``docs/comparison/figures_csm``.
"""

from __future__ import annotations

import json
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from matplotlib import rc_context
from matplotlib.figure import Figure

from stainless_csm import services
from stainless_csm.buckling.signature import BucklingResult, run_buckling
from stainless_csm.comparison import csm_design as cd
from stainless_csm.comparison import design as d
from stainless_csm.comparison import figures as f
from stainless_csm.comparison.sections import CatalogueSection, load_catalogue
from stainless_csm.core.enums import SectionType
from stainless_csm.csm.combined import CombinedInput, check_combined
from stainless_csm.csm.deflection import secant_modulus
from stainless_csm.csm.slenderness import PlateElement, plate_critical_stress
from stainless_csm.data.repository import strain_hardening_exponent_for
from stainless_csm.sections.templates import Fabrication, ISection

SOURCE_LINE_CSM = "cross-section level; EN 1993-1-4:2025, 8.2 (normal method) and Annex B (CSM)"
DEFAULT_OUTDIR = Path(__file__).resolve().parents[3] / "docs" / "comparison" / "figures_csm"
DEFAULT_RESULTS = (
    Path(__file__).resolve().parents[3] / "docs" / "comparison" / "results" / "results.json"
)

# Grades drawn in the mass figure: one austenitic and one duplex. The other two give the same
# sections as these two (same f_y), so they add lines on top of lines.
GRADES_SHOWN: tuple[str, ...] = ("1.4301", "1.4462")


@contextmanager
def _stainless_source() -> Iterator[None]:
    """Draw with the stainless-only source line (``figures._source`` reads the module value)."""
    old = f.SOURCE_LINE
    f.SOURCE_LINE = SOURCE_LINE_CSM
    try:
        yield
    finally:
        f.SOURCE_LINE = old


def _source(fig: Figure, extra: str = "") -> None:
    with _stainless_source():
        f._source(fig, extra)


# ----------------------------------------------------------------------------------------------
# Data
# ----------------------------------------------------------------------------------------------


def load_results(path: str | Path = DEFAULT_RESULTS) -> dict[str, Any]:
    """The ``results.json`` of the study (read only)."""
    with open(path, encoding="utf-8") as fh:
        data: dict[str, Any] = json.load(fh)
    return data


def mass_rows(results: Mapping[str, Any]) -> dict[str, dict[str, list[f.MassPoint]]]:
    """``{family: {method: [MassPoint]}}`` from ``results['mass_points']`` for cases A, B and D.

    Methods: ``normal`` (EN 1993-1-4 normal method), ``csm`` (best-of: CSM with the fall-back
    and the better-of rule) and ``csm_pure`` (raw CSM). Mild steel rows are dropped.
    """
    out: dict[str, dict[str, list[f.MassPoint]]] = {}
    for family, by_method in results["mass_points"].items():
        out[family] = {}
        for method, rows in by_method.items():
            out[family][method] = [
                f.MassPoint(
                    r["case"], r["level"], r["material"], r["mass_per_m"], r["method"],
                    r["designation"],
                )
                for r in rows
                if f._norm_key(r["material"]) != "E250" and r["case"] in ("A", "B", "D")
            ]  # fmt: skip
    return out


def saving_rows(
    results: Mapping[str, Any], grades: Sequence[str] = GRADES_SHOWN
) -> list[f.SavingPoint]:
    """Saving points (best-of CSM over the normal method) of cases A, B and D for the grades
    given (the other two grades have the same sections and savings)."""
    return [
        f.SavingPoint(p["material"], p["slenderness"], p["saving"], p["label"])
        for p in results["saving_points"]
        if p["case"] in ("A", "B", "D") and p["material"] in grades
    ]


# ----------------------------------------------------------------------------------------------
# (a) Mass against load, normal method against CSM
# ----------------------------------------------------------------------------------------------

_FAMILY_TITLE = {"catalogue": "Catalogue sections", "plate box": "Fabricated boxes"}


def mass_vs_load_csm(rows: Mapping[str, Mapping[str, Sequence[f.MassPoint]]], case: str) -> Figure:
    """Mass per metre against load, one panel per section family.

    Solid line: normal method (8.2). Dotted line with open markers: CSM best-of (the sizing the
    study uses). A cross marks a level where the pure CSM is heavier than the best-of.
    """
    fig = f._new_figure()
    families = [fam for fam in ("catalogue", "plate box") if fam in rows]
    with rc_context(f._RC):
        axes = [fig.add_axes((0.075 + 0.485 * i, 0.14, 0.415, 0.68)) for i in range(len(families))]
        for ax, family in zip(axes, families, strict=True):
            f._style_axes(ax, grid="y")
            by = rows[family]
            ymax = 0.0
            for g in GRADES_SHOWN:
                col = f.material_colour(g)
                series: dict[str, dict[float, float]] = {}
                for method in ("normal", "csm", "csm_pure"):
                    series[method] = {
                        p.level: p.mass_per_m
                        for p in by.get(method, ())
                        if p.case == case and p.material == g
                    }
                xs = sorted(series["normal"])
                if not xs:
                    continue
                ax.plot(xs, [series["normal"][x] for x in xs], color=col, lw=2.4,
                        marker=f.material_marker(g), ms=8, mfc=col, mec=f.SURFACE, mew=1.5,
                        zorder=3)  # fmt: skip
                cx = sorted(series["csm"])
                ax.plot(cx, [series["csm"][x] for x in cx], color=col, ls=(0, (1.2, 2.2)),
                        lw=2.6, marker=f.material_marker(g), ms=8, mfc=f.SURFACE, mec=col,
                        mew=2, zorder=4)  # fmt: skip
                worse = [x for x in cx if series["csm_pure"].get(x, 0.0) > series["csm"][x] + 1e-9]
                if worse:
                    ax.plot(worse, [series["csm_pure"][x] for x in worse], ls="none", marker="x",
                            ms=11, mew=2.6, color=f.INK, zorder=6)  # fmt: skip
                ymax = max(ymax, max(series["normal"].values()))
            ax.set_ylim(0, ymax * 1.08)
            ax.set_xlabel(f"Design load {f._load_unit(case)}")
            ax.set_ylabel("Mass per metre (kg/m)")
            ax.set_title(_FAMILY_TITLE.get(family, family), fontsize=14, loc="left")
        f._swatch_legend(
            fig, [(f.material_name(g), f.material_colour(g), None) for g in GRADES_SHOWN],
            y=0.955,
        )  # fmt: skip
        fig.text(0.075, 0.89, "solid: normal method (8.2)   dotted, open markers: CSM best-of   "
                 "x: pure CSM heavier than the best-of", fontsize=13, color=f.INK2)  # fmt: skip
        _source(fig, f"case {f._CASE_TITLE[case]}; lightest passing section")
    return fig


# ----------------------------------------------------------------------------------------------
# (b) Saving against slenderness
# ----------------------------------------------------------------------------------------------


def saving_vs_slenderness_csm(points: Sequence[f.SavingPoint]) -> Figure:
    """``figures.saving_vs_slenderness`` with the stainless-only source line."""
    with _stainless_source():
        return f.saving_vs_slenderness(points)


# ----------------------------------------------------------------------------------------------
# (c) Class sketches and effective widths (stainless only)
# ----------------------------------------------------------------------------------------------


def class_sketch_stainless(section: CatalogueSection, grade: str) -> Figure:
    with _stainless_source():
        return f.section_class_sketch(section, d.stainless(grade))


def class_comparison_stainless(section: CatalogueSection, grades: Sequence[str]) -> Figure:
    with _stainless_source():
        return f.class_comparison(section, tuple(d.stainless(g) for g in grades))


def effective_width_stainless(section: CatalogueSection, grade: str) -> Figure:
    with _stainless_source():
        return f.effective_width_diagram(section, d.stainless(grade))


# ----------------------------------------------------------------------------------------------
# (d) N-M interaction: CSM (B.6.4) against the normal method (8.2.9)
# ----------------------------------------------------------------------------------------------


def csm_interaction(
    section: CatalogueSection, material: d.Material, n_points: int = 41
) -> list[tuple[float, float]]:
    """(N in N, M in N mm) boundary of the CSM for compression with major-axis bending (B.6.4),
    from (N_csm,Rd, 0) to (0, M_csm,y,Rd).

    N_csm,Rd (B.6.2) and M_csm,y,Rd (B.6.3) come from the same engine calls as ``csm_design``;
    M_N,csm,y,Rd of B.6.4.1 or B.6.4.2 is read from ``check_combined`` at each N. A point where
    the engine gives no capacity (N_csm >= 1 under B.21) is drawn at zero moment.
    """
    assert material.grade is not None
    model = cd._model(material.grade.designation)
    gamma = material.gamma_m0
    stype = cd._section_type(section)
    comp = services.run_compression(
        model, services.CompressionForm(cd._deformation(section, "compression"), section.area_mm2,
                                        gamma)
    )  # fmt: skip
    bend = cd._bending_fast(section, stype, model, cd._deformation(section, "bending"), gamma)
    n_rd, m_rd = comp.result.resistance, bend.m_rd
    lam = comp.deformation.slenderness.slenderness
    is_i = stype is SectionType.I_SECTION
    out: list[tuple[float, float]] = [(n_rd, 0.0)]
    for k in range(1, n_points - 1):
        n = n_rd * (1.0 - k / (n_points - 1))
        res = check_combined(
            CombinedInput(
                section_type=stype, n_ed=n, m_y_ed=1.0, m_z_ed=0.0, n_rd=n_rd, lambda_p_cs=lam,
                m_y_rd=m_rd, m_z_rd=None, area=section.area_mm2, b=cd._require(section.b),
                h=None if is_i else cd._require(section.h),
                t=cd._require(section.tf if is_i else section.t),
            )
        )  # fmt: skip
        out.append((n, max(res.m_n_y_rd or 0.0, 0.0)))
    out.append((0.0, m_rd))
    return out


def nm_csm_vs_normal(
    panels: Sequence[tuple[CatalogueSection, d.Material, str]],
    load: tuple[float, float] | None = None,
) -> Figure:
    """N-M envelopes of CSM (B.6.4) and normal method (8.2.9) for the same section, one panel per
    entry ``(section, material, label)``. ``load`` is (N kN, M kN m), drawn as a point."""
    fig = f._new_figure()
    n = len(panels)
    with rc_context(f._RC):
        axes = [fig.add_axes((0.075 + 0.485 * i, 0.14, 0.415, 0.68)) for i in range(n)]
        for ax, (section, material, label) in zip(axes, panels, strict=True):
            f._style_axes(ax, grid="both")
            col = f.material_colour(material.key)
            normal = d.capacity_envelope(section, material, 41)
            csm = csm_interaction(section, material, 41)
            nx = [m / 1e6 for _, m in normal]
            ny = [v / 1e3 for v, _ in normal]
            cx = [m / 1e6 for _, m in csm]
            cy = [v / 1e3 for v, _ in csm]
            ax.fill([*cx, 0.0], [*cy, 0.0], color=col, alpha=0.10, zorder=1)
            ax.plot(nx, ny, color=f.INK2, lw=2.4, zorder=3)
            ax.plot(cx, cy, color=col, lw=2.6, ls=(0, (1.2, 2.2)), zorder=4)
            if load is not None:
                ax.plot([load[1]], [load[0]], marker="o", ms=11, mfc=f.INK, mec=f.SURFACE,
                        mew=2, ls="none", zorder=6)  # fmt: skip
                ax.annotate(f"load N = {load[0]:g} kN, M = {load[1]:g} kN m",
                            xy=(load[1], load[0]),
                            xytext=(0.08 * max(cx), load[0] * 0.35),
                            fontsize=12, color=f.INK,
                            arrowprops={"arrowstyle": "-", "color": f.INK, "lw": 1.0})  # fmt: skip
            ax.set_xlim(0, max(max(nx), max(cx)) * 1.06)
            ax.set_ylim(0, max(max(ny), max(cy)) * 1.10)
            ax.set_xlabel("Major-axis moment M (kN m)")
            ax.set_ylabel("Axial compression N (kN)")
            ax.set_title(label, fontsize=14, loc="left")
        fig.text(0.075, 0.93, "solid grey: normal method, 8.2.9      dotted, coloured: CSM, B.6.4",
                 fontsize=14, va="center")  # fmt: skip
        _source(fig, "section is the same for both curves; no member buckling")
    return fig


# ----------------------------------------------------------------------------------------------
# (e) Signature curve of the finite strip method against the plate value of B.9
# ----------------------------------------------------------------------------------------------

E_SIGNATURE = 200_000.0
NU_SIGNATURE = 0.3
SIGNATURE_SECTION = ISection(300, 200, 4, 6, Fabrication.ROLLED, r=0)


def lowest_plate_value(h: float, tw: float, tf: float, b: float) -> tuple[float, str]:
    """Lowest Formula (B.9) value of the plates of a doubly symmetric I-section in compression
    on sharp centre-line flat widths: web h - 2 t_f (k = 4), outstand (b - t_w) / 2 (k = 0.43).
    Returns (N/mm2, plate name)."""
    web = plate_critical_stress(PlateElement("web", h - 2 * tf, tw, 4.0), E_SIGNATURE, NU_SIGNATURE)
    fl = plate_critical_stress(
        PlateElement("flange", (b - tw) / 2, tf, 0.43), E_SIGNATURE, NU_SIGNATURE
    )
    return (web, "web") if web <= fl else (fl, "flange outstand")


def signature_curve(result: BucklingResult | None = None, plate_value: float | None = None,
                    ) -> Figure:  # fmt: skip
    """Signature curve of the 300 x 200 x 4 x 6 I-section in compression: critical stress against
    half-wavelength (log axis), the first local-scale minimum (sigma_cr,cs of B.5.2(2)) and the
    lowest plate value of Formula (B.9) as a horizontal line."""
    s = SIGNATURE_SECTION
    res = result or run_buckling(s, E_SIGNATURE, NU_SIGNATURE)
    plate, plate_name = lowest_plate_value(s.h, s.tw, s.tf, s.b)
    if plate_value is not None:
        plate = plate_value
    assert res.sigma_cr_cs is not None and res.half_wavelength_cs is not None
    fig = f._new_figure()
    col = f.material_colour("1.4301")
    with rc_context(f._RC):
        ax = fig.add_axes((0.085, 0.14, 0.88, 0.76))
        f._style_axes(ax, grid="both")
        ax.plot(res.half_wavelengths, res.critical_stresses, color=col, lw=2.6, zorder=3)
        ax.set_xscale("log")
        ax.axhline(plate, color=f.INK2, lw=1.8, ls=(0, (5, 3)), zorder=2)
        ax.axvline(res.local_scale_limit, color=f.AXIS, lw=1.2, ls=(0, (2, 3)), zorder=2)
        ax.plot([res.half_wavelength_cs], [res.sigma_cr_cs], marker="o", ms=11, mfc=col,
                mec=f.SURFACE, mew=2, ls="none", zorder=5)  # fmt: skip
        ax.annotate(
            f"finite strip: sigma_cr,cs = {res.sigma_cr_cs:.1f} N/mm2\n"
            f"at half-wavelength {res.half_wavelength_cs:.0f} mm",
            xy=(res.half_wavelength_cs, res.sigma_cr_cs), xytext=(200, 600), fontsize=13,
            color=f.INK, arrowprops={"arrowstyle": "-", "color": f.INK, "lw": 1.0},
        )  # fmt: skip
        ax.annotate(
            f"Formula (B.9), lowest plate\n({plate_name}, k = 4): {plate:.1f} N/mm2",
            xy=(6000, plate), xytext=(3500, 420), fontsize=13, color=f.INK,
            arrowprops={"arrowstyle": "-", "color": f.INK2, "lw": 1.0},
        )  # fmt: skip
        ax.text(res.local_scale_limit * 1.06, 960,
                f"local scale limit, 3 x widest plate = {res.local_scale_limit:.0f} mm",
                fontsize=12, color=f.INK2, va="top")  # fmt: skip
        ax.set_ylim(0, 1000)
        ax.set_xlabel("Half-wavelength of the buckle (mm)")
        ax.set_ylabel("Elastic critical stress (N/mm2)")
        fig.text(0.085, 0.955, f"Signature curve, I-section {s.h:g} x {s.b:g} x {s.tw:g} x "
                 f"{s.tf:g}, uniform compression", fontsize=15, va="center")  # fmt: skip
        _source(fig, "finite strip (pyCUFSM) on the plate centrelines, E = 200 000 N/mm2, nu = 0.3")
    return fig


# ----------------------------------------------------------------------------------------------
# (f) Secant modulus against stress, 9.1 and 9.2
# ----------------------------------------------------------------------------------------------


def secant_modulus_figure(grades: Sequence[str] = ("1.4301", "1.4462")) -> Figure:
    """E_s / E from Formula (9.2) against the stress, for the grades given (n of Table 9.1).

    Left: stress in N/mm2. The stress 0,65 f_y of the NOTE to 9.2 is marked on each curve.
    """
    fig = f._new_figure()
    with rc_context(f._RC):
        ax = fig.add_axes((0.085, 0.14, 0.72, 0.78))
        f._style_axes(ax, grid="both")
        ends: list[tuple[str, float, float]] = []
        xmax = 0.0
        for g in grades:
            mat = d.stainless(g)
            assert mat.grade is not None
            fy = mat.grade.fy
            e = 200_000.0
            n = strain_hardening_exponent_for(mat.grade.family)
            sig = [fy * 1.1 * i / 200 for i in range(201)]
            ratio = [secant_modulus(s, fy, e, n) / e for s in sig]
            col = f.material_colour(g)
            ax.plot(sig, ratio, color=col, lw=2.6, zorder=3)
            s65 = 0.65 * fy
            ax.plot([s65], [secant_modulus(s65, fy, e, n) / e], marker=f.material_marker(g),
                    ms=10, mfc=col, mec=f.SURFACE, mew=2, ls="none", zorder=5)  # fmt: skip
            ends.append((f"{f.material_name(g)}: f_y = {fy:g}, n = {n:g}", sig[-1], ratio[-1]))
            xmax = max(xmax, sig[-1])
        ax.set_xlim(0, xmax * 1.02)
        ax.set_ylim(0, 1.05)
        ax.axhline(1.0, color=f.AXIS, lw=1.0)
        for i, (label, _, _) in enumerate(ends):
            yy = 0.08 + 0.09 * i
            ax.plot([0.03 * xmax], [yy], marker=f.material_marker(grades[i]), ms=10,
                    mfc=f.material_colour(grades[i]), mec=f.SURFACE, mew=1.5,
                    ls="none")  # fmt: skip
            ax.text(0.06 * xmax, yy, label, fontsize=13, va="center", color=f.INK)
        ax.set_xlabel("Stress sigma (N/mm2)")
        ax.set_ylabel("Secant modulus E_s / E (-)")
        fig.text(0.085, 0.955, "Secant modulus, Formula (9.2); marker at 0.65 f_y (NOTE to 9.2)",
                 fontsize=15, va="center")  # fmt: skip
        _source(fig, "E = 200 000 N/mm2, n from Table 9.1")
    return fig


# ----------------------------------------------------------------------------------------------
# All figures
# ----------------------------------------------------------------------------------------------


def demo_all(
    outdir: str | Path = DEFAULT_OUTDIR, results_path: str | Path = DEFAULT_RESULTS
) -> list[Path]:
    """Build every figure of the report and write PNG and SVG files into ``outdir``."""
    out: list[Path] = []

    def emit(fig: Figure, stem: str) -> None:
        out.append(f.save(fig, stem, outdir)[0])

    results = load_results(results_path)
    rows = mass_rows(results)
    for case in "ABD":
        emit(mass_vs_load_csm(rows, case), f"05_mass_vs_load_case_{case.lower()}")
    emit(saving_vs_slenderness_csm(saving_rows(results)), "11_csm_saving_vs_slenderness")

    catalogue = {s.designation: s for s in load_catalogue(("I",))}
    i_section = catalogue["ISMB 250"]
    box = d.make_plate_box(400, 300, 4)
    emit(class_sketch_stainless(box, "1.4301"), "01_section_class_box_1-4301")
    emit(class_sketch_stainless(i_section, "1.4462"), "01_section_class_i_1-4462")
    emit(class_comparison_stainless(i_section, ("1.4301", "1.4462")), "02_class_comparison_i")
    emit(effective_width_stainless(box, "1.4301"), "03_effective_width_box_1-4301")

    pb = d.make_plate_box(160, 80, 6)
    emit(
        nm_csm_vs_normal(
            [
                (i_section, d.stainless("1.4301"), "ISMB 250, 1.4301 (rolled I, B.25 to B.27)"),
                (pb, d.stainless("1.4462"), "Box 160 x 80 x 6, 1.4462 (B.21)"),
            ],
            load=(500.0, 50.0),
        ),
        "04_nm_interaction",
    )
    emit(signature_curve(), "12_signature_curve")
    emit(secant_modulus_figure(("1.4301", "1.4462")), "13_secant_modulus")
    return out


if __name__ == "__main__":  # pragma: no cover
    for path in demo_all():
        print(path)
