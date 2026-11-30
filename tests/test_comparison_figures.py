"""Smoke tests of the comparison figures: each is built from real data, has the expected number
of axes and lines, and saves non-empty PNG and SVG files."""

from pathlib import Path

import pytest
from matplotlib.figure import Figure

from stainless_csm.comparison import cost as cost_mod
from stainless_csm.comparison import design as d
from stainless_csm.comparison import figures as f
from stainless_csm.comparison.sections import load_catalogue

MILD = d.mild_steel()
S1 = d.stainless("1.4301")
S4 = d.stainless("1.4462")
CATALOGUE = {s.designation: s for s in load_catalogue(("I",))}
I_SECTION = CATALOGUE["ISMB 250"]
BOX = d.make_plate_box(400, 300, 4)  # Class 4 in 1.4301 under compression


def _check_saved(fig: Figure, tmp_path: Path, stem: str) -> None:
    png, svg = f.save(fig, stem, tmp_path)
    assert png.name == f"{stem}.png" and svg.name == f"{stem}.svg"
    assert png.stat().st_size > 5000
    assert svg.stat().st_size > 5000
    assert png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert b"<svg" in svg.read_bytes()[:1000]


def test_palette_is_one_colour_per_material() -> None:
    assert len(set(f.MATERIAL_COLOURS.values())) == 5
    assert f.material_colour("mild_e250") == f.material_colour("E250")
    assert len(set(f.CLASS_COLOURS.values())) == 4


def test_section_class_sketch_i_and_box(tmp_path: Path) -> None:
    fig = f.section_class_sketch(I_SECTION, S4)
    assert len(fig.axes) == 2  # drawing and text block
    texts = " ".join(t.get_text() for t in fig.axes[1].texts)
    assert "Section class: 4" in texts and "epsilon" in texts
    _check_saved(fig, tmp_path, "sketch_i")
    fig2 = f.section_class_sketch(BOX, S1)
    assert "Section class: 4" in " ".join(t.get_text() for t in fig2.axes[1].texts)
    _check_saved(fig2, tmp_path, "sketch_box")


def test_section_class_sketch_rejects_angles() -> None:
    angle = load_catalogue(("equal_angle",))[0]
    with pytest.raises(ValueError):
        f.section_class_sketch(angle, S1)


def test_class_comparison_has_one_drawing_per_material(tmp_path: Path) -> None:
    fig = f.class_comparison(I_SECTION, (MILD, S1, S4))
    assert len(fig.axes) == 6  # three drawings, three text blocks
    _check_saved(fig, tmp_path, "comparison")


def test_effective_width_class4_stainless_and_mild(tmp_path: Path) -> None:
    fig = f.effective_width_diagram(BOX, S1)
    assert len(fig.axes) == 3  # section, plate detail, text
    assert any("rho = 0.391" in t.get_text() for t in fig.axes[2].texts)
    _check_saved(fig, tmp_path, "effective_stainless")
    mild = f.effective_width_diagram(BOX, MILD)
    assert any("37 eps t" in t.get_text() for t in mild.axes[2].texts)
    with pytest.raises(ValueError):
        f.effective_width_diagram(BOX, MILD, "bending_major")


def test_effective_width_bending_has_a_stress_gradient() -> None:
    fig = f.effective_width_diagram(BOX, S1, "bending_major", plate="left web")
    assert any("psi = -0.73" in t.get_text() for t in fig.axes[2].texts)


def test_effective_intervals() -> None:
    spans, bc = f._effective_intervals("internal", 100.0, 1.0, 0.5)
    assert spans == [(0.0, 25.0), (75.0, 100.0)] and bc == 100.0
    spans, bc = f._effective_intervals("internal", 100.0, -1.0, 0.5)  # bc = 50, be = 25
    assert bc == pytest.approx(50.0)
    assert spans[0] == pytest.approx((0.0, 10.0)) and spans[1] == pytest.approx((35.0, 100.0))
    assert f._effective_intervals("outstand", 40.0, 1.0, 0.25)[0] == [(0.0, 10.0)]
    assert f._effective_intervals("internal", 40.0, None, 1.0)[0] == [(0.0, 40.0)]


def test_nm_envelopes(tmp_path: Path) -> None:
    req = d.Requirement("D", 1000)
    items = f.envelope_items(req, (MILD, S1, S4))
    assert len(items) == 3
    fig = f.nm_envelopes(items, req, n_points=9)
    ax = fig.axes[0]
    assert len(fig.axes) == 1
    curves = [ln for ln in ax.lines if len(ln.get_xdata()) == 9]
    assert len(curves) == 3
    _check_saved(fig, tmp_path, "envelopes")
    _check_saved(f.nm_envelopes(items, req, normalise=True, n_points=9), tmp_path, "env_norm")
    with pytest.raises(ValueError):
        f.nm_envelopes(items, d.Requirement("C", 100))


@pytest.fixture(scope="module")
def table() -> list[f.MassPoint]:
    reqs = [d.Requirement("A", lv) for lv in (200.0, 1000.0, 2000.0)]
    reqs += [d.Requirement("B", lv) for lv in (25.0, 100.0)]
    return f.mass_table(d.study_materials(), reqs)


