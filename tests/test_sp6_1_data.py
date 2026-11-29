"""Consistency checks on the SP 6(1):1964 section tables (transcribed from a scan).

The tables are printed to a fixed number of decimals, so every comparison allows for
rounding of the printed inputs plus a small relative allowance for the handbook's own
arithmetic (it rounds r and Z from unrounded I, a). A transcription slip (a wrong digit)
is normally several percent or more, so these tolerances catch it.
"""

from __future__ import annotations

import itertools
import json
import math
from pathlib import Path

import pytest

DATA = (
    Path(__file__).resolve().parents[1] / "src" / "stainless_csm" / "data" / "sp6_1_sections.json"
)
DOC = json.loads(DATA.read_text(encoding="utf-8"))

# Row counts as counted on the printed pages (hard-coded on purpose).
ROW_COUNTS = {
    "table_I_beams": 65,  # JB 4 + LB 17 + MB 14 + WB 13 + HB 17
    "table_II_channels": 27,  # JC 5 + LC 11 + MC 11
    "table_III_equal_angles": 72,  # 19 size groups
    "table_IV_unequal_angles": 65,  # 18 size groups
    "table_V_bulb_angles": 19,
    "table_VI_tee_bars": 23,  # NT 8 + HT 4 + ST 4 + LT 3 + JT 4
}
SERIES_COUNTS = {"JB": 4, "LB": 17, "MB": 14, "WB": 13, "HB": 17}

# Rows whose PRINTED values are inconsistent (misprints in the handbook).
# Key: (table, row id, check name).  Reason is in the JSON `errata_suspected` list.
EXEMPT: set[tuple[str, str, str]] = {
    ("table_I_beams", "ISHB 150 w=30.6", "Z:Zyy"),
    ("table_I_beams", "ISHB 150 w=34.6", "Z:Zyy"),
    ("table_I_beams", "ISHB 400 w=82.2", "Z:Zxx"),
    ("table_IV_unequal_angles", "ISA 6040 t=8.0", "r:ryy"),
    ("table_IV_unequal_angles", "ISA 6040 t=8.0", "Z:Zyy"),
    ("table_IV_unequal_angles", "ISA 6040 t=8.0", "invariant"),
    ("table_IV_unequal_angles", "ISA 10065 t=8.0", "centroid"),
    ("table_V_bulb_angles", "ISBA 175 w=23.3", "r:ruu"),
    ("table_V_bulb_angles", "ISBA 175 w=23.3", "invariant"),
    ("table_V_bulb_angles", "ISBA 300 w=47.5", "centroid"),
}

# Printed precision (least count) of the inputs: I and Z to 0.1, a to 0.01, c/e to 0.01.
HALF_I = 0.05
HALF_A = 0.005
HALF_Z = 0.05


def rid(table: str, row: dict) -> str:
    if "t" in row:
        return f"{row['designation']} t={row['t']}"
    return f"{row['designation']} w={row['w']}"


def rows(table: str) -> list[dict]:
    return DOC[table]


def close(x: float, ref: float, rel: float, absolute: float) -> bool:
    return abs(x - ref) <= rel * abs(ref) + absolute


