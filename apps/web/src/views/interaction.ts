import type { CombinedResponse } from "../api/types";
import { formatFixed } from "../lib/format";
import { kn, knM } from "../lib/format";
import { yAt, type Pt } from "./chart";

/** One curve of an interaction chart: the engine's points, scaled to kN and kN m. Nothing is evaluated here. */
export type Curve = { key: string; label: string; points: Pt[]; used: boolean };

export type Panel = {
  key: "y" | "z" | "contour" | "tube";
  title: string;
  xLabel: string;
  yLabel: string;
  /** how the read-out names the two coordinates, in kN and kN m */
  xName: string;
  yName: string;
  curves: Curve[];
  point: { x: number; y: number; label: string };
  /** this panel is the criterion of the formula used, so the verdict colours its point */
  carries: boolean;
};

export type Interaction =
  | { kind: "panels"; formula: string; panels: Panel[] }
  | { kind: "sum"; formula: string; parts: { label: string; value: number }[]; total: number | null }
  | { kind: "none"; formula: string; reason: string };

const isI = (d: CombinedResponse) => d.a !== null && d.a !== undefined;

/** The clause names of the single-axis curves, by section: B.21 and B.22 (RHS), B.25 and B.26/B.27 (I-section). */
function axisNames(d: CombinedResponse): { y: string; z: string } {
  return isI(d) ? { y: "B.25", z: "B.26 and B.27" } : { y: "B.21", z: "B.22" };
}

const scale = (curve: { x: number; y: number }[], sx: number, sy: number): Pt[] => curve.map((p) => [p.x * sx, p.y * sy]);

/** The charts of a combined answer: curves as the engine returned them, in real units, with the design point. */
export function interactionOf(d: CombinedResponse): Interaction {
  const formula = d.formula_label;
  const { curves } = d;
  const nRd = kn(d.compression.resistance); // kN: the x of n_csm = 1
  const nEd = kn(d.n_ed);
  const names = axisNames(d);
  const panels: Panel[] = [];
  const verdictOn = d.formula;

  if (curves.chs_b28 && curves.chs_b29 && d.bending && d.m_ed !== null && d.m_ed !== undefined) {
    const mRd = knM(d.bending.resistance);
    const useB29 = d.formula === "b29";
    panels.push({
      key: "tube",
      title: "Axial force and moment",
      xLabel: "Axial force N, kN",
      yLabel: "Moment M, kN·m",
      xName: "N",
      yName: "M_N",
      curves: [
        { key: "b28", label: "B.28", points: scale(curves.chs_b28, nRd, mRd), used: !useB29 },
        { key: "b29", label: "B.29", points: scale(curves.chs_b29, nRd, mRd), used: useB29 },
      ],
      point: { x: nEd, y: knM(d.m_ed), label: `N_Ed = ${formatFixed(nEd, 1)} kN, M_Ed = ${formatFixed(knM(d.m_ed), 2)} kN·m` },
      carries: true,
    });
  }
  if (curves.y_curve && d.bending_y && d.m_y_ed !== null) {
    panels.push({
      key: "y",
      title: "About y-y",
      xLabel: "Axial force N, kN",
      yLabel: "Moment resistance M_N,y, kN·m",
      xName: "N",
      yName: "M_N,y",
      curves: [{ key: "y", label: names.y, points: scale(curves.y_curve, nRd, knM(d.bending_y.resistance)), used: true }],
      point: { x: nEd, y: knM(d.m_y_ed), label: `N_Ed = ${formatFixed(nEd, 1)} kN, M_y,Ed = ${formatFixed(knM(d.m_y_ed), 2)} kN·m` },
      carries: verdictOn === "b21" || verdictOn === "b25",
    });
  }
  if (curves.z_curve && d.bending_z && d.m_z_ed !== null) {
    panels.push({
      key: "z",
      title: "About z-z",
      xLabel: "Axial force N, kN",
      yLabel: "Moment resistance M_N,z, kN·m",
      xName: "N",
      yName: "M_N,z",
      curves: [{ key: "z", label: names.z, points: scale(curves.z_curve, nRd, knM(d.bending_z.resistance)), used: true }],
      point: { x: nEd, y: knM(d.m_z_ed), label: `N_Ed = ${formatFixed(nEd, 1)} kN, M_z,Ed = ${formatFixed(knM(d.m_z_ed), 2)} kN·m` },
      carries: verdictOn === "b22" || verdictOn === "b26" || verdictOn === "b27",
    });
  }
  if (curves.contour && d.m_n_y_rd && d.m_n_z_rd && d.m_y_ed !== null && d.m_z_ed !== null) {
    const my = knM(d.m_n_y_rd);
    const mz = knM(d.m_n_z_rd);
    panels.push({
      key: "contour",
      title: `Biaxial bending at N = ${formatFixed(nEd, 1)} kN`,
      xLabel: "Moment M_y, kN·m",
      yLabel: "Moment M_z, kN·m",
      xName: "M_y",
      yName: "M_z",
      curves: [{ key: "b23", label: "B.23", points: scale(curves.contour, my, mz), used: true }],
      point: { x: knM(d.m_y_ed), y: knM(d.m_z_ed), label: `M_y,Ed = ${formatFixed(knM(d.m_y_ed), 2)} kN·m, M_z,Ed = ${formatFixed(knM(d.m_z_ed), 2)} kN·m` },
      carries: true,
    });
  }
  if (panels.length > 0) return { kind: "panels", formula, panels };

  if (d.criterion === null || d.criterion === undefined) return { kind: "none", formula, reason: d.reason ?? "The engine shows no moment capacity for this case." };

  // B.24 and the axial case have no curve: the engine's own numbers are drawn as a sum of ratios
  const parts: { label: string; value: number }[] = [{ label: "n_csm", value: d.n_csm }];
  if (d.bending_y && d.m_y_ed) parts.push({ label: "M_y,Ed / M_csm,y,Rd", value: d.m_y_ed / d.bending_y.resistance });
  if (d.bending_z && d.m_z_ed) parts.push({ label: "M_z,Ed / M_csm,z,Rd", value: d.m_z_ed / d.bending_z.resistance });
  if (d.bending && d.m_ed) parts.push({ label: "M_Ed / M_csm,c,Rd", value: d.m_ed / d.bending.resistance });
  return { kind: "sum", formula, parts, total: d.criterion };
}

/** The nearest point of a panel's curves to a position (in the chart's own units, scaled by the caller). */
export function nearestPoint(panel: Panel, at: Pt, spanX: number, spanY: number): { curve: Curve; point: Pt } | null {
  let best: { curve: Curve; point: Pt; d: number } | null = null;
  for (const curve of panel.curves) {
    for (const point of curve.points) {
      const d = Math.hypot((point[0] - at[0]) / spanX, (point[1] - at[1]) / spanY);
      if (best === null || d < best.d) best = { curve, point, d };
    }
  }
  return best ? { curve: best.curve, point: best.point } : null;
}

/** Is the design point on or under the curve of the panel (the engine's curve read between its points)? Contour: inside the quarter. */
export function underCurve(panel: Panel): boolean | null {
  const curve = panel.curves.find((c) => c.used) ?? panel.curves[0];
  if (!curve) return null;
  if (panel.key === "contour") {
    // the contour falls as x grows: the point is inside when it is under the curve read at its own x
    const sorted = [...curve.points].sort((a, b) => a[0] - b[0]);
    return panel.point.y <= yAt(sorted, panel.point.x) + 1e-9;
  }
  return panel.point.y <= yAt(curve.points, panel.point.x) + 1e-9;
}
