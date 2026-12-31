import { Suspense, lazy } from "react";
import type { LoadCase, Project } from "../workspace/model";
import { useStore } from "../workspace/store";
import { useStageData } from "./useStageData";
import { useProperties } from "../workspace/queries";
import { centroidOffset } from "../lib/stageSection";

const Stage3D = lazy(() => import("./Stage3D"));

/** The member cut at the section, deforming by the strain of the frame the slider stands on. */
export function View3D({ project, loadCase }: { project: Project; loadCase: LoadCase }) {
  const { explain } = useStore();
  const data = useStageData(project, loadCase);
  const { properties } = useProperties(project.inputs.deformation);
  if (!data) return <p className="canvas-note">The 3D view appears when the result is computed.</p>;
  if (!data.section) {
    return <p className="canvas-note">The 3D view needs the section's dimensions, or its nodes and links. None were given, so there is no member to draw.</p>;
  }
  return (
    <div className="view-3d">
      <Suspense fallback={<p className="canvas-note">Loading the 3D view…</p>}>
        <Stage3D view={data.view} frame={data.shown} section={data.section} fy={data.fy} stressTop={data.stressTop} dark={false} forces explain={explain} centroid={data.view.uniform ? centroidOffset(data.section, properties?.centroid.z) : null} />
      </Suspense>
    </div>
  );
}
