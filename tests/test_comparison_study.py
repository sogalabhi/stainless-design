"""The comparison study driver (reduced grid: two levels, three materials).

Nothing here hard-codes a result that depends on the combined case D sizing of the stainless
normal method; the checks are structural or hold by construction.
"""

import csv
import json
from pathlib import Path
from typing import Any

import pytest

from stainless_csm.comparison import cost as cost_mod
from stainless_csm.comparison import design as d
from stainless_csm.comparison import study

HEADLINE = (d.Requirement("A", 500.0), d.Requirement("B", 100.0))
LEVELS = {"A": (200.0, 500.0), "B": (50.0, 100.0)}
GRADES = ("1.4301", "1.4462")
PRICES = study.PRICE_SWEEP


@pytest.fixture(scope="module")
def run(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, dict[str, Any]]:
    out = tmp_path_factory.mktemp("results")
    results = study.run_study(
        out,
        cases=("A", "B"),
        levels=LEVELS,
        grades=GRADES,
        headline=HEADLINE,
        prices=PRICES,
    )
    return out, results


def _read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_files_written(run: tuple[Path, dict[str, Any]]) -> None:
    out, _ = run
    for name in (
        "sizes.csv",
        "sizes.md",
        "mass_summary.md",
        "cost.csv",
        "cost.md",
        "sources.md",
        "duplex_sweep.csv",
        "sensitivity.csv",
        "results.json",
        "README.md",
    ):
        assert (out / name).stat().st_size > 0, name
    data = json.loads((out / "results.json").read_text(encoding="utf-8"))
    for key in ("sizes", "mass_points", "cost_figures", "sensitivity", "duplex_sweep"):
        assert key in data


def test_columns_present(run: tuple[Path, dict[str, Any]]) -> None:
    out, _ = run
    sizes = _read(out / "sizes.csv")
    assert list(sizes[0]) == [c for c, _ in study.SIZE_COLUMNS]
    for col in ("method", "fell_back", "mass_ratio_to_e250", "governing_clause", "lambda_p_cs"):
        assert col in sizes[0]
    assert list(_read(out / "cost.csv")[0]) == [c for c, _ in study.COST_COLUMNS]
    assert list(_read(out / "duplex_sweep.csv")[0]) == [c for c, _ in study.SWEEP_COLUMNS]
    assert list(_read(out / "sensitivity.csv")[0]) == [c for c, _ in study.SENSITIVITY_COLUMNS]
    readme = (out / "README.md").read_text(encoding="utf-8")
    assert all(f"`{c}`" in readme for c, _ in study.SIZE_COLUMNS)
    methods = {r["method"] for r in sizes}
    assert methods == {"is800", "en_normal", "csm_best_of", "csm_pure"}


def test_e250_mass_ratio_to_itself_is_one(run: tuple[Path, dict[str, Any]]) -> None:
    out, _ = run
    rows = [r for r in _read(out / "sizes.csv") if r["material"] == "E250" and r["status"] == "ok"]
    assert rows
    assert all(float(r["mass_ratio_to_e250"]) == 1.0 for r in rows)


def _mass(
    rows: list[dict[str, str]], case: str, level: str, family: str, material: str, method: str
) -> float:
    (row,) = [
        r
        for r in rows
        if (r["case"], float(r["level"]), r["family"], r["material"], r["method"])
        == (case, float(level), family, material, method)
    ]
    return float(row["mass_per_m"])


def test_duplex_lighter_than_304_in_case_a(run: tuple[Path, dict[str, Any]]) -> None:
    out, _ = run
    rows = _read(out / "sizes.csv")
    for family in study.FAMILIES:
        duplex = _mass(rows, "A", "500", family, "1.4462", "en_normal")
        austenitic = _mass(rows, "A", "500", family, "1.4301", "en_normal")
        assert duplex < austenitic


def test_pure_csm_not_lighter_than_best_of(run: tuple[Path, dict[str, Any]]) -> None:
    out, _ = run
    rows = _read(out / "sizes.csv")
    checked = 0
    for r in rows:
        if r["method"] != "csm_pure" or r["status"] != "ok":
            continue
        best = _mass(rows, r["case"], r["level"], r["family"], r["material"], "csm_best_of")
        assert float(r["mass_per_m"]) >= best - 1e-9
        checked += 1
    assert checked >= 8


def test_fall_back_columns_are_consistent(run: tuple[Path, dict[str, Any]]) -> None:
    out, _ = run
    for r in _read(out / "sizes.csv"):
        if r["fell_back"] == "yes":
            assert r["fallback_kind"] in ("scope", "no_gain")
            assert r["fallback_reason"]
        if r["method"] in ("is800", "en_normal"):
            assert r["fell_back"] in ("no", "")


def test_combined_case_label_and_case_c_note() -> None:
    row = study._size_row(
        study.Sized(d.Requirement("D", 500), "catalogue", "E250", "is800", None, None, 0),
        None,
        None,
        study.CASE_C_NOTE,
    )
    assert row["utilisation_kind"] == "interaction ratio"
    assert study.CASE_C_NOTE in row["note"]
    assert row["status"] == "no catalogue section"


