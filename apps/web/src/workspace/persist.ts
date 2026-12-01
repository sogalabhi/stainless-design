import { emptyInputs, isLoadCase, isView, type Inputs, type Project } from "./model";

const KEY = "stainless-csm.projects.v1";
const EXPLAIN_KEY = "stainless-csm.explain.v1";

/** Storage can be missing or throw (private windows, blocked site data): the app then just does not remember. */
export function loadProjects(storage: Storage | undefined = safeStorage()): Project[] {
  try {
    const raw = storage?.getItem(KEY);
    if (!raw) return [];
    const parsed: unknown = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed.map(readProject).filter((p): p is Project => p !== null) : [];
  } catch {
    return [];
  }
}

export function saveProjects(projects: Project[], storage: Storage | undefined = safeStorage()): void {
  try {
    storage?.setItem(KEY, JSON.stringify(projects));
  } catch {
    /* not remembered */
  }
}

export function loadExplain(storage: Storage | undefined = safeStorage()): boolean {
  try {
    return storage?.getItem(EXPLAIN_KEY) === "on"; // off until the user switches it on
  } catch {
    return true;
  }
}

export function saveExplain(on: boolean, storage: Storage | undefined = safeStorage()): void {
  try {
    storage?.setItem(EXPLAIN_KEY, on ? "on" : "off");
  } catch {
    /* not remembered */
  }
}

function safeStorage(): Storage | undefined {
  try {
    return typeof localStorage === "undefined" ? undefined : localStorage;
  } catch {
    return undefined;
  }
}

/** Reads one project from untrusted JSON (storage or an imported file). Fields it does not know stay empty. */
export function readProject(value: unknown): Project | null {
  if (typeof value !== "object" || value === null) return null;
  const v = value as Record<string, unknown>;
  if (typeof v.id !== "string" || typeof v.name !== "string" || typeof v.inputs !== "object" || v.inputs === null) return null;
  const base = emptyInputs();
  const given = v.inputs as Partial<Inputs>;
  const inputs: Inputs = {
    material: { ...base.material, ...given.material },
    deformation: { ...base.deformation, ...given.deformation },
    tension: { ...base.tension, ...given.tension },
    bending: { ...base.bending, ...given.bending },
    combined: { ...base.combined, ...given.combined },
    member: { ...base.member, ...given.member },
  };
  const loadCase = typeof v.loadCase === "string" && isLoadCase(v.loadCase) ? v.loadCase : "tension";
  const view = typeof v.view === "string" && isView(v.view) ? v.view : "stress";
  const now = Date.now();
  return {
    id: v.id,
    name: v.name,
    createdAt: typeof v.createdAt === "number" ? v.createdAt : now,
    updatedAt: typeof v.updatedAt === "number" ? v.updatedAt : now,
    exampleId: typeof v.exampleId === "string" ? v.exampleId : null,
    inputs,
    loadCase,
    view,
  };
}

export const EXPORT_FORMAT = "stainless-csm-project";

export function exportProject(project: Project): string {
  return JSON.stringify({ format: EXPORT_FORMAT, version: 1, project }, null, 2);
}

/** Returns the project in an exported file, or null when the text is not one. */
export function parseImport(text: string): Project | null {
  try {
    const parsed = JSON.parse(text) as { format?: string; project?: unknown };
    return parsed.format === EXPORT_FORMAT ? readProject(parsed.project) : null;
  } catch {
    return null;
  }
}
