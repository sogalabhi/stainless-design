import type { ReactNode } from "react";
import type { BendingResponse, CombinedResponse, CompressionResponse, DecisionStepOut, SummaryCaseOut, SummaryResponse, TensionResponse, TraceStepOut } from "../api/types";
import { formatFixed, formatKn, formatKnM, formatNumber, formatPercentOne, kn, knM } from "../lib/format";
import { SUMMARY_KEYS, type LoadCase } from "./model";
import type { Result } from "./status";

const threeFigures = (v: number) => String(Number(v.toPrecision(3)));

/** What the comparison bar draws: the engine's two values for the same quantity, in the engine's units (N or N mm). */
export type Comparison = { traditional: number; csm: number; label: string; format: (v: number) => string };

export type Headline = {
  value: string;
  unit: string;
  symbol: ReactNode;
  /** the gain as the engine's fraction, with the quantity it is measured against; null when the engine gives none */
  gain: { fraction: number; against: string; reference: string } | null;
  verdict?: { text: string; good: boolean; note: string };
  comparison: Comparison | null;
};

/** The headline of a load case, from the response alone. Nothing here is computed beyond unit conversion and layout. */
export function headlineOf(loadCase: LoadCase, data: Result): Headline | null {
  switch (loadCase) {
    case "tension": {
      const d = data as TensionResponse;
      if (typeof d.resistance !== "number") return null;
      return {
        value: formatKn(d.resistance),
        unit: "kN",
        symbol: <>N<sub>csm,t,Rd</sub></>,
        gain: typeof d.above_yield === "number" ? { fraction: d.above_yield, against: "A f_y/γ_M0", reference: `${formatKn(d.yield_resistance)} kN` } : null,
        comparison: typeof d.yield_resistance === "number" ? { traditional: d.yield_resistance, csm: d.resistance, label: "A f_y/γ_M0", format: (v) => `${formatKn(v)} kN` } : null,
      };
    }
    case "compression": {
      const d = data as CompressionResponse;
      if (typeof d.resistance !== "number") return null;
      return {
        value: formatKn(d.resistance),
        unit: "kN",
        symbol: <>N<sub>csm,Rd</sub></>,
        gain: typeof d.above_yield === "number" ? { fraction: d.above_yield, against: "A f_y/γ_M0", reference: `${formatKn(d.yield_resistance)} kN` } : null,
        comparison: typeof d.yield_resistance === "number" ? { traditional: d.yield_resistance, csm: d.resistance, label: "A f_y/γ_M0", format: (v) => `${formatKn(v)} kN` } : null,
      };
    }
    case "bending": {
      const d = data as BendingResponse;
      if (typeof d.design_resistance !== "number") return null;
      const interpolated = d.interpolated_resistance != null;
      const fmt = (v: number) => `${formatKnM(v)} kN·m`;
      // with B.18 the ordinary resistance M_c,Rd is the reference; otherwise the plastic moment is
      const reference = interpolated ? (d.m_c_rd ?? null) : (d.plastic_moment ?? null);
      return {
        value: formatKnM(d.design_resistance),
        unit: "kN·m",
        symbol: interpolated ? <>M<sub>csm,int,Rd</sub></> : <>M<sub>csm,c,Rd</sub></>,
        // above_plastic belongs to M_csm,c,Rd; with B.18 the design value is the interpolated one, so no gain is claimed
        gain: !interpolated && typeof d.above_plastic === "number" ? { fraction: d.above_plastic, against: "M_pl", reference: fmt(d.plastic_moment) } : null,
        comparison: reference === null ? null : { traditional: reference, csm: d.design_resistance, label: interpolated ? "M_c,Rd" : "M_pl", format: fmt },
      };
    }
    case "combined": {
      // B.6.4 gives a verdict, not a resistance: the headline is the verdict, with the criterion beside it
      const d = data as CombinedResponse;
      const verdict = { text: d.satisfied ? "Satisfied" : "Not satisfied", good: d.satisfied, note: d.verdict_label ?? "" };
      const measure = d.criterion !== null && d.criterion !== undefined ? <>criterion {threeFigures(d.criterion)} (limit 1)</> : <>n<sub>csm</sub> {threeFigures(d.n_csm)} (limit 1)</>;
      return { value: verdict.text, unit: "", symbol: measure, gain: null, verdict, comparison: null };
    }
  }
}

/** "+22.1 % more than traditional design (544.1 kN)" with Explain on; "+22.1 % on A f_y/γ_M0 (544.1 kN)" off. */
export function gainText(gain: NonNullable<Headline["gain"]>, explain: boolean): string {
  const pct = formatPercentOne(gain.fraction);
  const sign = gain.fraction < 0 ? "-" : "+";
  if (explain) return `${sign}${pct} ${gain.fraction < 0 ? "less" : "more"} than traditional design (${gain.reference})`;
  return `${sign}${pct} on ${gain.against} (${gain.reference})`;
}

/** The decision path of a load case: the response's, or the summary's where the run was refused. */
export function pathOf(data: Result | null, summaryCase: SummaryCaseOut | undefined): DecisionStepOut[] {
  return data?.decision_path ?? summaryCase?.decision_path ?? [];
}

/** The text of the engine's last answer in the path: the one-sentence why of the header. */
export function whyOf(path: DecisionStepOut[]): string | null {
  return path.length > 0 ? path[path.length - 1].answer : null;
}

