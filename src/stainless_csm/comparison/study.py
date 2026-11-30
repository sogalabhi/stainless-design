# ruff: noqa: E501  (embedded README and column descriptions are prose)
"""The comparison study: mild steel (IS 800:2026) against stainless steel (EN 1993-1-4:2025).

``python -m stainless_csm.comparison.study`` (or ``run_study(outdir)``) runs the whole study of
``docs/comparison/study-spec.md`` and writes its tables to ``docs/comparison/results/``: sizes,
mass summary, costs, duplex price sweep, sensitivity, ``results.json`` (everything the figures
need) and a README that lists every file and column. One command re-runs everything; nothing in
the outputs is typed by hand.

Designs of one requirement (load case and level):

* ``is800``: E250, IS 800:2026 (``design.lightest_*`` with ``design.mild_steel``);
* ``en_normal``: each stainless grade, EN 1993-1-4:2025 normal method (``design.lightest_*``);
* ``csm_best_of``: each stainless grade, CSM of Annex B with the normal-method fall-back and the
  better-of rule (``csm_design.lightest_*_csm``, ``better_of=True``): the sizing the study uses;
* ``csm_pure``: the same with ``better_of=False``: the raw CSM, falling back to the normal method
  only where Annex B does not apply (scope).

Each is sized in two section families, the SP 6(1) and IS 4923 catalogue and the free-thickness
fabricated plate box. Costs use ``cost.run_matrix``, ``cost.initial_cost`` and ``cost.life_cycle``
unchanged; each stainless design in the cost cases is the lighter of its ``en_normal`` and
``csm_best_of`` designs of the same family (a tie goes to the normal method), paired with the
E250 design of the same family.

Sign conventions of the outputs: break-even year 0 means the stainless design is not dearer than
the mild steel design at year 0 (initial cost), "none" means the cumulative cost of stainless stays
above that of mild steel for the whole design life. All money is INR; ratios are stainless over mild
steel. Rounding is fixed (``ROUNDING``) so that a re-run gives identical files.
"""

from __future__ import annotations

import argparse
import csv
import itertools
import json
import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from stainless_csm.comparison import cost as cost_mod
from stainless_csm.comparison import csm_design as csm
from stainless_csm.comparison import design as d

Row = dict[str, Any]

DEFAULT_OUTDIR = Path(__file__).resolve().parents[3] / "docs" / "comparison" / "results"

FAMILIES: tuple[str, ...] = ("catalogue", "plate box")
MATERIAL_ORDER: tuple[str, ...] = ("E250", "1.4301", "1.4404", "1.4162", "1.4462")
METHOD_ORDER: tuple[str, ...] = ("is800", "en_normal", "csm_best_of", "csm_pure")
METHOD_LABEL: dict[str, str] = {
    "is800": "IS 800",
    "en_normal": "EN normal",
    "csm_best_of": "CSM best-of",
    "csm_pure": "CSM pure",
}
CASE_TITLE: dict[str, str] = {
    "A": "axial compression",
    "B": "major-axis bending",
    "C": "axial tension",
    "D": "compression with major-axis moment M_Ed = 0.1 m x N_Ed",
}
CASE_LEVELS: dict[str, tuple[float, ...]] = {
    "A": d.LEVELS_KN,
    "B": d.LEVELS_KNM,
    "C": d.LEVELS_KN,
    "D": d.LEVELS_KN,
}
HEADLINE: tuple[d.Requirement, ...] = (
    d.Requirement("A", 500.0),
    d.Requirement("B", 100.0),
    d.Requirement("D", 500.0),
)
PRICE_SWEEP: tuple[float, ...] = tuple(float(p) for p in range(320, 701, 20))
SWEEP_GRADE = "1.4462"
ENVIRONMENTS: tuple[cost_mod.Environment, ...] = ("inland", "coastal")
ENV_GRADE: dict[str, str] = {"inland": "1.4301", "coastal": "1.4404"}  # study-spec section 4
COMMON_GRADES: tuple[str, ...] = ("1.4162", "1.4462")
SENSITIVITY_BASE_ENV = "coastal"
COST_SOURCE_NOTE = "docs/comparison/cost-data.md"
CASE_C_NOTE = "identical to A at cross-section level"

ROUNDING: dict[str, int] = {
    "mass kg/m": 3,
    "area m2/m": 4,
    "dimension mm": 1,
    "utilisation": 4,
    "ratio": 4,
    "lambda": 4,
    "percent": 2,
    "money INR": 1,
    "price INR/kg": 0,
}

SIZE_COLUMNS: tuple[tuple[str, str], ...] = (
    (
        "case",
        "Load case A (axial compression), B (major-axis bending), C (axial tension), D (N + M).",
    ),
    (
        "level",
        "Load level: kN for A, C, D (axial force); kN m for B (moment). D uses M_Ed = 0.1 m x N_Ed.",
    ),
    ("level_unit", "kN or kN m."),
    (
        "family",
        "Section family: catalogue (SP 6(1) rolled I, IS 4923 SHS and RHS) or plate box (fabricated).",
    ),
    ("material", "E250 or the stainless grade."),
    ("standard", "Standard that produced the design."),
    (
        "method",
        "is800, en_normal, csm_best_of (CSM with fall-back and better-of) or csm_pure (raw CSM).",
    ),
    ("status", "ok, or 'no catalogue section' / 'no plate box section' when nothing passes."),
    ("section", "Designation of the lightest passing section (plate box: PB DxBxt in mm)."),
    ("shape", "I, SHS or RHS."),
    ("depth_mm", "Section depth h."),
    ("width_mm", "Section width b."),
    ("thickness_mm", "Wall or governing plate thickness."),
    (
        "section_class",
        "Cross-section class of the standard used (empty in tension and for non-fall-back CSM rows).",
    ),
    ("lambda_p_cs", "Cross-section plate slenderness of the CSM (B.5), CSM rows only."),
    ("mass_per_m", "Mass in kg/m at the density of the material."),
    ("surface_area_per_m", "External surface area in m2/m (paint area)."),
    (
        "utilisation",
        "Utilisation (resistance ratio) of the section; for case D the interaction ratio.",
    ),
    ("utilisation_kind", "'utilisation', or 'interaction ratio' for case D."),
    ("governing_clause", "Clause that governs the check."),
    (
        "fell_back",
        "yes when the CSM row uses the normal-method result of its section (see fallback_kind).",
    ),
    (
        "fallback_kind",
        "scope (Annex B does not apply, B.2(1)/B.5.1) or no_gain (CSM worse than the normal method; best-of only).",
    ),
    ("fallback_reason", "The reason, with clause and numbers."),
    (
        "mass_ratio_to_e250",
        "Mass over the E250 mass of the same requirement and family (E250 itself is 1).",
    ),
    (
        "saving_vs_normal_pct",
        "CSM rows: (1 - CSM mass / normal-method mass) x 100 for the same grade and family.",
    ),
    (
        "note",
        "Free-text notes (case C identity with A, sections skipped by the checks, closest attempt).",
    ),
)

COST_COLUMNS: tuple[tuple[str, str], ...] = (
    ("case", "Load case."),
    ("level", "Load level (kN or kN m)."),
    ("family", "Section family."),
    ("environment", "inland (ISO 12944 C3) or coastal (C5)."),
    ("mild_protection", "paint or galvanised (galvanised: coastal only)."),
    ("stainless_material", "Stainless grade."),
    ("stainless_method", "en_normal or csm_best_of: the lighter of the two designs."),
    ("stainless_section", "Section of the stainless design."),
    ("stainless_mass_per_m", "kg/m."),
    ("stainless_area_per_m", "m2/m."),
    ("mild_section", "E250 section of the same family."),
    ("mild_mass_per_m", "kg/m."),
    ("mild_area_per_m", "m2/m."),
    ("mass_ratio", "stainless mass over mild steel mass."),
    ("price_set", "low, base or high (cost-inputs 'price' category)."),
    ("discount_rate_pct", "7.3, 10 or 12."),
    ("life_years", "50 or 100."),
    ("initial_stainless_per_m", "Initial cost, INR per metre."),
    ("initial_mild_per_m", "Initial cost, INR per metre."),
    ("initial_ratio", "stainless over mild steel."),
    ("lcc_stainless_per_m", "Life-cycle cost (NPV), INR per metre."),
    ("lcc_mild_per_m", "Life-cycle cost (NPV), INR per metre."),
    ("lcc_ratio", "stainless over mild steel."),
    (
        "break_even_year",
        "First year the cumulative cost of stainless is at or below that of mild steel; 0 = from the start; none.",
    ),
    ("initial_stainless_10m", "Initial cost, INR for a 10 m member."),
    ("initial_mild_10m", "Initial cost, INR for a 10 m member."),
    ("lcc_stainless_10m", "Life-cycle cost, INR for a 10 m member."),
    ("lcc_mild_10m", "Life-cycle cost, INR for a 10 m member."),
)

