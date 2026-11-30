import { describe, expect, it } from "vitest";
import { EXAMPLES, exampleInputs } from "../projects/examples";
import { emptyInputs } from "./model";
import { isEmptyProject } from "./status";

describe("examples", () => {
  it("give every field a source", () => {
    for (const e of EXAMPLES) for (const f of e.fields) expect(f.source.length).toBeGreaterThan(10);
  });
  it("fill only what they list and leave the empty project untouched", () => {
    const before = JSON.stringify(emptyInputs());
    const rolled = exampleInputs(EXAMPLES[0]);
    expect(rolled.deformation.h).toBe(200);
    expect(rolled.deformation.r).toBeNull();
    expect(rolled.tension.area).toBeNull();
    expect(isEmptyProject(rolled)).toBe(false);
    expect(JSON.stringify(emptyInputs())).toBe(before);
  });
  it("build the custom section with its plates", () => {
    const unequal = exampleInputs(EXAMPLES.find((e) => e.id === "unequal-i")!);
    expect(unequal.deformation.nodes).toHaveLength(6);
    expect(unequal.deformation.plates).toHaveLength(5);
  });
});