def test_cost_rows_cover_the_matrix(run: tuple[Path, dict[str, Any]]) -> None:
    out, _ = run
    rows = _read(out / "cost.csv")
    assert {r["price_set"] for r in rows} == {"low", "base", "high"}
    assert {float(r["discount_rate_pct"]) for r in rows} == {7.3, 10.0, 12.0}
    assert {r["life_years"] for r in rows} == {"50", "100"}
    assert {r["environment"] for r in rows} == {"inland", "coastal"}
    assert {r["mild_protection"] for r in rows} == {"paint", "galvanised"}
    for r in rows:
        assert float(r["initial_stainless_10m"]) == pytest.approx(
            10 * float(r["initial_stainless_per_m"]), rel=1e-4
        )
        assert float(r["lcc_ratio"]) == pytest.approx(
            float(r["lcc_stainless_per_m"]) / float(r["lcc_mild_per_m"]), rel=1e-3
        )


MILD = study.CostDesign("mild_e250", "mild", 20.0, 0.5, "is800")


def _pair(stainless_mass: float, env: str = "coastal", protection: str = "paint") -> study.PairCost:
    stainless = study.CostDesign("1.4301", "synthetic", stainless_mass, 0.5, "en_normal")
    return study.cost_pair(
        stainless,
        MILD,
        protection,  # type: ignore[arg-type]
        env,  # type: ignore[arg-type]
        cost_mod.BASE,
        0.10,
        100,
    )


def test_break_even_logic_on_synthetic_pairs() -> None:
    # A very light stainless member costs less from the start: break-even year 0.
    assert _pair(2.0).break_even == 0
    # A very heavy one never catches up within 100 years.
    assert _pair(400.0).break_even is None
    # In between there is a year y with the stainless curve above before and not above from y.
    heavy = None
    for step in range(50, 300):
        pc = _pair(step / 10)
        if pc.break_even:
            heavy = pc
            break
    assert heavy is not None
    year = heavy.break_even
    assert year is not None and year > 0
    assert heavy.stainless_lcc.cumulative[year] <= heavy.mild_lcc.cumulative[year]
    assert heavy.stainless_lcc.cumulative[year - 1] > heavy.mild_lcc.cumulative[year - 1]
    assert heavy.initial_ratio > 1.0


def test_interpolated_equal_price() -> None:
    assert study.interpolate_equal_price([1.0, 2.0, 3.0], [0.5, 0.9, 1.3]) == pytest.approx(2.25)
    assert study.interpolate_equal_price([1.0, 2.0], [1.2, 1.4]) is None
    assert study.interpolate_equal_price([1.0, 2.0], [0.2, 0.4]) is None


def test_sweep_is_monotonic_and_interpolation_is_consistent(
    run: tuple[Path, dict[str, Any]],
) -> None:
    out, _ = run
    rows = _read(out / "duplex_sweep.csv")
    assert rows
    groups: dict[tuple[str, ...], list[dict[str, str]]] = {}
    for r in rows:
        groups.setdefault(
            (r["case"], r["level"], r["family"], r["environment"], r["mild_protection"]), []
        ).append(r)
    for g in groups.values():
        prices = [float(r["duplex_price_inr_per_kg"]) for r in g]
        assert prices == sorted(prices)
        assert prices[0] == 320.0 and prices[-1] == 700.0
        initial = [float(r["initial_ratio"]) for r in g]
        lcc = [float(r["lcc_ratio_50y"]) for r in g]
        assert initial == sorted(initial)
        assert lcc == sorted(lcc)
        equal = g[0]["equal_lcc_price_inr_per_kg"]
        if equal == "none in range":
            assert g[0]["equal_lcc_note"]
        else:
            assert prices[0] <= float(equal) <= prices[-1]


def test_sensitivity_rows_structure(run: tuple[Path, dict[str, Any]]) -> None:
    _, results = run
    primary = results["sensitivity"]["primary"]
    assert primary is not None
    params = [r["parameter"] for r in primary["rows"]]
    assert params == [
        "Price set",
        "Discount rate",
        "Design life",
        "Environment",
        "Repaint cost basis",
        "Mild steel protection",
    ]
    for r in primary["rows"]:
        assert r["ratio_low"] > 0 and r["ratio_high"] > 0
        assert r["ratio_base"] == primary["base_ratio"]


def test_figure_inputs_rebuild(run: tuple[Path, dict[str, Any]]) -> None:
    pytest.importorskip("matplotlib")
    _, results = run
    data = study.figure_inputs(results)
    assert data["mass_points"]["catalogue"]["normal"]
    assert data["cost"][0]["curves"]
    assert data["sensitivity"][0]["rows"]


def test_rerun_is_deterministic(run: tuple[Path, dict[str, Any]], tmp_path: Path) -> None:
    out, _ = run
    study.run_study(
        tmp_path, cases=("A",), levels={"A": (200.0,)}, grades=("1.4301",), headline=(HEADLINE[0],)
    )
    again = tmp_path / "sizes.csv"
    study.run_study(
        tmp_path / "second",
        cases=("A",),
        levels={"A": (200.0,)},
        grades=("1.4301",),
        headline=(HEADLINE[0],),
    )
    assert again.read_bytes() == (tmp_path / "second" / "sizes.csv").read_bytes()
    assert (out / "sizes.csv").exists()
