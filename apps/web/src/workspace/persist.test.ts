import { describe, expect, it } from "vitest";
import { EXAMPLES, exampleInputs } from "../projects/examples";
import { emptyInputs, newProject } from "./model";
import { exportProject, loadProjects, parseImport, readProject, saveProjects } from "./persist";

function memoryStorage(): Storage {
  const map = new Map<string, string>();
  return {
    getItem: (k) => map.get(k) ?? null,
    setItem: (k, v) => void map.set(k, v),
    removeItem: (k) => void map.delete(k),
    clear: () => map.clear(),
    key: () => null,
    length: 0,
  };
}

describe("persistence", () => {
  it("round-trips projects through storage", () => {
    const storage = memoryStorage();
    const project = newProject("a", "One", 1, exampleInputs(EXAMPLES[0]));
    saveProjects([project], storage);
    expect(loadProjects(storage)).toEqual([project]);
  });
  it("returns nothing when storage is empty, broken or missing", () => {
    expect(loadProjects(memoryStorage())).toEqual([]);
    const bad = memoryStorage();
    bad.setItem("stainless-csm.projects.v1", "{not json");
    expect(loadProjects(bad)).toEqual([]);
    expect(loadProjects(undefined)).toEqual([]);
  });
  it("exports and imports a project, and refuses other files", () => {
    const project = newProject("a", "One", 1);
    expect(parseImport(exportProject(project))).toEqual(project);
    expect(parseImport('{"format":"other"}')).toBeNull();
    expect(parseImport("nope")).toBeNull();
  });
  it("fills unknown fields from the empty inputs", () => {
    const read = readProject({ id: "x", name: "y", inputs: { material: { fy: 1 } } });
    expect(read?.inputs.material.fy).toBe(1);
    expect(read?.inputs.tension).toEqual(emptyInputs().tension);
  });
});
