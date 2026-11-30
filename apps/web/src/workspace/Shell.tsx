import type { LoadCase, Project } from "./model";
import { InputsPanel } from "./InputsPanel";
import { Canvas } from "./Canvas";
import { Drawer } from "./Drawer";
import { ResultHeader } from "./ResultPanel";
import { TopBar } from "./TopBar";
import { useRuns } from "./queries";

export function Shell({ project, loadCase }: { project: Project; loadCase: LoadCase }) {
  useRuns(project);
  return (
    <div className="shell">
      <TopBar project={project} active={loadCase} />
      <div className="main">
        <InputsPanel project={project} loadCase={loadCase} />
        <div className="right-col">
          <ResultHeader project={project} loadCase={loadCase} />
          <Canvas project={project} loadCase={loadCase} />
        </div>
      </div>
      <Drawer project={project} loadCase={loadCase} />
    </div>
  );
}
