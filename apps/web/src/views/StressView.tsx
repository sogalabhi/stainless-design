import type { LoadCase, Project } from "../workspace/model";
import { useStore } from "../workspace/store";
import { StageDrawing } from "./StageDrawing";
import { useStageData } from "./useStageData";
import { useProperties } from "../workspace/queries";
import { centroidOffset } from "../lib/stageSection";

/** Above this many times first yield the strain hardening is large enough to point at (Explain only). */
const HARDENING_NOTE_FROM = 1.5;

export const HARDENING_NOTE = "Hatched: extra strength from strain hardening, ignored by traditional design.";

/** Section, strain, stress and forces on one depth axis, for the frame the slider stands on. */
export function StressView({ project, loadCase }: { project: Project; loadCase: LoadCase }) {
  const { explain } = useStore();
  const data = useStageData(project, loadCase);
  const { properties } = useProperties(project.inputs.deformation);
  if (!data) return <p className="canvas-note">The drawing appears when the result is computed.</p>;
  const { view, shown, section, fy, limitRatio, stressTop } = data;
  const forces = view.frames.frames.some((f) => (view.uniform ? f.axial_force != null : f.resultants != null));
  const note = explain && data.frame.ratio > HARDENING_NOTE_FROM && data.frame.stress_over_yield !== null;
  return (
    <div className="stress-view">
      <div className="drawing">
        <StageDrawing
          view={view}
          frame={shown}
          hogging={data.hogging}
          section={section}
          cValues={data.cValues}
          lit={data.lit}
          fy={fy}
          limitRatio={limitRatio}
          stressTop={stressTop}
          forces={forces}
          centroidMm={view.uniform ? centroidOffset(section, properties?.centroid.z) : null}
        />
      </div>
      <p className="annotation" aria-live="polite">{note ? HARDENING_NOTE : ""}</p>
    </div>
  );
}
