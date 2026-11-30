"""Smoke tests of the figures of the normal method against CSM report (stainless only)."""

from pathlib import Path

import pytest
from matplotlib.figure import Figure

from stainless_csm.comparison import design as d
from stainless_csm.comparison import figures as f
from stainless_csm.comparison import figures_csm as fc
from stainless_csm.comparison.sections import load_catalogue

RESULTS = fc.load_results()
I_SECTION = {s.designation: s for s in load_catalogue(("I",))}["ISMB 250"]


def _saved(fig: Figure, tmp_path: Path, stem: str) -> None:
    png, svg = f.save(fig, stem, tmp_path)
    assert png.stat().st_size > 5000
    assert b"<svg" in svg.read_bytes()[:1000]


def _no_mild_steel_text(fig: Figure) -> None:
    text = " ".join(t.get_text() for ax in fig.axes for t in ax.texts) + " ".join(
        t.get_text() for t in fig.texts
    )
    assert "E250" not in text and "IS 800" not in text and "INR" not in text


@pytest.mark.parametrize("case", ["A", "B", "D"])
def test_mass_vs_load_csm(case: str, tmp_path: Path) -> None:
    fig = fc.mass_vs_load_csm(fc.mass_rows(RESULTS), case)
    assert len(fig.axes) == 2
    # per panel: two grades, each a normal and a CSM line (plus optional cross markers)
    assert all(len(ax.lines) >= 4 for ax in fig.axes)
    _no_mild_steel_text(fig)
    _saved(fig, tmp_path, f"mass_{case}")


def test_mass_rows_have_no_mild_steel() -> None:
    rows = fc.mass_rows(RESULTS)
    assert all(
        p.material != "E250" and p.case in "ABD"
        for by in rows.values()
        for v in by.values()
        for p in v
    )


def test_saving_figure(tmp_path: Path) -> None:
    pts = fc.saving_rows(RESULTS)
    assert pts and all(p.saving >= 0 for p in pts)
    fig = fc.saving_vs_slenderness_csm(pts)
    _no_mild_steel_text(fig)
    assert f.SOURCE_LINE != fc.SOURCE_LINE_CSM  # patch is undone
    _saved(fig, tmp_path, "saving")


def test_csm_interaction_ends_and_nm(tmp_path: Path) -> None:
    mat = d.stainless("1.4301")
    curve = fc.csm_interaction(I_SECTION, mat, 11)
    n_rd, m_rd = d.end_resistances(I_SECTION, mat)
    assert curve[0][0] > n_rd and curve[-1][1] > m_rd  # CSM end values exceed the normal method
    assert curve[0][1] == 0.0 and curve[-1][0] == 0.0
    fig = fc.nm_csm_vs_normal([(I_SECTION, mat, "ISMB 250")], load=(500.0, 50.0))
    _saved(fig, tmp_path, "nm")


def test_signature_curve_values(tmp_path: Path) -> None:
    plate, name = fc.lowest_plate_value(300, 4, 6, 200)
    assert name == "web" and plate == pytest.approx(139.5, abs=0.05)
    fig = fc.signature_curve()
    assert len(fig.axes) == 1
    _saved(fig, tmp_path, "signature")


def test_secant_modulus_figure(tmp_path: Path) -> None:
    fig = fc.secant_modulus_figure(("1.4301", "1.4462"))
    assert len(fig.axes[0].lines) >= 4
    _saved(fig, tmp_path, "secant")


def test_class_and_effective_width_stainless(tmp_path: Path) -> None:
    box = d.make_plate_box(400, 300, 4)
    for fig in (
        fc.class_sketch_stainless(box, "1.4301"),
        fc.effective_width_stainless(box, "1.4301"),
        fc.class_comparison_stainless(I_SECTION, ("1.4301", "1.4462")),
    ):
        _no_mild_steel_text(fig)
    _saved(fc.class_sketch_stainless(box, "1.4301"), tmp_path, "cls")
