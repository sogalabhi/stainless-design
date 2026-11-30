import type { LoadCase, Project } from "./model";
import { InputsPanel } from "./InputsPanel";
import { Canvas, Drawer, ResultHeader } from "./ResultPanel";
import { TopBar } from "./TopBar";

export function Shell({ project, loadCase }: { project: Project; loadCase: LoadCase }) {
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
      <Drawer loadCase={loadCase} />
    </div>
  );
}
