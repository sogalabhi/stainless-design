import { describe, expect, it } from "vitest";
import type { SectionPropertiesResponse } from "../../api/types";
import { geometryRef } from "./SectionInputs";

const about = (depth: number, elastic: number, plastic: number, wEl: number, wPl: number) => ({
  normal: { y: 0, z: 1 },
  depth,
  elastic_axis: elastic,
  plastic_axis: plastic,
  w_el_low: wEl,
  w_el_high: wEl * 1.2,
  w_el: wEl,
  w_pl: wPl,
});

const properties = {
  area: 1900,
  w_el_y: { value: 24_000 },
  w_el_z: { value: 24_000 },
  w_pl_y: 43_000,
  w_pl_z: 43_000,
  fibres: { top: 71.8, bottom: 28.2 },
  height: 100,
  plastic_axis_y: 9.5,
  principal: {
    angle_deg: 45,
    i_u: 2.87e6,
    i_v: 7.3e5,
    about_u: about(141.4, 70.7, 70.7, 40_500, 63_900),
    about_v: about(77.8, 37.2, 37.1, 18_100, 32_200),
  },
} as unknown as SectionPropertiesResponse;

describe("the geometry values offered to the inputs", () => {
  it("are about the principal axes u and v for an angle", () => {
    const ref = geometryRef(properties, "angle");
    expect(ref.modulus("el", "major")).toBe(40_500);
    expect(ref.modulus("pl", "minor")).toBe(32_200);
    expect(ref.neutralAxis(false, "minor")).toEqual({ depth: 77.8, elastic: 37.2, plastic: 37.1 });
    // hogging: measured from the other edge, which is then in tension
    const hog = ref.neutralAxis(true, "major")!;
    expect(hog.depth).toBe(141.4);
    expect(hog.elastic).toBeCloseTo(141.4 - 70.7, 9);
  });

  it("are about y and z for any other shape, the B.6.3.3 positions for the major axis only", () => {
    const ref = geometryRef(properties, "T-section");
    expect(ref.modulus("el", "major")).toBe(24_000);
    expect(ref.neutralAxis(false, "major")).toEqual({ depth: 100, elastic: 28.2, plastic: 9.5 });
    expect(ref.neutralAxis(false, "minor")).toBeNull();
  });
});
