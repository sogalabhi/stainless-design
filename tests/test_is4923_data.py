"""Consistency checks on the IS 4923:1997 hollow section tables (transcribed from a scan).

Every row is checked against the physics of the section: weight = 0.785 x area, r = sqrt(I/A),
Z = I / (D/2), plastic/elastic modulus ratio between 1.1 and 1.4, and finally against the
Annex A geometry itself (rounded hollow section, outer corner radius 2t, inner radius t),
integrated numerically.  The printed values are rounded to 2 decimals (the Amendment No. 2 rows
to integers), so tolerances allow for that plus the standard's own rounding; a transcription
slip is normally several percent or more.
"""

from __future__ import annotations

import itertools
import json
import math
import re
from pathlib import Path

import pytest

DATA = (
    Path(__file__).resolve().parents[1] / "src" / "stainless_csm" / "data" / "is4923_sections.json"
)
DOC = json.loads(DATA.read_text(encoding="utf-8"))

# Row counts as counted on the printed pages (hard-coded on purpose).
ROW_COUNTS = {
    "table_1_square": 62,  # Table 1: 58 sizes (D 25 to 150) + Amendment No. 2: four 180 x 180
    "table_2_rectangular": 26,  # Table 2: 26 sizes (50 x 25 to 172 x 92)
}
TABLE1_PRINTED = 58
AMENDMENT_ROWS = 4

# Rows whose PRINTED values are inconsistent (misprints in the standard), as
# (table, designation, check). The reasons are in the JSON `errata_suspected` list.
EXEMPT: set[tuple[str, str, str]] = {
    ("table_1_square", "75.0 x 75.0 x 3.2", "Z:Z"),
    ("table_1_square", "180 x 180 x 6", "model:S"),
    ("table_2_rectangular", "96.0 x 48.0 x 4.0", "r:rxx"),
    ("table_2_rectangular", "122.0 x 61.0 x 3.6", "r:ryy"),
}


def rows(table: str) -> list[dict]:
    return DOC[table]


def close(x: float, ref: float, rel: float, absolute: float) -> bool:
    return abs(x - ref) <= rel * abs(ref) + absolute


def model(depth: float, width: float, t: float, n: int = 3000) -> tuple[float, float, float]:
    """Area (cm2), I about the axis parallel to the width (cm4) and plastic modulus (cm3) of a
    rounded hollow section: outer corner radius 2t, inner radius t (Annex A)."""
    ro, ri = 2 * t, t

    def span(y: float, h: float, w: float, r: float) -> float:
        d = abs(y) - (h / 2 - r)
        return w if d <= 0 else w - 2 * (r - math.sqrt(max(r * r - d * d, 0.0)))

    dy = depth / n
    area = inertia = moment = 0.0
    for i in range(n):
        y = -depth / 2 + (i + 0.5) * dy
        wid = span(y, depth, width, ro)
        if abs(y) <= depth / 2 - t:
            wid -= span(y, depth - 2 * t, width - 2 * t, ri)
        area += wid * dy
        inertia += wid * y * y * dy
        moment += wid * abs(y) * dy
    return area / 100, inertia / 1e4, moment / 1e3


def check_row(table: str, row: dict) -> list[tuple[str, str]]:
    bad: list[tuple[str, str]] = []

    def fail(name: str, msg: str) -> None:
        bad.append((name, msg))

    a, w = row["a"], row["w"]
    coarse = "source" in row  # Amendment No. 2 rows: I, Z, S printed as integers
    i_abs = 0.5 if coarse else 0.006
    # weight = 0.785 x area (7850 kg/m3): printed to 0.01 kg/m
    if not close(w, 0.785 * a, 0.004, 0.011):
        fail("mass", f"w={w} vs 0.785a={0.785 * a:.3f}")

    if table == "table_1_square":
        axes = [("I", "r", "Z", "S", row["D"], row["D"])]
    else:
        axes = [
            ("Ixx", "rxx", "Zxx", "Sxx", row["D"], row["B"]),
            ("Iyy", "ryy", "Zyy", "Syy", row["B"], row["D"]),
        ]
    for i_n, r_n, z_n, s_n, depth, width in axes:
        inertia, r, z, s = row[i_n], row[r_n], row[z_n], row[s_n]
        # r = sqrt(I/A): 0.8 % plus rounding of r (0.005) and of I and A
        r_calc = math.sqrt(inertia / a)
        if abs(r - r_calc) > 0.008 * r_calc + 0.006 + (0.003 if coarse else 0):
            fail(f"r:{r_n}", f"{r_n}={r} vs sqrt({i_n}/a)={r_calc:.3f}")
        # Z = I / (D/2)
        z_calc = inertia / (depth / 20.0)
        if abs(z - z_calc) > 0.005 * z_calc + i_abs + 0.006:
            fail("Z:Z", f"{z_n}={z} vs {i_n}/(h/2)={z_calc:.2f}")
        # shape factor S/Z of a hollow rectangle of this thickness lies between 1.1 and 1.4
        if not 1.1 <= s / z <= 1.4:
            fail("S/Z", f"{s_n}/{z_n}={s / z:.3f}")
        # geometry: area, I and S of the Annex A section, 2.5 % (rounding of the standard's
        # own arithmetic plus a slightly different radius rule in Amendment No. 2)
        m_area, m_i, m_s = model(depth, width, row["t"])
        if not close(a, m_area, 0.025, 0.01):
            fail("model:a", f"a={a} vs model {m_area:.3f}")
        if not close(inertia, m_i, 0.025, 0.01):
            fail("model:I", f"{i_n}={inertia} vs model {m_i:.2f}")
        if not close(s, m_s, 0.025, 0.01):
            fail("model:S", f"{s_n}={s} vs model {m_s:.2f}")
        if not close(z, m_i / (depth / 20.0), 0.025, 0.01):
            fail("model:Z", f"{z_n}={z} vs model {m_i / (depth / 20.0):.2f}")
    # geometry sanity
    if not row["t"] < min(row["D"], row.get("B", row["D"])) / 2:
        fail("geometry", "thickness too large")
    if table == "table_2_rectangular" and not row["D"] > row["B"]:
        fail("geometry", "D must exceed B")
    return bad


