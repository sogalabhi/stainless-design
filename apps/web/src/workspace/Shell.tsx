import type { LoadCase, Project } from "./model";
import { InputsPanel } from "./InputsPanel";
import { Canvas } from "./Canvas";
import { Drawer } from "./Drawer";
import { ResultHeader } from "./ResultPanel";
import { CaseBar, TopBar } from "./TopBar";
import { useRuns } from "./queries";
import { DRAWER_DEFAULT, DRAWER_MAX_SHARE, DRAWER_MIN, INPUTS_DEFAULT, INPUTS_MAX, INPUTS_MIN, InputsToggle, Splitter, useLayout } from "./layout";

export function Shell({ project, loadCase }: { project: Project; loadCase: LoadCase }) {
  useRuns(project);
  const { layout, setInputs, setDrawer, toggleInputs } = useLayout();
  return (
    <div className="shell" style={{ "--drawer-h": `${layout.drawer}px` } as React.CSSProperties}>
      <TopBar project={project} active={loadCase} leading={<InputsToggle open={layout.inputsOpen} onToggle={toggleInputs} />} />
      <div className="main" style={{ gridTemplateColumns: layout.inputsOpen ? `${layout.inputs}px auto minmax(0, 1fr)` : "auto minmax(0, 1fr)" }}>
        {layout.inputsOpen ? <InputsPanel project={project} loadCase={loadCase} /> : null}
        {layout.inputsOpen ? (
          <Splitter orientation="vertical" label="Width of the inputs" value={layout.inputs} min={INPUTS_MIN} max={INPUTS_MAX} direction={1} onChange={setInputs} onReset={() => setInputs(INPUTS_DEFAULT)} />
        ) : (
          <div className="rail" aria-hidden="true" />
        )}
        <div className="right-col">
          <CaseBar project={project} active={loadCase} />
          <ResultHeader project={project} loadCase={loadCase} />
          <Canvas project={project} loadCase={loadCase} />
        </div>
      </div>
      <Drawer project={project} loadCase={loadCase} resizer={<Splitter orientation="horizontal" label="Height of the working drawer" value={layout.drawer} min={DRAWER_MIN} max={Math.round(window.innerHeight * DRAWER_MAX_SHARE)} direction={-1} onChange={setDrawer} onReset={() => setDrawer(DRAWER_DEFAULT)} />} />
    </div>
  );
}