SWEEP_COLUMNS: tuple[tuple[str, str], ...] = (
    ("case", "Load case."),
    ("level", "Load level."),
    ("family", "Section family."),
    ("environment", "inland or coastal."),
    ("mild_protection", "paint or galvanised."),
    ("stainless_material", "Grade whose price is swept (1.4462)."),
    ("stainless_section", "Its section (independent of price)."),
    ("duplex_price_inr_per_kg", "Swept plate price, 320 to 700 step 20."),
    ("initial_ratio", "Initial cost, stainless over mild steel."),
    ("lcc_ratio_50y", "Life-cycle cost ratio at 50 years, 10 %, base prices for everything else."),
    ("break_even_year_50y", "Break-even year within 50 years (0 = from the start, none)."),
    (
        "equal_lcc_price_inr_per_kg",
        "Duplex price at which the 50-year LCC equals mild steel (linear interpolation), or 'none in range'.",
    ),
    (
        "equal_lcc_note",
        "Why none: 'stainless cheaper across the range' or 'stainless dearer across the range'.",
    ),
)

SENSITIVITY_COLUMNS: tuple[tuple[str, str], ...] = (
    ("case", "Load case."),
    ("level", "Load level."),
    ("family", "Section family."),
    ("stainless_material", "Stainless grade of the pair."),
    ("stainless_section", "Section of the stainless design."),
    ("mild_section", "Section of the E250 design."),
    ("parameter", "Parameter varied."),
    ("low_label", "Low setting."),
    ("high_label", "High setting."),
    ("ratio_low", "LCC ratio stainless / mild at the low setting."),
    ("ratio_base", "LCC ratio at the base case."),
    ("ratio_high", "LCC ratio at the high setting."),
)


# ----------------------------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------------------------


def _r(value: float | None, kind: str) -> float | None:
    if value is None:
        return None
    return round(float(value), ROUNDING[kind])


def _num(level: float) -> float | int:
    """A load level as an int when it is whole (200, not 200.0), for CSV and JSON."""
    return int(level) if float(level).is_integer() else float(level)


def _level_text(level: float) -> str:
    return f"{level:g}"


def _unit(req: d.Requirement) -> str:
    return "kN m" if req.case == "B" else "kN"


def _req_key(req: d.Requirement) -> str:
    return f"{req.case}-{_level_text(req.level)}"


def _csv_value(value: Any) -> Any:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "yes" if value else "no"
    return value


