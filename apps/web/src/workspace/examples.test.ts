import { describe, expect, it } from "vitest";
import combinedChs from "../test/fixtures/combined_chs_b28.json";
import combinedIB23 from "../test/fixtures/combined_i_b23.json";
import combinedRhsB21 from "../test/fixtures/combined_rhs_b21.json";
import combinedRhsB23 from "../test/fixtures/combined_rhs_b23.json";
import { EXAMPLES, exampleInputs, findExample } from "../projects/examples";
import { emptyInputs, LOAD_CASES } from "./model";
import { buildRequest, missingBySection } from "./requests";
import { isEmptyProject } from "./status";

describe("examples", () => {
  it("give every field a source", () => {
    for (const e of EXAMPLES) for (const f of e.fields) expect(f.source.length).toBeGreaterThan(10);
  });

  it("fill the rolled I of the paper with its root radius and the values of the geometry helper", () => {
    const before = JSON.stringify(emptyInputs());
    const rolled = exampleInputs(EXAMPLES[0]);
    expect(rolled.deformation.h).toBe(200);
    expect(rolled.deformation.r).toBe(12); // docs/paper/build_paper.py, 5.1
    expect(rolled.tension.area).toBe(2848.42); // the Use button's six figures of the paper's 2848 mm²
    expect(rolled.bending.wEl).toBe(194318);
    expect(isEmptyProject(rolled)).toBe(false);
    expect(JSON.stringify(emptyInputs())).toBe(before);
  });

  it("build the custom section with its plates", () => {
    const unequal = exampleInputs(findExample("unequal-i")!);
    expect(unequal.deformation.nodes).toHaveLength(6);
    expect(unequal.deformation.plates).toHaveLength(5);
  });

  it("list the circular and rectangular hollow sections of the combined tests", () => {
    expect(EXAMPLES.map((e) => e.id)).toEqual(expect.arrayContaining(["rhs-150", "chs-100"]));
    const rhs = exampleInputs(findExample("rhs-150")!);
    expect([rhs.deformation.h, rhs.deformation.b, rhs.deformation.t, rhs.deformation.rO]).toEqual([150, 100, 6, 12]);
    expect(findExample("rhs-150")!.fields.some((f) => /tests\/test_api\.py/.test(f.source))).toBe(true);
    expect(findExample("chs-100")!.fields.some((f) => /combined_chs_body/.test(f.source))).toBe(true);
  });

  // every load case of every example has all it asks for; the unequal-flange I is asked for the B.6.3.3 inputs only after the engine says so
  it.each(EXAMPLES.map((e) => [e.id] as const))("%s: nothing is missing and a request is built for each of the four load cases", (id) => {
    const inputs = exampleInputs(findExample(id)!);
    const hints = { neutralAxis: false }; // the unequal-flange example sets symmetric: false itself, so no engine hint is needed
    for (const loadCase of LOAD_CASES) {
      expect(Object.values(missingBySection(inputs, loadCase, hints)).flat().map((m) => m.label)).toEqual([]);
      expect(buildRequest(inputs, loadCase, hints)).not.toBeNull();
    }
  });

  // the recorded answers of the engine (src/test/fixtures/combined_*.json) were asked for with these examples' own requests
  it.each([
    ["rolled-i", combinedIB23],
    ["shs-80", combinedRhsB21],
    ["rhs-150", combinedRhsB23],
    ["chs-100", combinedChs],
  ] as const)("%s: the combined request carries the actions of the recorded answer", (id, recorded) => {
    const built = buildRequest(exampleInputs(findExample(id)!), "combined")!;
    expect(built.loadCase).toBe("combined");
    const body = built.body as { n_ed: number; m_y_ed?: number; m_z_ed?: number; m_ed?: number };
    expect(body.n_ed).toBe(recorded.n_ed);
    expect(body.m_y_ed ?? null).toBe(recorded.m_y_ed);
    expect(body.m_z_ed ?? null).toBe(recorded.m_z_ed);
    expect(body.m_ed ?? null).toBe(recorded.m_ed ?? null);
  });
});
