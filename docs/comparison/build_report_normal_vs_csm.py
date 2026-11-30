"""Builds docs/comparison/report-normal-vs-csm.md, .html (figures embedded) and .pdf.

Run from the repository root: ``uv run python docs/comparison/build_report_normal_vs_csm.py``.
Needs the ``markdown`` package and ``wkhtmltopdf``. Reads results/sizes.csv (stainless rows only)
and runs the engine for the worked calculations; it never writes into results/.
"""

from __future__ import annotations

import base64
import csv
import re
import subprocess
from collections import defaultdict
from pathlib import Path

import markdown

from stainless_csm import services
from stainless_csm.comparison import csm_design as cd
from stainless_csm.comparison import design as d
from stainless_csm.comparison import en_normal
from stainless_csm.comparison.sections import load_catalogue
from stainless_csm.csm.bending import BendingAxis

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
OUT = HERE / "report-normal-vs-csm"
GRADES = ("1.4301", "1.4404", "1.4162", "1.4462")


def fmt(v: float) -> str:
    return f"{v:.6g}"


def trace_table(steps: list, skip: tuple[str, ...] = ()) -> str:  # type: ignore[type-arg]
    lines = ["| Quantity | Clause | Formula | Substituted | Result |", "|---|---|---|---|---|"]
    for s in steps:
        if s.symbol in skip:
            continue
        unit = "" if s.unit in ("–", "-") else f" {s.unit}"
        sub = str(s.substituted).replace("|", "/")
        form = str(s.formula).replace("|", "/")
        lines.append(f"| {s.symbol} | {s.clause} | {form} | {sub} | {fmt(s.value)}{unit} |")
    return "\n".join(lines)


def worked() -> dict[str, str]:
    sec = {s.designation: s for s in load_catalogue(("I",))}["ISMB 250"]
    mat = d.stainless("1.4301")
    assert mat.grade is not None
    normal = en_normal.bending_resistance_major(sec, mat.grade, mat.gamma_m0, welded=False)
    model = cd._model("1.4301")
    csm = services.run_bending(
        model,
        services.BendingForm(
            deformation=cd._deformation(sec, "bending"),
            section_type=cd._section_type(sec),
            axis=BendingAxis.MAJOR,
            w_el=sec.w_el_major,
            w_pl=sec.w_pl_major,
            gamma_m0=mat.gamma_m0,
            lambda_lt=0.0,
        ),
    )
    n_rd, m_rd = d.end_resistances(sec, mat)
    comp = services.run_compression(
        model,
        services.CompressionForm(cd._deformation(sec, "compression"), sec.area_mm2, mat.gamma_m0),
    )
    util = d.evaluate(sec, mat, d.Requirement("D", 500)).utilisation
    return {
        "normal": trace_table(list(normal.trace)),
        "csm": trace_table(list(csm.trace)),
        "m_normal": f"{normal.value / 1e6:.2f}",
        "m_csm": f"{csm.result.design_resistance / 1e6:.2f}",
        "m_gain": f"{(csm.result.design_resistance / normal.value - 1) * 100:.1f}",
        "n_normal": f"{n_rd / 1e3:.1f}",
        "n_csm": f"{comp.result.resistance / 1e3:.1f}",
        "n_gain": f"{(comp.result.resistance / n_rd - 1) * 100:.1f}",
        "util_normal": f"{util:.3f}",
        "area": f"{sec.area_mm2:g}",
        "lam_c": f"{comp.deformation.slenderness.slenderness:.3f}",
    }