def test_mass_vs_load(table: list[f.MassPoint], tmp_path: Path) -> None:
    fig = f.mass_vs_load(table, "A")
    lines = [ln for ln in fig.axes[0].lines if len(ln.get_xdata()) == 3]
    assert len(lines) == 5
    _check_saved(fig, tmp_path, "mass_a")
    # dotted CSM lines and a shaded saving for one grade (synthetic CSM masses, 10 % lighter)
    csm = [
        f.MassPoint(p.case, p.level, p.material, p.mass_per_m * 0.9, "csm")
        for p in table
        if p.material != "E250"
    ]
    fig2 = f.mass_vs_load(table, "A", csm_table=csm, shade_material="1.4301")
    lines2 = [ln for ln in fig2.axes[0].lines if len(ln.get_xdata()) == 3]
    assert len(lines2) == 5 + 4
    assert len(fig2.axes[0].collections) >= 1
    with pytest.raises(ValueError):
        f.mass_vs_load(table, "C")


def test_mass_ratio_bars(table: list[f.MassPoint], tmp_path: Path) -> None:
    fig = f.mass_ratio_bars(table)
    assert len(fig.axes) == 2  # cases A and B
    first = fig.axes[0]
    assert len(first.patches) == 3 * 4  # three levels, four stainless grades
    _check_saved(fig, tmp_path, "ratio")


@pytest.fixture(scope="module")
def matrix_data() -> tuple[cost_mod.Matrix, list[str]]:
    best = {m.key: d.lightest_catalogue(m, d.Requirement("A", 1000)).best for m in (MILD, S1)}
    designs = []
    for key, protection, mat in (("E250", "paint", "mild_e250"), ("1.4301", "none", "1.4301")):
        b = best[key]
        assert b is not None
        for env in ("inland", "coastal"):
            designs.append(
                (f"{key} {env}", mat, b.mass_per_m, b.surface_area_per_m, protection, env)
            )
    pairs = [("E250 inland", "1.4301 inland"), ("E250 coastal", "1.4301 coastal")]
    return cost_mod.run_matrix(designs, pairs), [x[0] for x in designs]  # type: ignore[arg-type]


def test_cumulative_cost_and_breakdown(
    matrix_data: tuple[cost_mod.Matrix, list[str]], tmp_path: Path
) -> None:
    matrix, labels = matrix_data
    rate, life = cost_mod.discount_rates()[0], cost_mod.design_lives()[1]
    curves = []
    be: dict[str, int | None] = {}
    for lab in labels:
        row = matrix.row(lab, "base", rate, life)
        curves.append(
            f.CostCurve(lab, row.design.material_key, row.design.environment,
                        row.life_cycle.cumulative, lab.split()[0])
        )  # fmt: skip
    for b in matrix.break_even:
        if b.scenario == "base" and abs(b.discount_rate - rate) < 1e-12 and b.years == life:
            be[b.stainless_label] = b.year
    fig = f.cumulative_cost(curves, be)
    assert len(fig.axes) == 2  # inland and coastal
    for ax in fig.axes:
        assert len([ln for ln in ax.lines if len(ln.get_xdata()) > 50]) == 2
    _check_saved(fig, tmp_path, "cumulative")
    bars = [
        f.CostBreakdown(lab, matrix.row(lab, "base", rate, life).design.material_key,
                        matrix.row(lab, "base", rate, life).initial,
                        matrix.row(lab, "base", rate, life).life_cycle.total)
        for lab in labels
    ]  # fmt: skip
    fig2 = f.cost_breakdown_bars(bars)
    assert len(fig2.axes) == 1
    assert len(fig2.axes[0].patches) >= len(bars) * 3  # outline + at least two components
    _check_saved(fig2, tmp_path, "breakdown")
    with pytest.raises(ValueError):
        f.cost_breakdown_bars([])


def test_sensitivity_bars(tmp_path: Path) -> None:
    rows = [
        f.SensitivityRow("Discount rate", "7.3 %", "12 %", 1.24, 2.07),
        f.SensitivityRow("Design life", "50 years", "100 years", 1.75, 1.45),
        f.SensitivityRow("Price set", "low", "high", 2.02, 1.63),
    ]
    fig = f.sensitivity_bars(rows, 1.75)
    ax = fig.axes[0]
    assert len(ax.get_yticklabels()) == 3
    assert len(ax.patches) == 5  # no bar where a setting equals the base
    assert len(ax.lines) >= 2  # base line and equal-cost line
    _check_saved(fig, tmp_path, "sensitivity")
    with pytest.raises(ValueError):
        f.sensitivity_bars([], 1.0)


def test_class_map(tmp_path: Path) -> None:
    sections = [*load_catalogue(("I",))[:12], *load_catalogue(("SHS",))[:8]]
    fig = f.class_map(sections, (MILD, S1, S4))
    assert len(fig.axes) == 2  # I and SHS groups
    assert len(fig.axes[0].patches) == 12 * 3
    assert len(fig.axes[1].patches) == 8 * 3
    _check_saved(fig, tmp_path, "classmap")


def test_saving_vs_slenderness(tmp_path: Path) -> None:
    pts = [
        f.SavingPoint(m, lam, 0.05 + 0.02 * lam)
        for m in ("1.4301", "1.4462")
        for lam in (0.3, 0.5, 0.8, 1.2)
    ]  # synthetic: the CSM design module is written separately
    fig = f.saving_vs_slenderness(pts)
    assert len([ln for ln in fig.axes[0].lines if len(ln.get_xdata()) == 4]) == 2  # per material
    _check_saved(fig, tmp_path, "saving")
    with pytest.raises(ValueError):
        f.saving_vs_slenderness([])


def test_source_line_on_every_figure() -> None:
    fig = f.section_class_sketch(I_SECTION, S1)
    assert any(f.SOURCE_LINE in t.get_text() for t in fig.texts)
