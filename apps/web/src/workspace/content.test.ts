import { describe, expect, it } from "vitest";
import { LOAD_CASES } from "./model";
import { loadCaseName } from "../explain/content";

describe("explain names", () => {
  it("uses plain words when Explain is on and the technical ones when off", () => {
    expect(LOAD_CASES.map((c) => loadCaseName(c, true))).toEqual(["Pull", "Squeeze", "Bending", "Squeeze + bending"]);
    expect(LOAD_CASES.map((c) => loadCaseName(c, false))).toEqual(["Tension", "Compression", "Bending", "Combined"]);
  });
});
