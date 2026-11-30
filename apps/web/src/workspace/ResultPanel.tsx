import { DRAWER_TABS, LOAD_CASE_QUESTIONS, VIEW_NAMES, drawerTabName, viewName } from "../explain/content";
import { VIEWS_BY_CASE, type LoadCase, type Project } from "./model";
import { emptyRun, type Result } from "./status";
import { useHints, useLoadStatus } from "./queries";
import { missingBySection } from "./requests";
import type { ReactNode } from "react";
import { renderSymbols } from "../components/Symbols";
import type { BendingResponse, CombinedResponse, CompressionResponse, TensionResponse } from "../api/types";
import { formatKn, formatKnM, formatPercentOne } from "../lib/format";
import { StatusBlock } from "./StatusBlock";
import { useStore } from "./store";

const threeFigures = (v: number) => String(Number(v.toPrecision(3)));

type Headline = { value: string; unit: string; symbol: ReactNode; gain: string | null; note?: string; good?: boolean };

function headline(loadCase: LoadCase, data: Result): Headline | null {
  switch (loadCase) {
    case "tension": {
      const d = data as TensionResponse;
      return { value: formatKn(d.resistance), unit: "kN", symbol: <>N<sub>csm,t,Rd</sub></>, gain: `${formatPercentOne(d.above_yield)} above A f_y/γ_M0 (${formatKn(d.yield_resistance)} kN)` };
    }
    case "compression": {
      const d = data as CompressionResponse;
      return { value: formatKn(d.resistance), unit: "kN", symbol: <>N<sub>csm,Rd</sub></>, gain: `${d.above_yield < 0 ? "-" : "+"}${formatPercentOne(d.above_yield)} against A f_y/γ_M0 (${formatKn(d.yield_resistance)} kN)` };
    }
    case "bending": {
      const d = data as BendingResponse;
      const interpolated = d.interpolated_resistance !== null;
      return {
        value: formatKnM(d.design_resistance),
        unit: "kN·m",
        symbol: interpolated ? <>M<sub>csm,int,Rd</sub></> : <>M<sub>csm,c,Rd</sub></>,
        // above_plastic belongs to M_csm,c,Rd; with B.18 the design value is the interpolated one, so no gain is claimed
        gain: interpolated ? null : `${d.above_plastic < 0 ? "-" : "+"}${formatPercentOne(d.above_plastic)} against M_pl (${formatKnM(d.plastic_moment)} kN·m)`,
      };
    }
    case "combined": {
      const d = data as CombinedResponse;
      const verdict = d.satisfied ? "Satisfied" : "Not satisfied";
      if (d.criterion === null) return { value: threeFigures(d.n_csm), unit: "", symbol: <>n<sub>csm</sub></>, gain: verdict, note: d.verdict_label, good: d.satisfied };
      return { value: threeFigures(d.criterion), unit: "", symbol: <>criterion</>, gain: verdict, note: d.verdict_label, good: d.satisfied };
    }
  }
}

const NAMES: Record<LoadCase, string[]> = {
  tension: ["tension"],
  compression: ["compression"],
  bending: ["bending", "bending-major", "bending-minor"],
  combined: ["combined"],
};

