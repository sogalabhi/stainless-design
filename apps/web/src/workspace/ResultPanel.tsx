import { DRAWER_TABS, LOAD_CASE_QUESTIONS, VIEW_NAMES, drawerTabName, viewName } from "../explain/content";
import { VIEWS_BY_CASE, type LoadCase, type Project } from "./model";
import { caseState } from "./status";
import { StatusBlock } from "./StatusBlock";
import { useStore } from "./store";

/** Result header: the question, then the headline value, or a status block while there is none. */
export function ResultHeader({ project, loadCase }: { project: Project; loadCase: LoadCase }) {
  const { explain } = useStore();
  const state = caseState(project.inputs, loadCase);
  let status;
  if (state === "empty") {
    status = <StatusBlock kind="idle" title="Nothing to calculate yet">Fill in the steps on the left, or open an example from the home page.</StatusBlock>;
  } else if (loadCase === "combined") {
    status = <StatusBlock kind="idle" title="Waiting for the loads">The combined check needs the squeeze and the bending moments.</StatusBlock>;
  } else if (state === "waiting") {
    status = <StatusBlock kind="idle" title="Waiting for inputs">The steps on the left show what is still empty.</StatusBlock>;
  } else {
    status = <StatusBlock kind="idle" title="Inputs complete">The result appears here once the calculation is connected.</StatusBlock>;
  }
  return (
    <div className="result-header">
      <div>
        {explain ? <div className="question">{LOAD_CASE_QUESTIONS[loadCase]}</div> : <div className="question">Design resistance</div>}
        <div className="headline" aria-label="Headline value">–</div>
      </div>
      {status}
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
