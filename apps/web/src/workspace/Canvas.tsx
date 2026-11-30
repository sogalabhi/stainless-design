import "../views/views.css";
import { VIEW_NAMES, viewName } from "../explain/content";
import { InteractionView } from "../views/InteractionView";
import { MaterialView } from "../views/MaterialView";
import { SlendernessView } from "../views/SlendernessView";
import { StrainSlider } from "../views/StrainSlider";
import { StressView } from "../views/StressView";
import { View3D } from "../views/View3D";
import { VIEWS_BY_CASE, type LoadCase, type Project } from "./model";
import { useStore } from "./store";

const SLIDER_VIEWS = ["stress", "3d", "material"];

/** The view tabs, the shown view, and the strain slider under the views that follow it. */
export function Canvas({ project, loadCase }: { project: Project; loadCase: LoadCase }) {
  const { explain, showView } = useStore();
  const views = VIEWS_BY_CASE[loadCase];
  const view = views.includes(project.view) ? project.view : views[0];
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
        {view === "stress" ? <StressView project={project} loadCase={loadCase} /> : null}
        {view === "3d" ? <View3D project={project} loadCase={loadCase} /> : null}
        {view === "material" ? <MaterialView project={project} loadCase={loadCase} /> : null}
        {view === "slenderness" && (loadCase === "compression" || loadCase === "bending") ? <SlendernessView project={project} loadCase={loadCase} /> : null}
        {view === "interaction" && loadCase === "combined" ? <InteractionView project={project} loadCase={loadCase} /> : null}
      </div>
      {SLIDER_VIEWS.includes(view) && loadCase !== "combined" ? <StrainSlider project={project} loadCase={loadCase} /> : <div className="slider-row empty" aria-hidden="true" />}
    </section>
  );
}