/** Result header: the question, then the headline value and its clause, or a status block while there is none. */
export function ResultHeader({ project, loadCase }: { project: Project; loadCase: LoadCase }) {
  const { explain, runs, summaries } = useStore();
  const status = useLoadStatus(project, loadCase);
  const run = runs[project.id]?.[loadCase] ?? emptyRun;
  const hints = useHints(project.id);
  const summary = summaries[project.id]?.cases.find((c) => NAMES[loadCase].includes(c.key));
  const shown = status.kind === "computed" && run.data ? headline(loadCase, run.data) : null;
  const clause = run.data?.decision_path.at(-1)?.clause ?? null;
  const busy = run.fetching && run.data !== null;
  let block: ReactNode = null;
  if (status.kind === "empty") {
    block = <StatusBlock kind="idle" title="Nothing to calculate yet">Fill in the steps on the left, or open an example from the home page.</StatusBlock>;
  } else if (status.kind === "waiting") {
    // the panel's own list names fields that exist now; the summary's list is from the last complete request, so it can lag
    const local = Object.values(missingBySection(project.inputs, loadCase, hints)).flat().map((i) => i.label);
    const engine = summary?.status === "waiting" ? summary.missing : [];
    block = <StatusBlock kind="idle" title="Waiting for inputs">{(local.length > 0 ? local : engine).join(", ")}</StatusBlock>;
  } else if (status.kind === "calculating") {
    block = <StatusBlock kind="idle" title="Calculating">The engine is working.</StatusBlock>;
  } else if (status.kind === "notApplicable") {
    block = <StatusBlock kind="notApplicable" title="Annex B does not apply here">{status.message ?? summary?.reason}</StatusBlock>;
  } else if (status.kind === "tooSlender") {
    block = <StatusBlock kind="tooSlender" title="Too slender for the CSM">{status.message}</StatusBlock>;
  } else if (status.kind === "invalid") {
    block = <StatusBlock kind="invalid" title="The engine did not accept these inputs">{status.message}</StatusBlock>;
  }
  return (
    <div className={`result-header${busy ? " busy" : ""}`} aria-busy={busy}>
      <div>
        {explain ? <div className="question">{LOAD_CASE_QUESTIONS[loadCase]}</div> : <div className="question">Design resistance</div>}
        {shown ? (
          <div className="headline" aria-label="Headline value">
            {shown.value}
            {shown.unit ? <span className="head-unit"> {shown.unit}</span> : null}
            <span className="head-symbol sym">{shown.symbol}</span>
            {clause ? <span className="badge">{clause}</span> : null}
          </div>
        ) : (
          <div className="headline" aria-label="Headline value">–</div>
        )}
        {busy ? <div className="calculating">calculating…</div> : null}
      </div>
      {shown?.gain ? (
        <div className={`gain${shown.good === false ? " bad" : ""}`}>
          {renderSymbols(shown.gain)}
          {shown.note ? <p>{shown.note}</p> : null}
        </div>
      ) : null}
      {block}
    </div>
  );
}

export function Canvas({ project, loadCase }: { project: Project; loadCase: LoadCase }) {
  const { explain, slider, setSlider, showView } = useStore();
  const views = VIEWS_BY_CASE[loadCase];
  const view = views.includes(project.view) ? project.view : views[0];
  const hasSlider = view !== "interaction";
  return (
    <section className="canvas" aria-label="Canvas">
      <div className="view-tabs" role="tablist" aria-label="View">
        {views.map((v) => (
          <button key={v} type="button" role="tab" className="tab" aria-selected={v === view} onClick={() => showView(project.id, loadCase, v)}>
            {viewName(v, explain)}
          </button>
        ))}
        {explain ? <span className="hint">{VIEW_NAMES[view].hint}</span> : null}
      </div>
      <div className="canvas-area">
        <p>{viewName(view, explain)} appears here when the calculation is connected.</p>
      </div>
      {hasSlider ? (
        <div className="slider-row">
          <label htmlFor="load-slider">{explain ? "Load it" : "Load"}</label>
          <input id="load-slider" type="range" min={0} max={1} step={0.01} value={slider} onChange={(e) => setSlider(Number(e.target.value))} />
          <span aria-live="polite">–</span>
          <span className="marks"><span>unloaded</span><span>limit</span></span>
        </div>
      ) : null}
    </section>
  );
}

export function Drawer({ loadCase }: { loadCase: LoadCase }) {
  const { explain, drawer, toggleDrawer } = useStore();
  return (
    <footer className="drawer" aria-label="Working">
      <div className="drawer-tabs" role="tablist">
        {DRAWER_TABS.map((t) => (
          <button key={t.id} type="button" role="tab" className="tab" aria-selected={drawer === t.id} onClick={() => toggleDrawer(t.id)}>
            {drawerTabName(t.id, explain)}
          </button>
        ))}
      </div>
      {drawer ? (
        <div className="drawer-body" role="tabpanel">
          {drawer === "path" ? `The steps that choose the ${loadCase} rule appear here once the calculation is connected.` : null}
          {drawer === "values" ? "Symbol, name, value, unit and clause of each key value appear here." : null}
          {drawer === "working" ? "The full working, with the numbers substituted and the source of each, appears here." : null}
        </div>
      ) : null}
    </footer>
  );
}
