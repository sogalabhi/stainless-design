import { createContext, useCallback, useContext, useEffect, useMemo, useReducer, useState, type ReactNode } from "react";
import { findExample, exampleInputs } from "../projects/examples";
import type { DrawerTab } from "../explain/content";
import { defaultView, newProject, type Inputs, type LoadCase, type Project, type View } from "./model";
import { loadExplain, loadProjects, saveExplain, saveProjects } from "./persist";
import { navigate, useRoute, type Route } from "./route";
import type { SummaryResponse } from "../api/types";
import type { RunRecord } from "./status";

type Action =
  | { type: "add"; project: Project }
  | { type: "rename"; id: string; name: string; now: number }
  | { type: "delete"; id: string }
  | { type: "setInputs"; id: string; update: (inputs: Inputs) => Inputs; now: number }
  | { type: "setView"; id: string; loadCase: LoadCase; view: View };

export function projectsReducer(state: Project[], action: Action): Project[] {
  switch (action.type) {
    case "add":
      return [action.project, ...state];
    case "rename":
      return state.map((p) => (p.id === action.id ? { ...p, name: action.name, updatedAt: action.now } : p));
    case "delete":
      return state.filter((p) => p.id !== action.id);
    case "setInputs":
      return state.map((p) => (p.id === action.id ? { ...p, inputs: action.update(p.inputs), updatedAt: action.now } : p));
    case "setView":
      return state.map((p) => (p.id === action.id ? { ...p, loadCase: action.loadCase, view: action.view } : p));
  }
}

export type Store = {
  projects: Project[];
  route: Route;
  explain: boolean;
  setExplain: (on: boolean) => void;
  drawer: DrawerTab | null;
  toggleDrawer: (tab: DrawerTab) => void;
  openDrawer: (tab: DrawerTab) => void;
  /** The trace step (by its symbol) the Full working tab scrolls to and marks; null when none is picked */
  step: string | null;
  /** Opens the Full working tab at the step */
  selectStep: (symbol: string) => void;
  slider: number; // 0 to 1 along the engine frames of the shown load case (0 unloaded, 1 the strain limit); both drawings read it
  setSlider: (value: number) => void;
  /** The latest answer of the engine per project and load case (not saved with the project) */
  runs: Record<string, Partial<Record<LoadCase, RunRecord>>>;
  setRun: (projectId: string, loadCase: LoadCase, run: RunRecord) => void;
  summaries: Record<string, SummaryResponse | null>;
  setSummary: (projectId: string, summary: SummaryResponse | null) => void;
  createProject: () => string;
  openExample: (exampleId: string) => string | null;
  openProject: (id: string) => void;
  renameProject: (id: string, name: string) => void;
  duplicateProject: (id: string) => string | null;
  deleteProject: (id: string) => void;
  importProject: (project: Project) => string;
  setInputs: (id: string, update: (inputs: Inputs) => Inputs) => void;
  showView: (id: string, loadCase: LoadCase, view?: View) => void;
};

const Ctx = createContext<Store | null>(null);

export function useStore(): Store {
  const store = useContext(Ctx);
  if (!store) throw new Error("useStore outside StoreProvider");
  return store;
}

let counter = 0;
const makeId = () => `${Date.now().toString(36)}${(counter++).toString(36)}${Math.random().toString(36).slice(2, 6)}`;

export function StoreProvider({ children }: { children: ReactNode }) {
  const [projects, dispatch] = useReducer(projectsReducer, undefined, () => loadProjects());
  const [explain, setExplainState] = useState<boolean>(() => loadExplain());
  const [drawer, setDrawer] = useState<DrawerTab | null>(null);
  const [step, setStep] = useState<string | null>(null);
  const [slider, setSlider] = useState(1);
  const [runs, setRuns] = useState<Store["runs"]>({});
  const [summaries, setSummaries] = useState<Store["summaries"]>({});
  const route = useRoute();

  useEffect(() => saveProjects(projects), [projects]);

  const setExplain = useCallback((on: boolean) => {
    setExplainState(on);
    saveExplain(on);
  }, []);
  const setRun = useCallback((projectId: string, loadCase: LoadCase, run: RunRecord) => {
    setRuns((all) => {
      const before = all[projectId]?.[loadCase];
      if (before && before.data === run.data && before.error === run.error && before.fetching === run.fetching) return all;
      return { ...all, [projectId]: { ...all[projectId], [loadCase]: run } };
    });
  }, []);
  const setSummary = useCallback((projectId: string, summary: SummaryResponse | null) => {
    setSummaries((all) => (all[projectId] === summary ? all : { ...all, [projectId]: summary }));
  }, []);
  const toggleDrawer = useCallback((tab: DrawerTab) => setDrawer((cur) => (cur === tab ? null : tab)), []);
  const openDrawer = useCallback((tab: DrawerTab) => setDrawer(tab), []);
  const selectStep = useCallback((symbol: string) => {
    setStep(symbol);
    setDrawer("working");
  }, []);

  const store = useMemo<Store>(() => {
    const open = (project: Project) => navigate({ page: "workspace", projectId: project.id, loadCase: project.loadCase, view: project.view });
    return {
      projects,
      route,
      explain,
      setExplain,
      drawer,
      toggleDrawer,
      openDrawer,
      step,
      selectStep,
      slider,
      setSlider,
      runs,
      setRun,
      summaries,
      setSummary,
      createProject: () => {
        const project = newProject(makeId(), "New project", Date.now());
        dispatch({ type: "add", project });
        open(project);
        return project.id;
      },
      openExample: (exampleId) => {
        const example = findExample(exampleId);
        if (!example) return null;
        const project = newProject(makeId(), example.name, Date.now(), exampleInputs(example), example.id);
        dispatch({ type: "add", project });
        open(project);
        return project.id;
      },
      openProject: (id) => {
        const project = projects.find((p) => p.id === id);
        // a project created a moment ago is not in this closure yet: open it on the first load case
        navigate({ page: "workspace", projectId: id, loadCase: project?.loadCase ?? "tension", view: project?.view ?? "stress" });
      },
      renameProject: (id, name) => dispatch({ type: "rename", id, name: name.trim() || "Untitled project", now: Date.now() }),
      duplicateProject: (id) => {
        const source = projects.find((p) => p.id === id);
        if (!source) return null;
        const copy: Project = { ...structuredClone(source), id: makeId(), name: `${source.name} (copy)`, createdAt: Date.now(), updatedAt: Date.now() };
        dispatch({ type: "add", project: copy });
        return copy.id;
      },
      deleteProject: (id) => {
        dispatch({ type: "delete", id });
        navigate({ page: "home" });
      },
      importProject: (project) => {
        const imported = { ...project, id: makeId(), updatedAt: Date.now() };
        dispatch({ type: "add", project: imported });
        return imported.id;
      },
      setInputs: (id, update) => dispatch({ type: "setInputs", id, update, now: Date.now() }),
      showView: (id, loadCase, view) => {
        const next = view ?? defaultView(loadCase);
        dispatch({ type: "setView", id, loadCase, view: next });
        navigate({ page: "workspace", projectId: id, loadCase, view: next });
      },
    };
  }, [projects, route, explain, setExplain, drawer, toggleDrawer, openDrawer, step, selectStep, slider, runs, setRun, summaries, setSummary]);

  return <Ctx.Provider value={store}>{children}</Ctx.Provider>;
}
