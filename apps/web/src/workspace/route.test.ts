import { describe, expect, it } from "vitest";
import { hashFor, parseHash } from "./route";

describe("route", () => {
  it("parses and prints every page", () => {
    expect(parseHash("")).toEqual({ page: "home" });
    expect(parseHash("#/help")).toEqual({ page: "help" });
    expect(parseHash("#/p/abc/overview")).toEqual({ page: "overview", projectId: "abc" });
    const r = parseHash("#/p/abc/bending/slenderness");
    expect(r).toEqual({ page: "workspace", projectId: "abc", loadCase: "bending", view: "slenderness" });
    expect(hashFor(r)).toBe("#/p/abc/bending/slenderness");
  });
  it("falls back to the case's first view", () => {
    expect(parseHash("#/p/abc/combined")).toMatchObject({ loadCase: "combined", view: "interaction" });
  });
});