def _write_csv(path: Path, columns: Sequence[str], rows: Iterable[Mapping[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(columns)
        for row in rows:
            writer.writerow([_csv_value(row.get(c)) for c in columns])


def _md_table(headers: Sequence[str], rows: Sequence[Sequence[Any]]) -> str:
    def cell(v: Any) -> str:
        return "" if v is None else str(v).replace("|", "/")

    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    lines.extend("| " + " | ".join(cell(v) for v in row) + " |" for row in rows)
    return "\n".join(lines)


def _fmt(value: float | None, digits: int = 2) -> str:
    return "" if value is None else f"{value:.{digits}f}"


def _fmt_be(year: int | None) -> str:
    return "none" if year is None else str(year)


def _material_sort(key: str) -> int:
    return MATERIAL_ORDER.index(key) if key in MATERIAL_ORDER else len(MATERIAL_ORDER)


# ----------------------------------------------------------------------------------------------
# Sizing
# ----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Sized:
    """The outcome of one search: a requirement, section family, material and method."""

    requirement: d.Requirement
    family: str
    material: str
    method: str
    result: d.DesignResult | None
    attempt: d.DesignResult | None
    skipped: int


class Engine:
    """Cached searches. Keys: (case, level, family, material, method)."""

    def __init__(self, grades: Sequence[str] = d.STAINLESS_GRADES) -> None:
        self.mild = d.mild_steel()
        self.grades = tuple(grades)
        self.materials: dict[str, d.Material] = {self.mild.key: self.mild}
        for g in self.grades:
            self.materials[g] = d.stainless(g)
        self._cache: dict[tuple[str, float, str, str, str], Sized] = {}

    def sized(self, req: d.Requirement, family: str, material: str, method: str) -> Sized:
        key = (req.case, req.level, family, material, method)
        hit = self._cache.get(key)
        if hit is None:
            hit = self._search(req, family, material, method)
            self._cache[key] = hit
        return hit

    def _search(self, req: d.Requirement, family: str, material: str, method: str) -> Sized:
        mat = self.materials[material]
        if family not in FAMILIES or method not in METHOD_ORDER:
            raise ValueError(f"unknown family {family!r} or method {method!r}")
        if method in ("is800", "en_normal"):
            found = (
                d.lightest_catalogue(mat, req)
                if family == "catalogue"
                else d.lightest_plate_box(mat, req)
            )
        else:
            better = method == "csm_best_of"
            found = (
                csm.lightest_catalogue_csm(mat, req, better_of=better)
                if family == "catalogue"
                else csm.lightest_plate_box_csm(mat, req, better_of=better)
            )
        return Sized(
            req, family, material, method, found.best, found.best_attempt, len(found.skipped)
        )


def _methods_of(material: str) -> tuple[str, ...]:
    return ("is800",) if material == "E250" else ("en_normal", "csm_best_of", "csm_pure")


def _short_fallback(res: d.DesignResult) -> str:
    if not isinstance(res, csm.CsmDesignResult) or not res.fell_back:
        return ""
    if res.fallback_kind == "scope":
        return "Annex B does not apply (B.2(1), B.5.1)"
    cu = "n/a" if res.csm_utilisation is None else f"{res.csm_utilisation:.3f}"
    nu = "n/a" if res.normal_utilisation is None else f"{res.normal_utilisation:.3f}"
    return f"CSM {cu} above normal method {nu}"


def _size_row(
    s: Sized, e250_mass: float | None, normal_mass: float | None, c_note: str | None
) -> Row:
    req = s.requirement
    res = s.result
    row: Row = {
        "case": req.case,
        "level": _num(req.level),
        "level_unit": _unit(req),
        "family": s.family,
        "material": s.material,
        "standard": (
            res.standard
            if res is not None
            else ("IS 800:2026" if s.material == "E250" else d.stainless(s.material).standard)
        ),
        "method": s.method,
        "utilisation_kind": "interaction ratio" if req.case == "D" else "utilisation",
        "fell_back": False,
    }
    notes: list[str] = []
    if c_note:
        notes.append(c_note)
    if s.skipped:
        notes.append(f"{s.skipped} sections skipped by the checks (not implemented or invalid)")
    if res is None:
        row["status"] = (
            f"no {'catalogue section' if s.family == 'catalogue' else 'plate box section'}"
        )
        if s.attempt is not None:
            notes.append(
                f"closest: {s.attempt.designation}, utilisation {s.attempt.utilisation:.3f}"
            )
        row["note"] = "; ".join(notes)
        return row
    row["status"] = "ok"
    row.update(
        {
            "section": res.designation,
            "shape": res.shape,
            "depth_mm": _r(res.depth, "dimension mm"),
            "width_mm": _r(res.width, "dimension mm"),
            "thickness_mm": _r(res.thickness, "dimension mm"),
            "section_class": res.section_class,
            "mass_per_m": _r(res.mass_per_m, "mass kg/m"),
            "surface_area_per_m": _r(res.surface_area_per_m, "area m2/m"),
            "utilisation": _r(res.utilisation, "utilisation"),
            "governing_clause": res.governing_clause,
        }
    )
    if isinstance(res, csm.CsmDesignResult):
        row["lambda_p_cs"] = _r(res.lambda_p_cs, "lambda")
        row["fell_back"] = res.fell_back
        row["fallback_kind"] = res.fallback_kind
        row["fallback_reason"] = res.fallback_reason
        row["_short_reason"] = _short_fallback(res)
        if normal_mass:
            row["saving_vs_normal_pct"] = _r(
                (1.0 - res.mass_per_m / normal_mass) * 100.0, "percent"
            )
    if e250_mass:
        row["mass_ratio_to_e250"] = _r(res.mass_per_m / e250_mass, "ratio")
    row["note"] = "; ".join(notes)
    return row


@dataclass(frozen=True)
class Grid:
    """Which requirements and materials a run covers."""

    cases: tuple[str, ...]
    levels: dict[str, tuple[float, ...]]
    grades: tuple[str, ...]

    def requirements(self) -> list[d.Requirement]:
        return [d.Requirement(c, lv) for c in self.cases for lv in self.levels[c]]  # type: ignore[arg-type]

    @property
    def materials(self) -> tuple[str, ...]:
        return ("E250", *sorted(self.grades, key=_material_sort))


def make_grid(
    cases: Sequence[str] = ("A", "B", "C", "D"),
    levels: Mapping[str, Sequence[float]] | None = None,
    grades: Sequence[str] = d.STAINLESS_GRADES,
) -> Grid:
    full = {c: CASE_LEVELS[c] for c in cases}
    if levels is not None:
        for c, lv in levels.items():
            if c in full:
                full[c] = tuple(float(x) for x in lv)
    return Grid(tuple(cases), full, tuple(sorted(grades, key=_material_sort)))


def size_rows(engine: Engine, grid: Grid) -> list[Row]:
    """All sizing rows, sorted by case, level, family, material, method."""
    rows: list[Row] = []
    for req in grid.requirements():
        for family in FAMILIES:
            e250 = engine.sized(req, family, "E250", "is800").result
            e250_mass = None if e250 is None else e250.mass_per_m
            c_note: str | None = None
            if req.case == "C":
                c_note = CASE_C_NOTE
                if "A" in grid.cases and req.level in grid.levels["A"]:
                    a = engine.sized(d.Requirement("A", req.level), family, "E250", "is800").result
                    c_res = e250
                    if a is not None and c_res is not None:
                        same = a.designation == c_res.designation
                        c_note += (
                            " (E250 here: same section as A)"
                            if same
                            else " (E250 here: differs from A)"
                        )
            for material in grid.materials:
                normal_mass: float | None = None
                if material != "E250":
                    n = engine.sized(req, family, material, "en_normal").result
                    normal_mass = None if n is None else n.mass_per_m
                for method in _methods_of(material):
                    s = engine.sized(req, family, material, method)
                    rows.append(_size_row(s, e250_mass, normal_mass, c_note))
    return rows


# ----------------------------------------------------------------------------------------------
# Markdown: sizes and mass summary
# ----------------------------------------------------------------------------------------------


def _group(rows: Sequence[Row]) -> dict[tuple[str, float], list[Row]]:
    out: dict[tuple[str, float], list[Row]] = {}
    for r in rows:
        out.setdefault((r["case"], r["level"]), []).append(r)
    return out


def sizes_markdown(rows: Sequence[Row]) -> str:
    out = [
        "# Lightest sections: all requirements, materials and methods",
        "",
        "Cross-section level; loads are design values. Methods: IS 800 (E250), EN normal (EN 1993-1-4:2025,"
        " 7.5 and 8.2), CSM best-of (Annex B with fall-back and the better-of rule), CSM pure (raw CSM,"
        " falling back only where Annex B does not apply). The full fall-back reasons are in `sizes.csv`."
        " For CSM rows without fall-back the cross-section class is not used; lambda_p,cs is given.",
        "",
    ]
    grouped = _group(rows)
    case_seen: set[str] = set()
    for (case, level), group in grouped.items():
        if case not in case_seen:
            case_seen.add(case)
            out += [f"## Case {case}: {CASE_TITLE[case]}", ""]
            if case == "C":
                out += [f"Case C ({CASE_C_NOTE}): kept for completeness.", ""]
        unit = group[0]["level_unit"]
        out += [f"### {_level_text(level)} {unit}", ""]
        ratio_head = "Interaction ratio" if case == "D" else "Utilisation"
        for family in FAMILIES:
            out += [f"{family.capitalize()}", ""]
            body: list[list[Any]] = []
            for r in group:
                if r["family"] != family:
                    continue
                if r["status"] != "ok":
                    body.append(
                        [
                            r["material"],
                            METHOD_LABEL[r["method"]],
                            r["status"],
                            "",
                            "",
                            "",
                            "",
                            "",
                            "",
                            "",
                        ]
                    )
                    continue
                cls = r.get("section_class")
                lam = r.get("lambda_p_cs")
                shown = ""
                if lam is not None and not r["fell_back"]:
                    shown = f"lambda {lam:.3f}"
                elif cls is not None:
                    shown = f"class {cls}"
                fb = r.get("_short_reason", "") if r["fell_back"] else ""
                body.append(
                    [
                        r["material"],
                        METHOD_LABEL[r["method"]],
                        r["section"],
                        shown,
                        _fmt(r["mass_per_m"], 2),
                        _fmt(r["surface_area_per_m"], 3),
                        _fmt(r["utilisation"], 3),
                        _fmt(r.get("mass_ratio_to_e250"), 3),
                        r["governing_clause"],
                        fb,
                    ]
                )
            out += [
                _md_table(
                    [
                        "Material",
                        "Method",
                        "Section",
                        "Class / slenderness",
                        "kg/m",
                        "m2/m",
                        ratio_head,
                        "x E250",
                        "Governing clause",
                        "Fall-back",
                    ],
                    body,
                ),
                "",
            ]
    return "\n".join(out)


def _count_line(rows: Sequence[Row], method: str) -> str:
    sel = [r for r in rows if r["method"] == method and r["status"] == "ok"]
    n = sum(1 for r in sel if r["fell_back"])
    scope = sum(1 for r in sel if r["fell_back"] and r["fallback_kind"] == "scope")
    label = METHOD_LABEL[method]
    return (
        f"{label}: {n} of {len(sel)} requirements (grade x section family) fell back to the "
        f"normal method ({scope} for scope, {n - scope} for no gain)."
    )


def mass_summary_markdown(rows: Sequence[Row]) -> str:
    out = [
        "# Mass summary",
        "",
        "Lightest passing section per material and method, kg/m. 'x E250' is the mass over the E250 mass of"
        " the same requirement and family. CSM saving = (1 - CSM mass / EN normal mass) x 100 for the same"
        " grade and family. Plate box is the fabricated box of study-spec section 3.",
        "",
        "Over the whole run: " + _count_line(rows, "csm_best_of"),
        "",
        "Over the whole run: " + _count_line(rows, "csm_pure"),
        "",
    ]
    case_seen: set[str] = set()
    for (case, level), group in _group(rows).items():
        if case not in case_seen:
            case_seen.add(case)
            out += [f"## Case {case}: {CASE_TITLE[case]}", ""]
            if case == "C":
                out += [f"Case C ({CASE_C_NOTE}).", ""]
        out += [f"### {_level_text(level)} {group[0]['level_unit']}", ""]
        index = {(r["family"], r["material"], r["method"]): r for r in group}
        body: list[list[Any]] = []
        materials = sorted({r["material"] for r in group}, key=_material_sort)
        for material in materials:
            for method in _methods_of(material):
                cells: list[Any] = [material, METHOD_LABEL[method]]
                for family in FAMILIES:
                    r = index.get((family, material, method))
                    ok = r is not None and r["status"] == "ok"
                    cells += [
                        _fmt(r["mass_per_m"], 2) if ok and r else "none",
                        _fmt(r.get("mass_ratio_to_e250"), 3) if ok and r else "",
                    ]
                for family in FAMILIES:
                    r = index.get((family, material, method))
                    cells.append(
                        _fmt(r.get("saving_vs_normal_pct"), 1)
                        if r and method.startswith("csm")
                        else ""
                    )
                body.append(cells)
        out += [
            _md_table(
                [
                    "Material",
                    "Method",
                    "Catalogue kg/m",
                    "x E250",
                    "Plate box kg/m",
                    "x E250",
                    "CSM saving, catalogue (%)",
                    "CSM saving, plate box (%)",
                ],
                body,
            ),
            "",
        ]
        best = [r for r in group if r["method"] == "csm_best_of" and r["status"] == "ok"]
        n_fb = sum(1 for r in best if r["fell_back"])
        pure = [r for r in group if r["method"] == "csm_pure" and r["status"] == "ok"]
        n_pure = sum(1 for r in pure if r["fell_back"])
        out += [
            f"{n_fb} of {len(best)} requirements fell back to the normal method (CSM best-of); "
            f"{n_pure} of {len(pure)} (CSM pure, scope only).",
            "",
        ]
    return "\n".join(out)


# ----------------------------------------------------------------------------------------------
# Cost
# ----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class CostDesign:
    """A design to cost: ``material_key`` is the key of the cost inputs (``mild_e250``, grade)."""

    material_key: str
    section: str
    mass_per_m: float
    area_per_m: float
    method: str = ""


@dataclass(frozen=True)
class PairCost:
    """Stainless and mild steel designs costed under one scenario, rate and life (per metre)."""

    stainless_initial: cost_mod.InitialCost
    mild_initial: cost_mod.InitialCost
    stainless_lcc: cost_mod.LifeCycle
    mild_lcc: cost_mod.LifeCycle

    @property
    def initial_ratio(self) -> float:
        return self.stainless_initial.total / self.mild_initial.total

    @property
    def lcc_ratio(self) -> float:
        return self.stainless_lcc.total / self.mild_lcc.total

    @property
    def break_even(self) -> int | None:
        return cost_mod.break_even_year(self.mild_lcc.cumulative, self.stainless_lcc.cumulative)


def cost_pair(
    stainless: CostDesign,
    mild: CostDesign,
    protection: cost_mod.Protection,
    environment: cost_mod.Environment,
    scenario: cost_mod.Scenario,
    rate: float,
    years: int,
) -> PairCost:
    """Cost a stainless and a mild steel design with ``cost.initial_cost`` and ``cost.life_cycle``."""
    s0 = cost_mod.initial_cost(
        stainless.mass_per_m, stainless.area_per_m, stainless.material_key, "none", scenario
    )
    m0 = cost_mod.initial_cost(
        mild.mass_per_m, mild.area_per_m, mild.material_key, protection, scenario
    )
    s1 = cost_mod.life_cycle(s0, stainless.material_key, environment, "none", scenario, years, rate)
    m1 = cost_mod.life_cycle(m0, mild.material_key, environment, protection, scenario, years, rate)
    return PairCost(s0, m0, s1, m1)


def _pick_stainless(
    engine: Engine, req: d.Requirement, family: str, grade: str
) -> CostDesign | None:
    normal = engine.sized(req, family, grade, "en_normal").result
    best = engine.sized(req, family, grade, "csm_best_of").result
    choice: tuple[d.DesignResult, str] | None = None
    if normal is not None:
        choice = (normal, "en_normal")
    if best is not None and (choice is None or best.mass_per_m < choice[0].mass_per_m - 1e-9):
        choice = (best, "csm_best_of")
    if choice is None:
        return None
    res, method = choice
    return CostDesign(grade, res.designation, res.mass_per_m, res.surface_area_per_m, method)


def _pick_mild(engine: Engine, req: d.Requirement, family: str) -> CostDesign | None:
    res = engine.sized(req, family, "E250", "is800").result
    if res is None:
        return None
    return CostDesign("mild_e250", res.designation, res.mass_per_m, res.surface_area_per_m, "is800")


def env_grades(grades: Sequence[str], env: str) -> list[str]:
    """Stainless grades costed in an environment (study-spec section 4), restricted to the run."""
    wanted = [ENV_GRADE[env], *COMMON_GRADES]
    return [g for g in wanted if g in grades]


def _mild_variants(env: str) -> tuple[cost_mod.Protection, ...]:
    return ("paint",) if env == "inland" else ("paint", "galvanised")


@dataclass
class CostCase:
    """The designs and matrix of one requirement and family."""

    requirement: d.Requirement
    family: str
    mild: CostDesign
    stainless: dict[str, CostDesign]
    matrix: cost_mod.Matrix
    labels: dict[tuple[str, str, str], str]  # (material, environment, protection) -> label
    pairs: list[
        tuple[str, str, str, str, str]
    ]  # mild label, stainless label, env, protection, grade


def _mild_label(env: str, protection: str) -> str:
    return f"E250 {'painted' if protection == 'paint' else 'galvanised'}, {env}"


def build_cost_case(engine: Engine, req: d.Requirement, family: str) -> CostCase | None:
    mild = _pick_mild(engine, req, family)
    if mild is None:
        return None
    stainless: dict[str, CostDesign] = {}
    for g in engine.grades:
        sd = _pick_stainless(engine, req, family, g)
        if sd is not None:
            stainless[g] = sd
    designs: list[cost_mod.DesignCase] = []
    labels: dict[tuple[str, str, str], str] = {}
    pairs: list[tuple[str, str, str, str, str]] = []
    for env in ENVIRONMENTS:
        for prot in _mild_variants(env):
            lab = _mild_label(env, prot)
            labels[("E250", env, prot)] = lab
            designs.append(
                cost_mod.DesignCase(
                    lab,
                    "mild_e250",
                    mild.mass_per_m,
                    mild.area_per_m,
                    prot,
                    env,
                )
            )
        for g in env_grades(engine.grades, env):
            if g not in stainless:
                continue
            sd = stainless[g]
            lab = f"{g}, {env}"
            labels[(g, env, "none")] = lab
            designs.append(cost_mod.DesignCase(lab, g, sd.mass_per_m, sd.area_per_m, "none", env))
            for prot in _mild_variants(env):
                pairs.append((_mild_label(env, prot), lab, env, prot, g))
    matrix = cost_mod.run_matrix(designs, [(m, s) for m, s, *_ in pairs])
    return CostCase(req, family, mild, stainless, matrix, labels, pairs)


def cost_rows(case: CostCase) -> list[Row]:
    """One row per pair x price set x discount rate x life."""
    lookup = {
        (r.design.label, r.scenario, round(r.discount_rate, 9), r.years): r
        for r in case.matrix.rows
    }
    breaks = {
        (b.mild_label, b.stainless_label, b.scenario, round(b.discount_rate, 9), b.years): b.year
        for b in case.matrix.break_even
    }
    req = case.requirement
    rows: list[Row] = []
    for mild_label, st_label, env, prot, grade in case.pairs:
        sd = case.stainless[grade]
        for sc in cost_mod.SCENARIOS:
            for rate in cost_mod.discount_rates():
                for years in cost_mod.design_lives():
                    key = (round(rate, 9), years)
                    ms = lookup[(st_label, sc.name, *key)]
                    mm = lookup[(mild_label, sc.name, *key)]
                    year = breaks[(mild_label, st_label, sc.name, *key)]
                    rows.append(
                        {
                            "case": req.case,
                            "level": _num(req.level),
                            "family": case.family,
                            "environment": env,
                            "mild_protection": prot,
                            "stainless_material": grade,
                            "stainless_method": sd.method,
                            "stainless_section": sd.section,
                            "stainless_mass_per_m": _r(sd.mass_per_m, "mass kg/m"),
                            "stainless_area_per_m": _r(sd.area_per_m, "area m2/m"),
                            "mild_section": case.mild.section,
                            "mild_mass_per_m": _r(case.mild.mass_per_m, "mass kg/m"),
                            "mild_area_per_m": _r(case.mild.area_per_m, "area m2/m"),
                            "mass_ratio": _r(sd.mass_per_m / case.mild.mass_per_m, "ratio"),
                            "price_set": sc.name,
                            "discount_rate_pct": round(rate * 100.0, 2),
                            "life_years": years,
                            "initial_stainless_per_m": _r(ms.initial.total, "money INR"),
                            "initial_mild_per_m": _r(mm.initial.total, "money INR"),
                            "initial_ratio": _r(ms.initial.total / mm.initial.total, "ratio"),
                            "lcc_stainless_per_m": _r(ms.life_cycle.total, "money INR"),
                            "lcc_mild_per_m": _r(mm.life_cycle.total, "money INR"),
                            "lcc_ratio": _r(ms.life_cycle.total / mm.life_cycle.total, "ratio"),
                            "break_even_year": "none" if year is None else year,
                            "initial_stainless_10m": _r(ms.initial.total * 10, "money INR"),
                            "initial_mild_10m": _r(mm.initial.total * 10, "money INR"),
                            "lcc_stainless_10m": _r(ms.life_cycle.total * 10, "money INR"),
                            "lcc_mild_10m": _r(mm.life_cycle.total * 10, "money INR"),
                            "_used": sorted(
                                {*ms.life_cycle.inputs_used, *mm.life_cycle.inputs_used}
                            ),
                        }
                    )
    return rows


def _base_rate() -> float:
    return cost_mod.discount_rates()[1]


def _cost_markdown(cases: Sequence[CostCase], rows: Sequence[Row]) -> str:
    low_rate, base_rate, high_rate = cost_mod.discount_rates()
    lives = cost_mod.design_lives()
    out = [
        "# Cost comparison: headline requirements",
        "",
        "INR, per metre of member unless stated; a 10 m member costs ten times as much (the model is linear in"
        " length). Initial cost = material + fabrication and erection + protection; life-cycle cost = initial"
        " cost + present value of maintenance over the life (cost-model of `cost.py`, inputs in"
        f" `comparison_cost_inputs.json`, sources in `sources.md`). Base case: base price set, {base_rate:.0%}"
        f" discount rate. The stainless design of each pair is the lighter of its EN normal and CSM best-of"
        " designs; break-even year 0 means stainless is not dearer even at year 0, 'none' means never within"
        " the life. All other requirements and levels are in `cost.csv`.",
        "",
    ]
    for case in cases:
        req = case.requirement
        out += [f"## {req.label}, {case.family}", ""]
        body: list[list[Any]] = []
        lookup = {
            (r.design.label, r.scenario, round(r.discount_rate, 9), r.years): r
            for r in case.matrix.rows
        }
        key = ("base", round(base_rate, 9), lives[0])

        def lcc(
            label: str | None, key: tuple[str, float, int] = key, lk: dict[Any, Any] = lookup
        ) -> Any:
            if label is None:
                return None
            r = lk.get((label, *key))
            return None if r is None else r.life_cycle.total

        entries: list[tuple[str, CostDesign, str | None, str | None, str | None]] = []
        m = case.mild
        entries.append(
            (
                "E250 painted",
                m,
                case.labels.get(("E250", "inland", "paint")),
                case.labels.get(("E250", "coastal", "paint")),
                case.labels.get(("E250", "coastal", "paint")),
            )
        )
        entries.append(
            (
                "E250 galvanised",
                m,
                None,
                case.labels.get(("E250", "coastal", "galvanised")),
                case.labels.get(("E250", "coastal", "galvanised")),
            )
        )
        for g in sorted(case.stainless, key=_material_sort):
            sd = case.stainless[g]
            entries.append(
                (
                    f"{g} ({METHOD_LABEL[sd.method]})",
                    sd,
                    case.labels.get((g, "inland", "none")),
                    case.labels.get((g, "coastal", "none")),
                    None,
                )
            )
        for name, design, inland_label, coastal_label, init_label in entries:
            init_label = inland_label or coastal_label
            init = None
            if init_label is not None:
                init = lookup[(init_label, *key)].initial.total
            li, lc = lcc(inland_label), lcc(coastal_label)
            body.append(
                [
                    name,
                    design.section,
                    _fmt(design.mass_per_m, 2),
                    _fmt(design.area_per_m, 3),
                    _fmt(init, 0),
                    _fmt(None if init is None else init * 10, 0),
                    _fmt(li, 0),
                    _fmt(lc, 0),
                    _fmt(None if li is None else li * 10, 0),
                    _fmt(None if lc is None else lc * 10, 0),
                ]
            )
        out += [
            _md_table(
                [
                    "Design",
                    "Section",
                    "kg/m",
                    "m2/m",
                    "Initial per m",
                    "Initial, 10 m",
                    f"LCC {lives[0]} y inland, per m",
                    f"LCC {lives[0]} y coastal, per m",
                    "LCC inland, 10 m",
                    "LCC coastal, 10 m",
                ],
                body,
            ),
            "",
        ]
        sel = [
            r
            for r in rows
            if r["case"] == req.case
            and r["level"] == _num(req.level)
            and r["family"] == case.family
        ]
        pair_body: list[list[Any]] = []
        for _ml, _sl, env, prot, grade in case.pairs:
            grp = [
                r
                for r in sel
                if r["environment"] == env
                and r["mild_protection"] == prot
                and r["stainless_material"] == grade
            ]

            def pick(price: str, rate: float, years: int, grp: list[Row] = grp) -> Row:
                return next(
                    r
                    for r in grp
                    if r["price_set"] == price
                    and abs(r["discount_rate_pct"] - rate * 100.0) < 1e-6
                    and r["life_years"] == years
                )

            b50 = pick("base", base_rate, lives[0])
            b100 = pick("base", base_rate, lives[1])
            ratios = [r["lcc_ratio"] for r in grp if r["life_years"] == lives[0]]
            pair_body.append(
                [
                    env,
                    "painted" if prot == "paint" else "galvanised",
                    grade,
                    _fmt(b50["mass_ratio"], 3),
                    _fmt(b50["initial_ratio"], 3),
                    _fmt(b50["lcc_ratio"], 3),
                    _fmt(b100["lcc_ratio"], 3),
                    f"{min(ratios):.2f} to {max(ratios):.2f}",
                    b50["break_even_year"],
                    b100["break_even_year"],
                ]
            )
        out += [
            _md_table(
                [
                    "Environment",
                    "Mild steel",
                    "Stainless",
                    "Mass ratio",
                    "Initial cost ratio",
                    f"LCC ratio, {lives[0]} y",
                    f"LCC ratio, {lives[1]} y",
                    f"LCC ratio {lives[0]} y, all prices and rates ({low_rate:.1%} to {high_rate:.0%})",
                    f"Break-even, {lives[0]} y",
                    f"Break-even, {lives[1]} y",
                ],
                pair_body,
            ),
            "",
        ]
    return "\n".join(out)


def sources_markdown(used: Iterable[str], extra_note: str = "") -> str:
    data = cost_mod.load_inputs()
    inputs = data["inputs"]
    ids = sorted({*used, "discount_rate", "design_life"})
    out = [
        "# Cost inputs used and their sources",
        "",
        f"Every number of the cost results comes from `src/stainless_csm/data/comparison_cost_inputs.json`, which"
        f" cites `{COST_SOURCE_NOTE}` by source id (S1 ...). Inputs of category 'price' follow the low, base and"
        " high price set; the others stay at their value unless a run overrides them (the duplex sweep overrides"
        " `price_1_4462`, the sensitivity run overrides `paint_repaint_m2`). Percent inputs are in percent."
        + extra_note,
        "",
        "## Inputs",
        "",
    ]
    body: list[list[Any]] = []
    source_ids: list[str] = []
    for i in ids:
        rec = inputs[i]
        body.append(
            [
                f"`{i}`",
                rec["low"],
                rec["value"],
                rec["high"],
                rec["unit"],
                rec["kind"],
                rec["source_id"],
                rec["source_note"],
            ]
        )
        if rec["source_id"] not in source_ids:
            source_ids.append(rec["source_id"])
    out += [
        _md_table(["Input id", "Low", "Base", "High", "Unit", "Kind", "Source", "Note"], body),
        "",
    ]
    out += ["## Sources", ""]
    srcs = data["sources"]
    for sid in sorted(source_ids, key=lambda s: int(s[1:])):
        s = srcs[sid]
        out.append(
            f"- {sid}: {s['title']}. {s['publisher']}, {s['date']}. Reliability {s['reliability']}. {s['url']}"
        )
    out += [
        "",
        f"The source lines with their dates and reliability keys are those of `{COST_SOURCE_NOTE}`.",
        "",
    ]
    return "\n".join(out)


# ----------------------------------------------------------------------------------------------
# Duplex price sweep
# ----------------------------------------------------------------------------------------------


def interpolate_equal_price(prices: Sequence[float], ratios: Sequence[float]) -> float | None:
    """Price at which the ratio crosses 1 (linear interpolation between the first pair that
    brackets 1), else None."""
    pts = list(zip(prices, ratios, strict=True))
    for (p0, r0), (p1, r1) in itertools.pairwise(pts):
        if r0 == 1.0:
            return p0
        if (r0 - 1.0) * (r1 - 1.0) < 0.0:
            return p0 + (1.0 - r0) * (p1 - p0) / (r1 - r0)
    if ratios and ratios[-1] == 1.0:
        return prices[-1]
    return None


def duplex_sweep_rows(
    stainless: CostDesign,
    mild: CostDesign,
    req: d.Requirement,
    family: str,
    prices: Sequence[float] = PRICE_SWEEP,
    grade: str = SWEEP_GRADE,
) -> list[Row]:
    """The duplex price sweep for one requirement and family: both environments, both mild steel
    protections of the coastal case, 50 years, 10 % discount rate."""
    years = cost_mod.design_lives()[0]
    rate = _base_rate()
    price_id: str = cost_mod.load_inputs()["materials"][grade]["price_id"]
    rows: list[Row] = []
    for env in ENVIRONMENTS:
        for prot in _mild_variants(env):
            ratios: list[float] = []
            block: list[Row] = []
            for p in prices:
                sc = cost_mod.BASE.with_overrides(**{price_id: float(p)})
                pc = cost_pair(stainless, mild, prot, env, sc, rate, years)
                ratios.append(pc.lcc_ratio)
                block.append(
                    {
                        "case": req.case,
                        "level": _num(req.level),
                        "family": family,
                        "environment": env,
                        "mild_protection": prot,
                        "stainless_material": grade,
                        "stainless_section": stainless.section,
                        "duplex_price_inr_per_kg": p,
                        "initial_ratio": _r(pc.initial_ratio, "ratio"),
                        "lcc_ratio_50y": _r(pc.lcc_ratio, "ratio"),
                        "break_even_year_50y": "none" if pc.break_even is None else pc.break_even,
                    }
                )
            equal = interpolate_equal_price(list(prices), ratios)
            if equal is not None:
                note = ""
            elif all(r < 1.0 for r in ratios):
                note = "stainless cheaper across the range"
            else:
                note = "stainless dearer across the range"
            for row in block:
                row["equal_lcc_price_inr_per_kg"] = (
                    "none in range" if equal is None else _r(equal, "price INR/kg")
                )
                row["equal_lcc_note"] = note
            rows.extend(block)
    return rows


# ----------------------------------------------------------------------------------------------
# Sensitivity
# ----------------------------------------------------------------------------------------------


def sensitivity_rows(
    stainless: CostDesign, mild: CostDesign, base_env: str = SENSITIVITY_BASE_ENV
) -> tuple[float, list[Row]]:
    """Tornado data of one pair (the ``figures.SensitivityRow`` structure) and the base ratio.

    Base: base prices, 10 %, 50 years, ``base_env``, painted mild steel at 720 INR/m2. Each row
    changes one parameter. The repaint basis rows use the ISSDA 5,500 INR/t of steel (S12, converted
    to INR/m2 by the mass over area of the mild steel section) for the low setting and the 1,000
    INR/m2 top of the range (S11) for the high one."""
    low_rate, base_rate, high_rate = cost_mod.discount_rates()
    life_low, life_high = cost_mod.design_lives()
    env: cost_mod.Environment = base_env  # type: ignore[assignment]

    def ratio(
        scenario: cost_mod.Scenario = cost_mod.BASE,
        rate: float = base_rate,
        years: int = life_low,
        environment: cost_mod.Environment = env,
        protection: cost_mod.Protection = "paint",
    ) -> float:
        return cost_pair(stainless, mild, protection, environment, scenario, rate, years).lcc_ratio

    issda_m2 = (
        cost_mod.input_range("issda_repaint_per_t")[1] / 1000.0 * mild.mass_per_m / mild.area_per_m
    )
    base_repaint = cost_mod.input_range("paint_repaint_m2")
    base = ratio()
    rows: list[Row] = [
        _sens(
            "Price set",
            "low prices",
            "high prices",
            ratio(cost_mod.LOW),
            ratio(cost_mod.HIGH),
            base,
        ),
        _sens(
            "Discount rate",
            f"{low_rate:.1%}",
            f"{high_rate:.0%}",
            ratio(rate=low_rate),
            ratio(rate=high_rate),
            base,
        ),
        _sens(
            "Design life",
            f"{life_low} years",
            f"{life_high} years",
            ratio(years=life_low),
            ratio(years=life_high),
            base,
        ),
        _sens(
            "Environment",
            "inland",
            "coastal",
            ratio(environment="inland"),
            ratio(environment="coastal"),
            base,
        ),
        _sens(
            "Repaint cost basis",
            f"ISSDA 5,500 INR/t (about {issda_m2:.0f} INR/m2)",
            f"{base_repaint[2]:,.0f} INR/m2",
            ratio(cost_mod.BASE.with_overrides(paint_repaint_m2=issda_m2)),
            ratio(cost_mod.BASE.with_overrides(paint_repaint_m2=base_repaint[2])),
            base,
        ),
        _sens(
            "Mild steel protection",
            "galvanised",
            "painted (base)",
            ratio(protection="galvanised"),
            base,
            base,
        ),
    ]
    return base, rows


def _sens(parameter: str, low: str, high: str, r_low: float, r_high: float, base: float) -> Row:
    return {
        "parameter": parameter,
        "low_label": low,
        "high_label": high,
        "ratio_low": _r(r_low, "ratio"),
        "ratio_base": _r(base, "ratio"),
        "ratio_high": _r(r_high, "ratio"),
    }


# ----------------------------------------------------------------------------------------------
# Figure data
# ----------------------------------------------------------------------------------------------


def _mass_points(rows: Sequence[Row]) -> dict[str, dict[str, list[Row]]]:
    """``figures.MassPoint`` fields per family and method ('normal' holds E250 and EN normal)."""
    out: dict[str, dict[str, list[Row]]] = {
        f: {"normal": [], "csm": [], "csm_pure": []} for f in FAMILIES
    }
    key = {"is800": "normal", "en_normal": "normal", "csm_best_of": "csm", "csm_pure": "csm_pure"}
    for r in rows:
        if r["status"] != "ok":
            continue
        out[r["family"]][key[r["method"]]].append(
            {
                "case": r["case"],
                "level": r["level"],
                "material": r["material"],
                "mass_per_m": r["mass_per_m"],
                "method": "csm" if key[r["method"]] != "normal" else "normal",
                "designation": r["section"],
            }
        )
    return out


def _saving_points(rows: Sequence[Row]) -> list[Row]:
    """``figures.SavingPoint`` data: CSM best-of saving over the normal method against lambda_p,cs."""
    out: list[Row] = []
    for r in rows:
        if r["method"] != "csm_best_of" or r["status"] != "ok" or r["case"] == "C":
            continue
        if r.get("lambda_p_cs") is None or r.get("saving_vs_normal_pct") is None:
            continue
        out.append(
            {
                "material": r["material"],
                "slenderness": r["lambda_p_cs"],
                "saving": round(r["saving_vs_normal_pct"] / 100.0, 6),
                "label": r["section"],
                "family": r["family"],
                "case": r["case"],
                "level": r["level"],
            }
        )
    return out


def _initial_dict(ic: cost_mod.InitialCost) -> Row:
    return {
        "material_key": ic.material_key,
        "protection": ic.protection,
        "length_m": ic.length_m,
        "mass_kg": _r(ic.mass_kg, "mass kg/m"),
        "surface_area_m2": _r(ic.surface_area_m2, "area m2/m"),
        "material": _r(ic.material, "money INR"),
        "fabrication": _r(ic.fabrication, "money INR"),
        "protection_cost": _r(ic.protection_cost, "money INR"),
        "total": _r(ic.total, "money INR"),
    }


def _headline_figures(case: CostCase) -> Row:
    """Cumulative curves (base prices, 10 %, 100 years), break-even years and initial cost
    breakdowns (50 years life-cycle totals) of one headline requirement and family."""
    base_rate = _base_rate()
    life50, life100 = cost_mod.design_lives()
    lookup = {
        (r.design.label, r.scenario, round(r.discount_rate, 9), r.years): r
        for r in case.matrix.rows
    }
    breaks = {
        (b.mild_label, b.stainless_label, b.scenario, round(b.discount_rate, 9), b.years): b.year
        for b in case.matrix.break_even
    }
    curves: list[Row] = []
    breakdowns: list[Row] = []
    for label in sorted({r.design.label for r in case.matrix.rows}):
        r100 = lookup[(label, "base", round(base_rate, 9), life100)]
        r50 = lookup[(label, "base", round(base_rate, 9), life50)]
        dsg = r100.design
        curves.append(
            {
                "label": label,
                "material": dsg.material_key,
                "environment": dsg.environment,
                "protection": dsg.protection,
                "cumulative": [round(v, 2) for v in r100.life_cycle.cumulative],
                "text": "E250" if dsg.material_key == "mild_e250" else dsg.material_key,
            }
        )
        breakdowns.append(
            {
                "label": label,
                "material": dsg.material_key,
                "environment": dsg.environment,
                "initial": _initial_dict(r50.initial),
                "lifecycle_total_50y": _r(r50.life_cycle.total, "money INR"),
            }
        )
    be_paint: dict[str, int | None] = {}
    be_galv: dict[str, int | None] = {}
    for mild_label, st_label, _env, prot, _grade in case.pairs:
        target = be_paint if prot == "paint" else be_galv
        target[st_label] = breaks[(mild_label, st_label, "base", round(base_rate, 9), life100)]
    return {
        "case": case.requirement.case,
        "level": _num(case.requirement.level),
        "family": case.family,
        "note": f"base prices, discount rate {base_rate:.0%}, {life100} years, per metre of member",
        "curves": curves,
        "break_even_vs_painted": be_paint,
        "break_even_vs_galvanised": be_galv,
        "breakdowns": breakdowns,
    }


def _envelope_data(engine: Engine, req: d.Requirement, family: str) -> list[Row]:
    """N-M capacity envelopes (N in kN, M in kN m) of the lightest normal-method designs."""
    if req.is_tension:
        return []
    from stainless_csm.comparison import figures  # lazy: matplotlib is an optional extra

    out: list[Row] = []
    for material in ("E250", *engine.grades):
        s = engine.sized(req, family, material, "is800" if material == "E250" else "en_normal")
        if s.result is None:
            continue
        section = figures.find_section(s.result)
        env = d.capacity_envelope(section, engine.materials[material], 25)
        out.append(
            {
                "material": material,
                "section": s.result.designation,
                "utilisation": _r(s.result.utilisation, "utilisation"),
                "points_kN_kNm": [[round(n / 1e3, 2), round(m / 1e6, 3)] for n, m in env],
            }
        )
    return out


def figure_inputs(results: Mapping[str, Any]) -> dict[str, Any]:
    """Rebuild the data objects of ``figures`` from a ``results.json`` structure (no recomputing)."""
    from stainless_csm.comparison import figures

    def points(rows: Sequence[Mapping[str, Any]]) -> list[figures.MassPoint]:
        return [
            figures.MassPoint(
                r["case"], r["level"], r["material"], r["mass_per_m"], r["method"], r["designation"]
            )
            for r in rows
        ]

    mass = {
        fam: {method: points(rows) for method, rows in by.items()}
        for fam, by in results["mass_points"].items()
    }
    saving = [
        figures.SavingPoint(p["material"], p["slenderness"], p["saving"], p["label"])
        for p in results["saving_points"]
    ]
    cost_figs: list[dict[str, Any]] = []
    for item in results["cost_figures"]:
        curves = [
            figures.CostCurve(
                c["label"], c["material"], c["environment"], c["cumulative"], c["text"]
            )
            for c in item["curves"]
        ]
        bars = []
        for b in item["breakdowns"]:
            i = b["initial"]
            ic = cost_mod.InitialCost(
                i["material_key"],
                i["protection"],
                i["length_m"],
                i["mass_kg"],
                i["surface_area_m2"],
                i["material"],
                i["fabrication"],
                i["protection_cost"],
                i["total"],
            )
            bars.append(
                figures.CostBreakdown(b["label"], b["material"], ic, b["lifecycle_total_50y"])
            )
        cost_figs.append(
            {
                "case": item["case"],
                "level": item["level"],
                "family": item["family"],
                "note": item["note"],
                "curves": curves,
                "break_even": item["break_even_vs_painted"],
                "breakdowns": bars,
            }
        )
    sens = []
    for entry in results["sensitivity"]["pairs"]:
        sens.append(
            {
                "case": entry["case"],
                "level": entry["level"],
                "family": entry["family"],
                "grade": entry["stainless_material"],
                "base_ratio": entry["base_ratio"],
                "rows": [
                    figures.SensitivityRow(
                        r["parameter"],
                        r["low_label"],
                        r["high_label"],
                        r["ratio_low"],
                        r["ratio_high"],
                    )
                    for r in entry["rows"]
                ],
            }
        )
    return {"mass_points": mass, "saving_points": saving, "cost": cost_figs, "sensitivity": sens}


# ----------------------------------------------------------------------------------------------
# README
# ----------------------------------------------------------------------------------------------


def _columns_md(columns: Sequence[tuple[str, str]]) -> str:
    return "\n".join(f"- `{name}`: {text}" for name, text in columns)


def readme_text() -> str:
    rounding = ", ".join(f"{k} {v} decimals" for k, v in ROUNDING.items())
    return f"""# Results of the mild steel against stainless steel study

Written by `python -m stainless_csm.comparison.study` (or `run_study(outdir)` in
`stainless_csm/comparison/study.py`). One command re-runs everything and overwrites these files; there is
no timestamp, so identical inputs give identical files. The specification is `docs/comparison/study-spec.md`.
Scope: cross-section level only (IS 800:2026 for E250, EN 1993-1-4:2025 for stainless), loads are design
values, money is INR, ratios are stainless over mild steel. Rounding is fixed: {rounding}. Rows are sorted by
case, level, family, material, method. In CSV files an empty cell means not applicable.

Methods: `is800` (E250), `en_normal` (stainless normal method), `csm_best_of` (CSM with the normal-method
fall-back and the better-of rule: the sizing the study uses), `csm_pure` (raw CSM, `better_of=False`: it falls
back only where Annex B does not apply).

Cost designs: the stainless design of a cost pair is the lighter of its `en_normal` and `csm_best_of` designs of
the same family (a tie goes to `en_normal`), paired with the E250 design of that family. Inland: 1.4301, 1.4162,
1.4462 against painted E250. Coastal: 1.4404, 1.4162, 1.4462 against painted and against galvanised E250.
Break-even year 0 means stainless is not dearer than mild steel at year 0; `none` means never within the life.

## Files

### sizes.csv, sizes.md
Every requirement (cases A to D, five levels each), material and method, in both section families.
Case C is kept and marked '{CASE_C_NOTE}'. Columns of `sizes.csv`:

{_columns_md(SIZE_COLUMNS)}

`sizes.md` is the same content as tables per requirement (short fall-back reason only).

### mass_summary.md
Per case and level: lightest mass by material and method, mass ratio to mild steel (E250 of the same family),
CSM saving over the normal method (best-of and pure), and a count line of the requirements (grade x section
family) that fell back to the normal method.

### cost.csv, cost.md, sources.md
`cost.csv`: every requirement and family, every pair, price set (low, base, high), discount rate (7.3, 10, 12 %)
and life (50, 100 years). `cost.md`: the headline requirements (A 500 kN, B 100 kN m, D 500 kN) at the base
case with ranges. `sources.md`: the ids of the cost inputs used, their low, base and high values and their source
lines from `docs/comparison/cost-data.md`. Columns of `cost.csv`:

{_columns_md(COST_COLUMNS)}

### duplex_sweep.csv
The duplex (1.4462) plate price swept from 320 to 700 INR/kg in steps of 20 for the headline requirements, both
families, inland and coastal (coastal against painted and galvanised E250), 50 years, 10 %, base prices for all
other inputs. Columns:

{_columns_md(SWEEP_COLUMNS)}

### sensitivity.csv
Tornado data (the `figures.SensitivityRow` structure) of the pairs of the headline requirements: one row per
parameter, LCC ratio stainless / mild at the low setting, the base case and the high setting. Base case: base
prices, 10 %, 50 years, coastal, painted E250 at 720 INR/m2. The repaint basis row compares the ISSDA
5,500 INR/t of steel (converted to INR/m2 by the mass over the area of the mild steel section) with the
1,000 INR/m2 top of the range; the protection row compares galvanised with painted (base). Columns:

{_columns_md(SENSITIVITY_COLUMNS)}

### results.json
Everything the figures need: `meta`, `sizes` (the rows of `sizes.csv`), `mass_points` (the fields of
`figures.MassPoint` per family and method), `saving_points` (`figures.SavingPoint`), `cost_figures` (cumulative
curves, break-even years and initial cost breakdowns of the headline requirements, per family),
`envelopes` (N-M capacity envelopes of the headline compression requirements), `duplex_sweep`, `sensitivity`
(`primary` pair and `pairs`), `cost_headline` (the headline rows of `cost.csv` at base prices and 10 %) and
`fallback_counts`. `study.figure_inputs(results)` rebuilds the `figures` data objects from it.
"""


# ----------------------------------------------------------------------------------------------
# Run
# ----------------------------------------------------------------------------------------------


def _strip_private(row: Mapping[str, Any]) -> Row:
    return {k: v for k, v in row.items() if not k.startswith("_")}


def _is_headline(req: d.Requirement, headline: Sequence[d.Requirement]) -> bool:
    return any(h.case == req.case and h.level == req.level for h in headline)


def run_study(
    outdir: str | Path = DEFAULT_OUTDIR,
    *,
    cases: Sequence[str] = ("A", "B", "C", "D"),
    levels: Mapping[str, Sequence[float]] | None = None,
    grades: Sequence[str] = d.STAINLESS_GRADES,
    headline: Sequence[d.Requirement] = HEADLINE,
    prices: Sequence[float] = PRICE_SWEEP,
    progress: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    """Run the study and write every file into ``outdir``; returns the ``results.json`` structure.

    ``cases``, ``levels`` (per case, kN or kN m) and ``grades`` reduce the grid (the tests use two
    levels and two grades); ``headline`` are the requirements costed in ``cost.md``, the sweep, the
    sensitivity and the figure data (they are costed even when not in the grid)."""
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    say = progress or (lambda _msg: None)
    engine = Engine(grades)
    grid = make_grid(cases, levels, grades)

    say("sizing")
    rows = size_rows(engine, grid)
    public_rows = [_strip_private(r) for r in rows]
    _write_csv(out / "sizes.csv", [c for c, _ in SIZE_COLUMNS], public_rows)
    (out / "sizes.md").write_text(sizes_markdown(rows) + "\n", encoding="utf-8")
    (out / "mass_summary.md").write_text(mass_summary_markdown(rows) + "\n", encoding="utf-8")

    say("costs")
    cost_reqs = list(grid.requirements())
    for h in headline:
        if not _is_headline(h, cost_reqs):
            cost_reqs.append(h)
    all_cost_rows: list[Row] = []
    headline_cases: list[CostCase] = []
    used: set[str] = set()
    for req in cost_reqs:
        for family in FAMILIES:
            case = build_cost_case(engine, req, family)
            if case is None:
                continue
            crows = cost_rows(case)
            for r in crows:
                used.update(r["_used"])
            all_cost_rows.extend(crows)
            if _is_headline(req, headline):
                headline_cases.append(case)
    # the grid requirements are in cost.csv; extra headline ones are kept in the file too
    all_cost_rows.sort(
        key=lambda r: (
            r["case"],
            r["level"],
            FAMILIES.index(r["family"]),
            r["environment"],
            r["mild_protection"],
            _material_sort(r["stainless_material"]),
            ("low", "base", "high").index(r["price_set"]),
            r["discount_rate_pct"],
            r["life_years"],
        )
    )
    _write_csv(
        out / "cost.csv", [c for c, _ in COST_COLUMNS], [_strip_private(r) for r in all_cost_rows]
    )
    headline_cases.sort(
        key=lambda c: (c.requirement.case, c.requirement.level, FAMILIES.index(c.family))
    )
    (out / "cost.md").write_text(
        _cost_markdown(headline_cases, all_cost_rows) + "\n", encoding="utf-8"
    )

    say("duplex sweep and sensitivity")
    sweep_rows: list[Row] = []
    sens_rows: list[Row] = []
    sens_pairs: list[Row] = []
    for case in headline_cases:
        if SWEEP_GRADE in case.stainless:
            sweep_rows.extend(
                duplex_sweep_rows(
                    case.stainless[SWEEP_GRADE], case.mild, case.requirement, case.family, prices
                )
            )
            used.add(cost_mod.load_inputs()["materials"][SWEEP_GRADE]["price_id"])
        for g in sorted(case.stainless, key=_material_sort):
            base, srows = sensitivity_rows(case.stainless[g], case.mild)
            used.add("paint_repaint_m2")
            used.add("issda_repaint_per_t")
            pair = {
                "case": case.requirement.case,
                "level": _num(case.requirement.level),
                "family": case.family,
                "stainless_material": g,
                "stainless_section": case.stainless[g].section,
                "mild_section": case.mild.section,
                "base_ratio": _r(base, "ratio"),
                "rows": srows,
            }
            sens_pairs.append(pair)
            for sr in srows:
                sens_rows.append(
                    {k: v for k, v in pair.items() if k not in ("rows", "base_ratio")} | sr
                )
    _write_csv(out / "duplex_sweep.csv", [c for c, _ in SWEEP_COLUMNS], sweep_rows)
    _write_csv(out / "sensitivity.csv", [c for c, _ in SENSITIVITY_COLUMNS], sens_rows)
    (out / "sources.md").write_text(sources_markdown(used) + "\n", encoding="utf-8")

    say("results.json")
    primary = next(
        (
            p
            for p in sens_pairs
            if p["family"] == "plate box" and p["stainless_material"] == ENV_GRADE["coastal"]
        ),
        sens_pairs[0] if sens_pairs else None,
    )
    envelopes: list[Row] = []
    for h in headline:
        if h.is_tension:
            continue
        for family in FAMILIES:
            envelopes.append(
                {
                    "case": h.case,
                    "level": _num(h.level),
                    "family": family,
                    "curves": _envelope_data(engine, h, family),
                }
            )
    base_rate = _base_rate()
    headline_rows = [
        r
        for r in all_cost_rows
        if _is_headline(d.Requirement(r["case"], r["level"]), headline)
        and r["price_set"] == "base"
        and abs(r["discount_rate_pct"] - base_rate * 100.0) < 1e-6
    ]
    fb = {
        m: {
            "fell_back": sum(1 for r in rows if r["method"] == m and r["fell_back"]),
            "total": sum(1 for r in rows if r["method"] == m and r["status"] == "ok"),
        }
        for m in ("csm_best_of", "csm_pure")
    }
    results: dict[str, Any] = {
        "meta": {
            "description": "Mild steel (IS 800:2026) against stainless steel (EN 1993-1-4:2025), "
            "cross-section level; see README.md",
            "rounding": ROUNDING,
            "cases": list(grid.cases),
            "levels": {c: list(v) for c, v in grid.levels.items()},
            "grades": list(grid.grades),
            "families": list(FAMILIES),
            "headline": [{"case": h.case, "level": _num(h.level)} for h in headline],
            "price_sweep": list(prices),
            "discount_rates_pct": [round(r * 100.0, 2) for r in cost_mod.discount_rates()],
            "design_lives": list(cost_mod.design_lives()),
        },
        "sizes": public_rows,
        "mass_points": _mass_points(rows),
        "saving_points": _saving_points(rows),
        "cost_figures": [_headline_figures(c) for c in headline_cases],
        "envelopes": envelopes,
        "duplex_sweep": sweep_rows,
        "sensitivity": {"primary": primary, "pairs": sens_pairs},
        "cost_headline": [_strip_private(r) for r in headline_rows],
        "fallback_counts": fb,
    }
    (out / "results.json").write_text(
        json.dumps(results, indent=1, ensure_ascii=True) + "\n", encoding="utf-8"
    )
    (out / "README.md").write_text(readme_text(), encoding="utf-8")
    return results


def load_results(path: str | Path = DEFAULT_OUTDIR / "results.json") -> dict[str, Any]:
    """Read a ``results.json`` written by ``run_study``."""
    data: dict[str, Any] = json.loads(Path(path).read_text(encoding="utf-8"))
    return data


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m stainless_csm.comparison.study", description=__doc__.splitlines()[0]
    )
    parser.add_argument("--out", type=Path, default=DEFAULT_OUTDIR, help="output directory")
    args = parser.parse_args(argv)
    start = time.perf_counter()
    last = [start]

    def progress(msg: str) -> None:
        now = time.perf_counter()
        print(f"[{now - start:6.1f} s] {msg}")
        last[0] = now

    run_study(args.out, progress=progress)
    print(f"[{time.perf_counter() - start:6.1f} s] done: {args.out}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