def check_row(table: str, row: dict) -> list[tuple[str, str]]:
    """Return (check name, message) for every failed check of one row."""
    bad: list[tuple[str, str]] = []

    def fail(name: str, msg: str) -> None:
        bad.append((name, msg))

    g = row.get
    a = g("a")
    w = g("w")

    # --- mass vs area: steel 7850 kg/m3 -> w = 0.785 a (kg/m, cm2). Rolled-section nominal
    # areas and masses are rounded independently (w to 0.1 kg/m) and the handbook rounds some
    # masses to the nearest standard figure, hence 1.5 % + half a least count (0.05 kg/m).
    if not close(w, 0.785 * a, 0.015, 0.05):
        fail("mass", f"w={w} vs 0.785a={0.785 * a:.3f}")

    # --- radius of gyration r = sqrt(I/a), 1 % + rounding of I (0.05) and a, r (0.005).
    pairs = [("Ixx", "rxx"), ("Iyy", "ryy"), ("Iuu", "ruu"), ("Ivv", "rvv")]
    for i_name, r_name in pairs:
        if g(i_name) is None or g(r_name) is None:
            continue
        r_calc = math.sqrt(g(i_name) / a)
        tol = 0.01 * r_calc + 0.005 + 0.5 * r_calc * (HALF_I / g(i_name) + HALF_A / a)
        if abs(g(r_name) - r_calc) > tol:
            fail(f"r:{r_name}", f"{r_name}={g(r_name)} vs sqrt({i_name}/a)={r_calc:.3f}")

    # --- section modulus Z = I / (distance to extreme fibre); 1.5 % + rounding of I, Z.
    def zcheck(z_name: str, i_name: str, dist: float, label: str, rel: float = 0.015) -> None:
        if g(z_name) is None or g(i_name) is None:
            return
        z_calc = g(i_name) / dist
        tol = rel * z_calc + HALF_Z + z_calc * HALF_I / g(i_name) + 0.005 * z_calc / dist
        if abs(g(z_name) - z_calc) > tol:
            fail(f"Z:{z_name}", f"{z_name}={g(z_name)} vs {i_name}/{label}={z_calc:.2f}")

    if table in ("table_I_beams", "table_II_channels"):
        zcheck("Zxx", "Ixx", row["h"] / 20.0, "h/2")
    if table == "table_I_beams":
        zcheck("Zyy", "Iyy", row["b"] / 20.0, "b/2")
    if table == "table_II_channels":
        # Zyy refers to the extreme fibre: the flange tip (b - cyy) is farther than the back (cyy).
        zcheck("Zyy", "Iyy", max(row["cyy"], row["b"] / 10.0 - row["cyy"]), "extreme fibre")
    if table == "table_III_equal_angles":
        zcheck("Zxx", "Ixx", row["exx"], "exx")
    if table in ("table_IV_unequal_angles", "table_V_bulb_angles"):
        zcheck("Zxx", "Ixx", row["exx"], "exx")
        zcheck("Zyy", "Iyy", row["eyy"], "eyy")
    if table == "table_VI_tee_bars":
        # Zxx is for the extreme fibre = tip of the stem, at h - cxx from the flange face.
        zcheck("Zxx", "Ixx", row["h"] / 10.0 - row["cxx"], "(h - cxx)")
        # flange taper makes the tip fibre slightly off b/2 for the tees: allow 2.5 %
        zcheck("Zyy", "Iyy", row["b"] / 20.0, "b/2", rel=0.025)

    # --- angles: centroid + extreme-fibre distance = leg length; I(uu)+I(vv) = I(xx)+I(yy).
    if table == "table_III_equal_angles":
        if abs(row["cxx"] + row["exx"] - row["A"] / 10.0) > 0.0151:
            fail("centroid", f"cxx+exx={row['cxx'] + row['exx']:.2f} vs A/10={row['A'] / 10}")
        if not close(row["Iuu"] + row["Ivv"], 2 * row["Ixx"], 0.01, 0.15):
            fail("invariant", f"Iuu+Ivv={row['Iuu'] + row['Ivv']:.1f} vs 2Ixx={2 * row['Ixx']:.1f}")
    if table == "table_IV_unequal_angles":
        if abs(row["cxx"] + row["exx"] - row["A"] / 10.0) > 0.0151:
            fail("centroid", f"cxx+exx={row['cxx'] + row['exx']:.2f} vs A/10={row['A'] / 10}")
        if abs(row["cyy"] + row["eyy"] - row["B"] / 10.0) > 0.0151:
            fail("centroid", f"cyy+eyy={row['cyy'] + row['eyy']:.2f} vs B/10={row['B'] / 10}")
        if not close(row["Iuu"] + row["Ivv"], row["Ixx"] + row["Iyy"], 0.01, 0.15):
            fail(
                "invariant",
                f"Iuu+Ivv={row['Iuu'] + row['Ivv']:.1f} vs Ixx+Iyy={row['Ixx'] + row['Iyy']:.1f}",
            )
    if table == "table_V_bulb_angles":
        if abs(row["cxx"] + row["exx"] - row["h"] / 10.0) > 0.0151:
            fail("centroid", f"cxx+exx={row['cxx'] + row['exx']:.2f} vs h/10={row['h'] / 10}")
        if abs(row["cyy"] + row["eyy"] - row["b"] / 10.0) > 0.0151:
            fail("centroid", f"cyy+eyy={row['cyy'] + row['eyy']:.2f} vs b/10={row['b'] / 10}")
        if not close(row["Iuu"] + row["Ivv"], row["Ixx"] + row["Iyy"], 0.01, 0.15):
            fail(
                "invariant",
                f"Iuu+Ivv={row['Iuu'] + row['Ivv']:.1f} vs Ixx+Iyy={row['Ixx'] + row['Iyy']:.1f}",
            )

    # --- geometry sanity.
    if table == "table_I_beams":
        if not (row["b"] <= row["h"]):
            fail("geometry", f"b={row['b']} > h={row['h']}")
        # heavy (HB) beams have webs thicker than the flanges, so tw < tf only for the others
        if row["series"] != "HB" and not (row["tw"] < row["tf"]):
            fail("geometry", f"tw={row['tw']} >= tf={row['tf']}")
        if not (row["tw"] < row["b"] and row["tf"] < row["h"] / 2):
            fail("geometry", "thickness out of range")
        # mean flange thickness t and the flange slope: 91.5-98 degrees printed.
        if not (90 <= row["slope"] <= 99):
            fail("geometry", f"slope={row['slope']}")
        if not (row["r2"] <= row["r1"]):
            fail("geometry", f"r2={row['r2']} > r1={row['r1']}")
    if table == "table_II_channels":
        if not (row["tw"] < row["tf"] and row["b"] < row["h"]):
            fail("geometry", "channel proportions")
        if not (0 < row["cyy"] < row["b"] / 10.0):
            fail("geometry", f"cyy={row['cyy']} outside flange width")
        if not (90 <= row["slope"] <= 99 and row["r2"] <= row["r1"]):
            fail("geometry", "slope / radii")
            fail("geometry", f"cxx={row['cxx']} outside depth")
        if not (90 <= row["slope"] <= 99 and row["r2"] <= row["r1"]):
            fail("geometry", "slope / radii")
    if table in ("table_III_equal_angles", "table_IV_unequal_angles"):
        legs = [row["A"]] if table == "table_III_equal_angles" else [row["A"], row["B"]]
        if not (row["t"] < min(legs) / 2):
            fail("geometry", f"t={row['t']} too thick for legs {legs}")
        if table == "table_IV_unequal_angles" and not (0 < row["tan_alpha"] < 1):
            fail("geometry", f"tan_alpha={row['tan_alpha']}")
        if not (row["r2"] <= row["r1"]):
            fail("geometry", f"r2={row['r2']} > r1={row['r1']}")
    if table == "table_V_bulb_angles" and not (row["b"] < row["h"]):
        fail("geometry", "bulb proportions")
    if table == "table_VI_tee_bars":
        if not (0 < row["cxx"] < row["h"] / 10.0):
            fail("geometry", f"cxx={row['cxx']} outside depth")
        if not (90 <= row["slope"] <= 99 and row["r2"] <= row["r1"]):
            fail("geometry", "slope / radii")
    return bad


