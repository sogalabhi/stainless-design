import { describe, expect, it } from "vitest";
import { defaultDeformationForm, type DeformationFormState } from "./geometry";
import { centroidOffset, flatWidths, plateByLabel, scaledDims, stageSection } from "./stageSection";

const rolledI: DeformationFormState = {
  ...defaultDeformationForm,
  kind: "template",
  shape: "I-section",
  fabrication: "rolled",
  h: 200,
  b: 100,
  tw: 5.6,
  tf: 8.5,
  r: 12,
};
const rhs: DeformationFormState = { ...defaultDeformationForm, kind: "template", shape: "rectangular hollow section", h: 150, b: 100, t: 5 };
const tube: DeformationFormState = { ...defaultDeformationForm, kind: "chs", shape: "circular hollow section", d: 100, t: 3 };

describe("the section the stage draws", () => {
  it("is the typed outline, upright for compression, tension and major-axis bending", () => {
    const s = stageSection(rolledI, "compression", null)!;
    expect([s.width, s.height, s.turned]).toEqual([100, 200, false]);
    expect(stageSection(rolledI, "bending", "major")!.turned).toBe(false);
  });

  it("is turned a quarter for minor-axis bending, so the depth runs up the page", () => {
    const s = stageSection(rolledI, "bending", "minor")!;
    expect([s.width, s.height, s.turned]).toEqual([200, 100, true]);
    const r = stageSection(rhs, "bending", "minor")!;
    expect([r.width, r.height]).toEqual([150, 100]);
  });

  it("a tube is never turned and is as high as it is wide", () => {
    const s = stageSection(tube, "bending", "minor")!;
    expect([s.width, s.height, s.turned]).toEqual([100, 100, false]);
  });

  it("has no section when no dimensions were given", () => {
    expect(stageSection({ ...defaultDeformationForm, kind: "plates" }, "compression", null)).toBeNull();
    expect(stageSection({ ...defaultDeformationForm, kind: "sigma_cr" }, "compression", null)).toBeNull();
    expect(stageSection({ ...rolledI, tw: null }, "compression", null)).toBeNull();
  });

  it("scales only the thicknesses for the what-if", () => {
    const s = stageSection(rolledI, "compression", null, 0.5)!;
    expect([s.dims.h, s.dims.b, s.dims.tw, s.dims.tf, s.dims.r]).toEqual([200, 100, 2.8, 4.25, 12]);
    expect(scaledDims(rolledI as never, 2).t).toBeNull();
  });

  it("reads flat widths and governing plates from the engine's plate list", () => {
    const plates = [
      { label: "web", width: 159, role: "web", governing: true },
      { label: "flange", width: 35.2, role: "flange", governing: false },
    ] as never;
    expect(flatWidths(plates)).toEqual({ web: 159, flange: 35.2 });
    expect(plateByLabel(plates, "flange")?.role).toBe("flange");
    expect(plateByLabel(plates, null)).toBeNull();
  });
});

describe("where the engine's centroid lies on the drawn section", () => {
  const upright = { shape: "T-section" as const, fabrication: "rolled" as const, dims: {} as never, turned: false, width: 150, height: 150 };

  it("moves the centroid of a template (from the lower left corner of the box) to the middle of the depth", () => {
    expect(centroidOffset(upright, 110)).toBe(35);
    expect(centroidOffset(upright, 75)).toBe(0);
  });

  it("moves the centroid of nodes and links (node coordinates) by the middle of their box", () => {
    expect(centroidOffset({ ...upright, solids: [], centreY: 140 }, 101.5)).toBe(-38.5);
    expect(centroidOffset({ ...upright, solids: [] }, 101.5)).toBeNull();
  });

  it("is not known without the engine's value, or for a section turned a quarter", () => {
    expect(centroidOffset(upright, null)).toBeNull();
    expect(centroidOffset(null, 10)).toBeNull();
    expect(centroidOffset({ ...upright, turned: true }, 10)).toBeNull();
  });
});

describe("an angle in bending (G2)", () => {
  // equal sharp angle 100 x 100 x 10: the engine gives θ_u = 45°, and across the axes the depths 100√2 (about u)
  // and 77.78 mm (about v: from the heel to the outer corners of the leg tips, (100 + 10) / √2)
  const angle: DeformationFormState = { ...defaultDeformationForm, kind: "template", shape: "angle", h: 100, b: 100, t: 10, r: 0 };

  it("is turned so the direction across its principal axis runs up the page", () => {
    const u = stageSection(angle, "bending", "major", 1, false, 45)!;
    expect(u.solids).toBeDefined();
    expect(u.turned).toBe(false);
    expect(u.height).toBeCloseTo(100 * Math.SQRT2, 6);
    const v = stageSection(angle, "bending", "minor", 1, false, 45)!;
    expect(v.height).toBeCloseTo(110 / Math.SQRT2, 6);
  });

  it("is drawn upright until the engine's principal angle is known, and never turned outside bending", () => {
    expect(stageSection(angle, "bending", "major")!.solids).toBeUndefined();
    expect(stageSection(angle, "compression", null, 1, false, 45)!.solids).toBeUndefined();
  });

  it("at θ = 0 turns by a quarter for the minor axis, as the other shapes do", () => {
    const s = stageSection({ ...angle, b: 60 }, "bending", "minor", 1, false, 0)!;
    expect(s.width).toBeCloseTo(100, 6);
    expect(s.height).toBeCloseTo(60, 6);
  });
});