export type KeyRow = {
  key: string;
  symbol: string;
  name: string;
  value: string;
  unit: string;
  clause: string;
  /** the trace step the row stands for (its symbol); null for a value the response carries outside the trace */
  step: string | null;
};

/** One trace step as it is shown: N as kN, N mm as kN·m, other units as the engine gives them. */
export function showValue(step: Pick<TraceStepOut, "value" | "unit">): { value: string; unit: string } {
  if (step.unit === "N") return { value: formatFixed(kn(step.value), 1), unit: "kN" };
  if (step.unit === "N mm") return { value: formatFixed(knM(step.value), 2), unit: "kN·m" };
  return { value: formatNumber(step.value), unit: step.unit === "–" ? "" : step.unit };
}

/** Which trace steps are the key values of a load case, in order (build plan 3.4). Steps the trace lacks are left out. */
const KEY_STEPS: Record<LoadCase, RegExp[]> = {
  tension: [/^C₁ε_u\/ε_y$/, /^ε_csm,t\/ε_y$/, /^ε_csm,t$/, /^f_csm,t$/, /^N_csm,t,Rd$/],
  compression: [/^λ_cs$/, /^min\(Ω/, /^ε_csm\/ε_y$/, /^ε_csm$/, /^f_csm$/, /^N_csm,Rd$/],
  bending: [/^λ_cs$/, /^ε_csm\/ε_y$/, /^ε_csm,max/, /^α$/, /^M_el/, /^M_pl/, /^M_c,Rd/, /^M_csm,c,Rd/, /^M_csm,int,Rd/],
  combined: [/^n_csm$/, /^a_w$/, /^a_f$/, /^a$/, /^M_N/, /^α_csm/, /^criterion/],
};

export function keyRows(loadCase: LoadCase, data: Result | null, explain: boolean): KeyRow[] {
  if (!data) return [];
  const trace = data.trace ?? [];
  const rows: KeyRow[] = [];
  for (const pattern of KEY_STEPS[loadCase]) {
    // combined has one M_N and one alpha per axis: every step that matches; the other load cases take the first
    const found = loadCase === "combined" ? trace.filter((s) => pattern.test(s.symbol)) : [trace.find((s) => pattern.test(s.symbol))];
    for (const step of found) {
      if (!step || rows.some((r) => r.step === step.symbol)) continue;
      const { value, unit } = showValue(step);
      const plate = step.symbol === "λ_cs" && "slenderness" in data ? (data as CompressionResponse | BendingResponse).slenderness?.governing_label : null;
      rows.push({ key: step.symbol, symbol: step.symbol, name: plate ? `${step.description} (${plate})` : step.description, value, unit, clause: step.clause, step: step.symbol });
    }
  }
  if (loadCase === "combined") {
    const d = data as CombinedResponse;
    const at = rows.findIndex((r) => r.symbol.startsWith("criterion"));
    const used: KeyRow = { key: "formula", symbol: "formula", name: "Criterion used", value: d.formula_label, unit: "", clause: trace.find((s) => s.symbol.startsWith("criterion"))?.clause ?? "", step: null };
    rows.splice(at < 0 ? rows.length : at + 1, 0, used);
  }
  const gain = headlineOf(loadCase, data)?.gain;
  if (gain) {
    rows.push({
      key: "gain",
      symbol: "gain",
      name: explain ? "More than traditional design" : `Against ${gain.against}`,
      value: `${gain.fraction < 0 ? "-" : "+"}${formatPercentOne(gain.fraction).replace(" %", "")}`,
      unit: "%",
      clause: "",
      step: null,
    });
  }
  return rows;
}

export type ScopeLine = { name: string; status: "satisfied" | "not_satisfied" | "not_checked"; reason: string; clause: string };

/** The B.2 scope checks of the summary that belong to this load case (or to the whole member). */
export function scopeFor(summary: SummaryResponse | null, loadCase: LoadCase): ScopeLine[] {
  const keys = SUMMARY_KEYS[loadCase];
  return (summary?.scope?.checks ?? []).filter((c) => c.case === null || c.case === undefined || keys.includes(c.case)).map((c) => ({ name: c.name, status: c.status, reason: c.reason, clause: c.clause }));
}

export const SCOPE_WORDS: Record<ScopeLine["status"], string> = { satisfied: "satisfied", not_satisfied: "not satisfied", not_checked: "not checked" };

/** "2 satisfied, 1 not checked": the scope of a load case in one line. */
export function scopeSummary(lines: ScopeLine[]): string {
  const order: ScopeLine["status"][] = ["not_satisfied", "satisfied", "not_checked"];
  return order
    .map((s) => [s, lines.filter((l) => l.status === s).length] as const)
    .filter(([, n]) => n > 0)
    .map(([s, n]) => `${n} ${SCOPE_WORDS[s]}`)
    .join(", ");
}

/** The notes the engine attaches: the response's own, the summary case's, and the scope report's, without repeats. */
export function notesFor(data: Result | null, summaryCase: SummaryCaseOut | undefined, summary: SummaryResponse | null): string[] {
  const all = [...(data?.notes ?? []), ...(summaryCase?.notes ?? []), ...(summary?.scope?.notes ?? [])];
  return all.filter((n, i) => all.indexOf(n) === i);
}