def all_failures(table: str) -> list[str]:
    out = []
    for row in rows(table):
        for name, msg in check_row(table, row):
            if (table, row["designation"], name) not in EXEMPT:
                out.append(f"{row['designation']} [{name}] {msg}")
    return out


# ---------------------------------------------------------------- tests


def test_header_present() -> None:
    h = DOC["header"]
    assert "IS 4923:1997" in h["standard"]
    assert "not part of EN 1993-1-4" in h["note"]
    assert "nominal" in h["note"] and "OCR" in h["note"]
    for table in ROW_COUNTS:
        assert table in h["tables"]
        assert set(h["tables"][table]["fields"]) <= set(rows(table)[0])
        for field in h["tables"][table]["fields"].values():
            assert field["unit"] and field["desc"]


@pytest.mark.parametrize(("table", "count"), ROW_COUNTS.items())
def test_row_counts(table: str, count: int) -> None:
    assert len(rows(table)) == count


def test_amendment_rows() -> None:
    sq = rows("table_1_square")
    assert sum("source" in r for r in sq) == AMENDMENT_ROWS
    assert len(sq) - AMENDMENT_ROWS == TABLE1_PRINTED
    assert [r["designation"] for r in sq[-AMENDMENT_ROWS:]] == [
        f"180 x 180 x {t}" for t in (4, 5, 6, 8)
    ]
    assert all("Amendment No. 2" in r["source"] for r in sq[-AMENDMENT_ROWS:])


@pytest.mark.parametrize("table", ROW_COUNTS)
def test_no_duplicates_and_positive(table: str) -> None:
    designations = [r["designation"] for r in rows(table)]
    assert len(designations) == len(set(designations))
    for row in rows(table):
        for key, value in row.items():
            if key in ("designation", "source"):
                continue
            assert isinstance(value, int | float), (row["designation"], key)
            assert value > 0, (row["designation"], key)


@pytest.mark.parametrize("table", ROW_COUNTS)
def test_designation_matches_dimensions(table: str) -> None:
    for row in rows(table):
        parts = [float(p) for p in re.split(r"\s*x\s*", row["designation"])]
        assert len(parts) == 3, row["designation"]
        if table == "table_1_square":
            assert parts == [row["D"], row["D"], row["t"]], row["designation"]
        else:
            assert parts == [row["D"], row["B"], row["t"]], row["designation"]


@pytest.mark.parametrize("table", ROW_COUNTS)
def test_row_consistency(table: str) -> None:
    fails = all_failures(table)
    assert not fails, "\n" + "\n".join(fails)


def test_errata_list_matches_exemptions() -> None:
    listed = {(e["table"], e["row"], e["check"]) for e in DOC["header"]["errata_suspected"]}
    assert listed == EXEMPT
    for e in DOC["header"]["errata_suspected"]:
        assert e["reason"]
        assert e["row"] in {r["designation"] for r in rows(e["table"])}


def test_exemptions_are_needed() -> None:
    """An exemption that no longer matches a failing check is stale."""
    for table, des, check in EXEMPT:
        row = next(r for r in rows(table) if r["designation"] == des)
        assert check in {name for name, _ in check_row(table, row)}, (des, check)


def test_ocr_corrections() -> None:
    corr = DOC["header"]["ocr_corrections"]
    assert corr  # non-empty
    seen = set()
    for c in corr:
        assert c["table"] in ROW_COUNTS
        assert c["text_read"] != str(c["value_used"])
        assert c["verified"]
        row = next((r for r in rows(c["table"]) if r["designation"] == c["designation"]), None)
        assert row is not None, c
        if c["field"] == "designation":
            assert c["value_used"] == row["designation"]
        else:
            assert row[c["field"]] == c["value_used"], c
        key = (c["table"], c["designation"], c["field"])
        assert key not in seen, key
        seen.add(key)
    assert len(corr) == 22
    # the corrections named in the transcription brief
    assert {"49.5 x 49.5 x 4.5", "63.5 x 63.5 x 3.2", "96.0 x 48.0 x 3.2"} & {
        c["designation"] for c in corr
    }


def test_printed_corrections() -> None:
    for p in DOC["header"]["printed_corrections"]:
        row = next(r for r in rows(p["table"]) if r["designation"] == p["designation"])
        assert row[p["field"]] == p["value_used"] != p["printed"]
        assert p["reason"]


def test_monotonic_within_depth() -> None:
    """Within one depth (and width) mass, area, I, Z and S rise with thickness."""
    for table in ROW_COUNTS:
        groups: dict[tuple, list[dict]] = {}
        for row in rows(table):
            groups.setdefault((row["D"], row.get("B")), []).append(row)
        keys = [k for k in rows(table)[0] if k not in ("designation", "source", "D", "B", "t")]
        for g in groups.values():
            for p, q in itertools.pairwise(g):
                assert q["t"] > p["t"], q["designation"]
                for key in keys:
                    if key in ("r", "rxx", "ryy"):
                        continue  # r falls slightly with thickness at fixed D
                    assert q[key] > p[key], (q["designation"], key)