def all_failures(table: str) -> list[str]:
    out = []
    for row in rows(table):
        try:
            found = check_row(table, row)
        except TypeError:
            # only a null (uncertain) value can cause this; test_no_missing_values polices those
            assert None in row.values(), rid(table, row)
            continue
        for name, msg in found:
            if (table, rid(table, row), name) not in EXEMPT:
                out.append(f"{rid(table, row)} [{name}] {msg}")
    return out


# ---------------------------------------------------------------- tests


def test_header_present() -> None:
    h = DOC["header"]
    assert "SP 6(1):1964" in h["standard"]
    assert "not part of EN 1993-1-4" in h["note"]
    for table in ROW_COUNTS:
        assert table in h["tables"]
        assert set(h["tables"][table]["fields"]) <= set(rows(table)[0])
        for field in h["tables"][table]["fields"].values():
            assert field["unit"] and field["desc"]


@pytest.mark.parametrize(("table", "count"), ROW_COUNTS.items())
def test_row_counts(table: str, count: int) -> None:
    assert len(rows(table)) == count


def test_beam_series_counts() -> None:
    counts: dict[str, int] = {}
    for row in rows("table_I_beams"):
        counts[row["series"]] = counts.get(row["series"], 0) + 1
    assert counts == SERIES_COUNTS


