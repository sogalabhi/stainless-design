import { useRef, useState } from "react";
import { LOAD_CASES, type LoadCase, type Project } from "./model";
import { loadCaseName } from "../explain/content";
import { exportProject, parseImport } from "./persist";
import { navigate } from "./route";
import { dotClass } from "./status";
import { headlineOf } from "./resultData";
import { useCase } from "./useCase";
import { useStore } from "./store";

export function Switch({ checked, onChange, label }: { checked: boolean; onChange: (v: boolean) => void; label: string }) {
  return (
    <button type="button" role="switch" aria-checked={checked} className="switch" onClick={() => onChange(!checked)}>
      <span className="track">
        <span className="thumb" />
      </span>
      {label}
    </button>
  );
}

export function download(filename: string, text: string): void {
  const url = URL.createObjectURL(new Blob([text], { type: "application/json" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

function ProjectMenu({ project }: { project: Project }) {
  const store = useStore();
  const [open, setOpen] = useState(false);
  const [confirm, setConfirm] = useState(false);
  return (
    <div className="project-menu">
      <button type="button" className="menu-button" aria-haspopup="menu" aria-expanded={open} onClick={() => { setOpen(!open); setConfirm(false); }}>
        {project.name}
      </button>
      {open ? (
        <div className="menu" role="menu">
          <input
            aria-label="Project name"
            defaultValue={project.name}
            onBlur={(e) => store.renameProject(project.id, e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter") (e.target as HTMLInputElement).blur(); }}
          />
          <button type="button" role="menuitem" onClick={() => { const id = store.duplicateProject(project.id); setOpen(false); if (id) store.openProject(id); }}>Duplicate</button>
          <button type="button" role="menuitem" onClick={() => { download(`${project.name}.json`, exportProject(project)); setOpen(false); }}>Export project</button>
          {confirm ? (
            <button type="button" role="menuitem" onClick={() => store.deleteProject(project.id)}>Delete for good</button>
          ) : (
            <button type="button" role="menuitem" onClick={() => setConfirm(true)}>Delete</button>
          )}
          <button type="button" role="menuitem" onClick={() => navigate({ page: "home" })}>All projects</button>
        </div>
      ) : null}
    </div>
  );
}

const STATUS_TITLES: Record<string, string> = {
  computed: "Calculated",
  calculating: "Calculating",
  notApplicable: "Not applicable",
  tooSlender: "Too slender for the CSM",
  invalid: "The inputs were not accepted",
  empty: "Nothing entered",
  waiting: "Waiting for inputs",
};

/** What a load case button says under its name when it has no result: the status in two or three words. */
const STATUS_SHORT: Record<string, string> = {
  calculating: "calculating",
  notApplicable: "not applicable",
  tooSlender: "too slender",
  invalid: "not accepted",
  empty: "nothing entered",
  waiting: "waiting for inputs",
};

function LoadCaseTab({ project, loadCase, active }: { project: Project; loadCase: LoadCase; active: boolean }) {
  const store = useStore();
  const { status, data } = useCase(project, loadCase);
  const headline = data ? headlineOf(loadCase, data) : null;
  const name = loadCaseName(loadCase, store.explain);
  const valueId = `case-${project.id}-${loadCase}`;
  return (
    <button
      type="button"
      role="tab"
      className="case-tab"
      aria-selected={active}
      aria-label={name}
      aria-describedby={valueId}
      onClick={() => store.showView(project.id, loadCase)}
    >
      <span className="case-name">
        <span className={`dot ${dotClass(status.kind)}`} data-state={status.kind} title={STATUS_TITLES[status.kind]} aria-hidden="true" />
        {name}
      </span>
      <span className="case-value" id={valueId}>
        {headline ? `${headline.value}${headline.unit ? ` ${headline.unit}` : ""}` : STATUS_SHORT[status.kind] ?? ""}
      </span>
    </button>
  );
}

/**
 * The load case selector: four boxed buttons under the top bar, each with its name, its resistance (or why there is
 * none) and a status square. Boxed and filled when chosen, so it reads as a control and not as a heading.
 */
export function CaseBar({ project, active }: { project: Project; active?: LoadCase | "overview" | "help" }) {
  return (
    <nav className="case-bar" aria-label="Load cases">
      <span className="case-bar-label" id="case-bar-label">Load case</span>
      <div className="case-tabs" role="tablist" aria-label="Load case">
        {LOAD_CASES.map((c) => (
          <LoadCaseTab key={c} project={project} loadCase={c} active={active === c} />
        ))}
      </div>
    </nav>
  );
}

export function TopBar({ project, active, leading }: { project: Project | null; active?: LoadCase | "overview" | "help"; leading?: React.ReactNode }) {
  const store = useStore();
  return (
    <header className="topbar">
      {leading}
      <div className="brand">
        <button type="button" className="name" onClick={() => navigate({ page: "home" })}>stainless-csm</button>
        {project ? <span aria-hidden="true">/</span> : null}
        {project ? <ProjectMenu project={project} /> : null}
      </div>
      <div className="right">
        <Switch checked={store.explain} onChange={store.setExplain} label="Explain" />
        {project ? (
          <button type="button" className="tab" aria-selected={active === "overview"} onClick={() => navigate({ page: "overview", projectId: project.id })}>Overview</button>
        ) : null}
        <button type="button" className="tab" aria-selected={active === "help"} onClick={() => navigate({ page: "help" })}>Help</button>
      </div>
    </header>
  );
}

/** A hidden file input behind a button: reads an exported project file and adds it. */
export function ImportButton({ children }: { children: string }) {
  const store = useStore();
  const ref = useRef<HTMLInputElement>(null);
  const [error, setError] = useState<string | null>(null);
  return (
    <>
      <button type="button" className="btn" onClick={() => ref.current?.click()}>{children}</button>
      <input
        ref={ref}
        type="file"
        accept="application/json,.json"
        hidden
        aria-label="Project file"
        onChange={async (e) => {
          const file = e.target.files?.[0];
          e.target.value = "";
          if (!file) return;
          const project = parseImport(await file.text());
          if (!project) return setError("That file is not an exported project.");
          setError(null);
          store.openProject(store.importProject(project));
        }}
      />
      {error ? <span role="alert">{error}</span> : null}
    </>
  );
}
