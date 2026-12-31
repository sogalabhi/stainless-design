import { describe, expect, it } from "vitest";
import { LOCAL_STUB } from "./diagrams";
import { crestOutline, crests, halfSineBow, project, wallCells, wallDeflection, wallPoint } from "./localBuckling";

const s = LOCAL_STUB;
const along = Array.from({ length: 41 }, (_, i) => (s.length * i) / 40);

describe("the local buckling sketch: plate buckling of the walls of a short tube", () => {
  it("keeps the corners (the held edges of the walls) straight, so the member axis stays straight", () => {
    for (const z of along) {
      expect(wallDeflection(s, 0, z)).toBeCloseTo(0, 9);
      expect(wallDeflection(s, s.b, z)).toBeCloseTo(0, 9);
      // the corner shared by the two walls drawn is the same point on both
      const [ax, ay] = wallPoint(s, "A", s.b, z);
      const [bx, by] = wallPoint(s, "B", s.b, z);
      expect(ax).toBeCloseTo(bx, 9);
      expect(ay).toBeCloseTo(by, 9);
      expect(ax).toBeCloseTo(project(s, s.b, s.b, z)[0], 9);
    }
  });

  it("bows each wall as one half sine across its width, largest in the middle", () => {
    const crest = crests(s)[0];
    const across = [0.1, 0.25, 0.5, 0.75, 0.9].map((f) => wallDeflection(s, f * s.b, crest));
    expect(across[2]).toBeCloseTo(s.amplitude, 9);
    expect(across[0]).toBeCloseTo(across[4], 9);
    expect(across[1]).toBeLessThan(across[2]);
    expect(across.every((w) => w > 0)).toBe(true);
  });

  it("wrinkles in short half waves along the member, each about as long as the wall is wide, and is held at the loaded ends", () => {
    const halfWave = s.length / s.waves;
    expect(s.waves).toBeGreaterThanOrEqual(2); // not one bow over the length: that is overall buckling
    expect(halfWave / s.b).toBeGreaterThan(0.8);
    expect(halfWave / s.b).toBeLessThan(1.3);
    expect(wallDeflection(s, s.b / 2, 0)).toBeCloseTo(0, 9);
    expect(wallDeflection(s, s.b / 2, s.length)).toBeCloseTo(0, 9);
    // the deflection changes sign from one half wave to the next
    const signs = crests(s).map((c) => Math.sign(wallDeflection(s, s.b / 2, c)));
    for (let k = 1; k < signs.length; k += 1) expect(signs[k]).toBe(-signs[k - 1]);
  });

  it("moves neighbouring walls in opposite senses (one out, the next in), alternating along the length", () => {
    const a = wallCells(s, "A");
    const b = wallCells(s, "B");
    expect(a).toHaveLength(s.waves);
    a.forEach((cell, k) => {
      expect(b[k].sense).toBe(-cell.sense);
      if (k > 0) expect(cell.sense).toBe(-a[k - 1].sense);
    });
  });

  it("draws the section at a crest as a closed outline through the four fixed corners, two walls out and two in", () => {
    const d = crestOutline(0, 0, 40, 6);
    expect(d.endsWith("Z")).toBe(true);
    for (const corner of ["M -20.0 -20.0", "L 20.0 -20.0", "L 20.0 20.0", "L -20.0 20.0"]) expect(d).toContain(corner);
    // the middle of the right wall goes out (x > 20), the middle of the top wall goes in (y > -20)
    expect(d).toContain("L 26.0 0.0");
    expect(d).toContain("L 0.0 -14.0");
  });

  it("draws overall buckling as one half sine between the pinned ends", () => {
    const d = halfSineBow(95, 44, 236, 30, 4);
    expect(d).toBe("M 95.0 44.0 L 116.2 92.0 L 125.0 140.0 L 116.2 188.0 L 95.0 236.0");
  });
});