def size_tables() -> str:
    with open(RESULTS / "sizes.csv", encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if r["material"] != "E250" and r["case"] in "ABD"]
    idx: dict[tuple[str, str, str, str], dict[str, dict[str, str]]] = defaultdict(dict)
    for r in rows:
        idx[(r["case"], r["family"], r["level"], r["material"])][r["method"]] = r
    titles = {
        "A": "Case A, axial compression",
        "B": "Case B, major-axis bending",
        "D": "Case D, compression with M_Ed = 0.1 m x N_Ed",
    }
    out: list[str] = []
    for case in "ABD":
        for family, fam_title in (("catalogue", "catalogue sections"), ("plate box", "fabricated boxes")):
            unit = "kN m" if case == "B" else "kN"
            out.append(f"### {titles[case]}, {fam_title}\n")
            out.append(
                f"| Load ({unit}) | Grade | Normal method | kg/m | CSM best-of | kg/m | "
                "Pure CSM, kg/m | Saving, best-of (%) | Fall-back |"
            )
            out.append("|---|---|---|---|---|---|---|---|---|")
            keys = sorted(
                (k for k in idx if k[0] == case and k[1] == family),
                key=lambda k: (float(k[2]), GRADES.index(k[3])),
            )
            for k in keys:
                m = idx[k]
                n, b, p = m["en_normal"], m["csm_best_of"], m["csm_pure"]
                if n["status"] != "ok":
                    continue
                pure = f"{float(p['mass_per_m']):.2f}"
                if p["section"] != b["section"]:
                    pure += f" ({p['section']})"
                fb = "no gain" if b["fell_back"] == "yes" else ""
                out.append(
                    f"| {k[2]} | {k[3]} | {n['section']} | {float(n['mass_per_m']):.2f} | "
                    f"{b['section']} | {float(b['mass_per_m']):.2f} | {pure} | "
                    f"{b['saving_vs_normal_pct']} | {fb} |"
                )
            out.append("")
    return "\n".join(out)


FIG = "figures_csm"


def figure(stem: str, caption: str) -> str:
    return f"![{caption}]({FIG}/{stem}.png)\n\n*{caption}*\n"


def build_md() -> str:
    w = worked()
    text = (HERE / "report_normal_vs_csm_template.md").read_text(encoding="utf-8")
    subs = {
        "{{WORKED_NORMAL}}": w["normal"],
        "{{WORKED_CSM}}": w["csm"],
        "{{SIZE_TABLES}}": size_tables(),
    }
    for k, v in w.items():
        if k not in ("normal", "csm"):
            subs["{{" + k + "}}"] = v
    for key, val in subs.items():
        text = text.replace(key, val)
    text = re.sub(
        r"\{\{FIG:([^|}]+)\|([^}]+)\}\}", lambda m: figure(m.group(1), m.group(2)), text
    )
    return text


CSS = """
body{font-family:"DejaVu Sans",Arial,sans-serif;font-size:10.5pt;color:#111;margin:0;
 line-height:1.45}
h1{font-size:19pt;margin:0 0 6pt}
h2{font-size:14pt;margin:18pt 0 4pt;border-bottom:1px solid #999;padding-bottom:2pt}
h3{font-size:11.5pt;margin:12pt 0 3pt}
p{margin:4pt 0 8pt}
table{border-collapse:collapse;width:100%;font-size:8.3pt;margin:6pt 0 10pt}
th,td{border:1px solid #999;padding:3pt 4pt;vertical-align:top;text-align:left}
th{background:#e8e8e8}
tr{page-break-inside:avoid}
img{max-width:100%;page-break-inside:avoid}
p>em{font-size:9pt;color:#333}
"""


def to_html(md_text: str) -> str:
    body = markdown.markdown(md_text, extensions=["tables", "sane_lists"])

    def embed(m: re.Match[str]) -> str:
        path = HERE / m.group(1)
        data = base64.b64encode(path.read_bytes()).decode("ascii")
        return f'src="data:image/png;base64,{data}"'

    body = re.sub(r'src="(figures_csm/[^"]+\.png)"', embed, body)
    return (
        '<!doctype html><html><head><meta charset="utf-8">'
        "<title>Normal method against the continuous strength method</title>"
        f"<style>{CSS}</style></head><body>{body}</body></html>"
    )


def main() -> None:
    md_text = build_md()
    OUT.with_suffix(".md").write_text(md_text, encoding="utf-8")
    html = to_html(md_text)
    OUT.with_suffix(".html").write_text(html, encoding="utf-8")
    subprocess.run(
        [
            "wkhtmltopdf", "--quiet", "--enable-local-file-access", "--page-size", "A4",
            "--margin-top", "14mm", "--margin-bottom", "14mm", "--margin-left", "14mm",
            "--margin-right", "14mm", "--footer-center", "[page] / [topage]",
            "--footer-font-size", "8", str(OUT.with_suffix(".html")), str(OUT.with_suffix(".pdf")),
        ],
        check=True,
    )


if __name__ == "__main__":
    main()