@pytest.mark.parametrize("table", ROW_COUNTS)
def test_no_missing_values(table: str) -> None:
    """Every field is a positive number unless listed in `uncertain` (then it is null)."""
    unc = {(u["table"], u["designation"], u["field"]) for u in DOC["header"]["uncertain"]}
    missing = []
    for row in rows(table):
        for key, value in row.items():
            if key in ("designation", "series"):
                continue
            if value is None:
                if (table, row["designation"], key) not in unc:
                    missing.append(f"{rid(table, row)} {key}")
            else:
                assert isinstance(value, int | float), (rid(table, row), key)
                assert value > 0, (rid(table, row), key)
    assert not missing


@pytest.mark.parametrize("table", ROW_COUNTS)
def test_row_consistency(table: str) -> None:
    fails = all_failures(table)
    assert not fails, "\n" + "\n".join(fails)


def test_errata_list_matches_exemptions() -> None:
    listed = {(e["table"], e["row"], e["check"]) for e in DOC["header"]["errata_suspected"]}
    assert listed == EXEMPT
    for e in DOC["header"]["errata_suspected"]:
        assert e["reason"]


def test_beam_monotonic_within_series() -> None:
    """Mass, area and Ixx rise with depth inside each series (equal-depth HB / WB 600 rows
    are the heavier variant, so the order is non-decreasing on (h, w))."""
    for series in SERIES_COUNTS:
        rs = [r for r in rows("table_I_beams") if r["series"] == series]
        for p, q in itertools.pairwise(rs):
            assert q["h"] >= p["h"], (series, p["designation"], q["designation"])
            for key in (
                "w",
                "a",
                "Ixx",
                "Zxx",
            ):  # Iyy is not monotone (LB 225 < LB 200, as printed)
                assert q[key] > p[key], (series, p["designation"], q["designation"], key)


def test_channel_monotonic_within_series() -> None:
    for series in ("JC", "LC", "MC"):
        rs = [r for r in rows("table_II_channels") if r["series"] == series]
        assert rs
        for p, q in itertools.pairwise(rs):
            assert q["h"] > p["h"]
            for key in ("w", "a", "Ixx", "Zxx"):
                assert q[key] > p[key], (series, p["designation"], key)


@pytest.mark.parametrize("table", ["table_III_equal_angles", "table_IV_unequal_angles"])
def test_angle_thickness_series(table: str) -> None:
    """Within a size group the thickness rises, and so do area, mass and every inertia."""
    groups: dict[str, list[dict]] = {}
    for row in rows(table):
        groups.setdefault(row["designation"], []).append(row)
    for des, rs in groups.items():
        for p, q in itertools.pairwise(rs):
            assert q["t"] > p["t"], des
            assert q["a"] > p["a"] and q["w"] >= p["w"], (des, q["t"])
            for key in ("Ixx", "Iuu", "Ivv"):  # printed to 0.1 cm4, so ties occur for tiny angles
                assert q[key] >= p[key], (des, q["t"], key)
            assert q["r1"] == p["r1"], (des, "root radius is per group")


def test_angle_group_sizes() -> None:
    eq = {r["A"] for r in rows("table_III_equal_angles")}
    sizes = [*range(20, 61, 5), 65, 70, 75, 80, 90, 100, 110, 130, 150, 200]
    assert sorted(eq) == sizes
    un = {(r["A"], r["B"]) for r in rows("table_IV_unequal_angles")}
    assert len(un) == 18
    assert all(a > b for a, b in un)


def test_bulb_and_tee_monotonic() -> None:
    bulbs = rows("table_V_bulb_angles")
    for p, q in itertools.pairwise(bulbs):
        assert q["h"] >= p["h"]
        if q["h"] == p["h"]:  # the two (or three) variants of one depth get heavier
            assert q["w"] > p["w"] and q["a"] > p["a"] and q["Ixx"] > p["Ixx"]
        else:
            assert q["w"] > p["w"] * 0.9 and q["Ixx"] > p["Ixx"]
    for series in ("NT", "HT", "ST", "LT", "JT"):
        rs = [r for r in rows("table_VI_tee_bars") if r["series"] == series]
        for p, q in itertools.pairwise(rs):
            assert q["h"] > p["h"]
            for key in ("w", "a", "Ixx", "Zxx"):
                assert q[key] > p[key], (series, p["designation"], key)
