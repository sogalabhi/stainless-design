import { CUSTOM } from "../lib/material";
import type { BendingFormState } from "../lib/bending";
import type { Inputs } from "./model";

/** One line of the inputs table of the Overview: what the user entered, with its unit. */
export type InputRow = { group: string; name: string; value: string; unit: string };

const num = (v: number) => String(v); // as entered

function bendingRows(group: string, prefix: string, b: BendingFormState, sectionAxis: boolean): InputRow[] {
  const rows: InputRow[] = [];
  const add = (name: string, value: number | string | null, unit = "") => {
    if (value === null || value === undefined) return;
    rows.push({ group, name: `${prefix}${name}`, value: typeof value === "number" ? num(value) : value, unit });
  };
  if (sectionAxis && b.axis) add("Axis of bending", b.axis === "major" ? "major axis (y-y)" : "minor axis (z-z)");
  if (b.direction === "hogging") add("Direction", "hogging");
  add("W_el", b.wEl, "mm³");
  add("W_pl", b.wPl, "mm³");
  add("λ_LT", b.lambdaLT);
  for (const [role, k] of Object.entries(b.kSigma)) if (k !== null) add(`k_σ, ${role}`, k);
  add("σ_cr,cs typed", b.sigmaCr, "N/mm²");
  add("M_c,Rd typed", b.mCRd, "kN·m");
  if (b.symmetric === false) add("Section symmetric about the axis", "no, B.6.3.3 used");
  add("Neutral axis depth h", b.neutral.depth, "mm");
  add("Elastic neutral axis", b.neutral.elasticAxis, "mm");
  add("Plastic neutral axis", b.neutral.plasticAxis, "mm");
  add("Design axis method", b.neutral.method);
  return rows;
}

/** Everything the user typed or chose, as entered and only what is filled. Nothing here comes from the engine. */
export function inputRows(inputs: Inputs): InputRow[] {
  const rows: InputRow[] = [];
  const add = (group: string, name: string, value: number | string | null | undefined, unit = "") => {
    if (value === null || value === undefined) return;
    rows.push({ group, name, value: typeof value === "number" ? num(value) : value, unit });
  };
  const { material: m, deformation: d, tension: t, combined: c, member } = inputs;

  if (m.designation !== CUSTOM) add("Material", "Grade", m.designation);
  else if (m.fy !== null || m.fu !== null || m.family !== null) add("Material", "Grade", "custom");
  if (m.designation === CUSTOM) add("Material", "Family", m.family);
  if (m.designation === CUSTOM) {
    add("Material", "f_y", m.fy, "N/mm²");
    add("Material", "f_u", m.fu, "N/mm²");
  }
  add("Material", "E", m.elasticModulus, "N/mm²");
  if (m.enhanced) add("Material", "Strength", "f_ya and f_ua used (B.3(3))");
  if (m.coldFormed) {
    const cf = m.coldFormed;
    add("Material", "Cold-formed product, f_ya and f_ua from 5.1.2.3", cf.product);
    add("Material", "t", cf.thickness, "mm");
    add("Material", "Elongation after fracture", cf.elongationPercent, "%");
    add("Material", "r", cf.radiusAs2t ? "2t" : cf.radius, cf.radiusAs2t ? "" : "mm");
    add("Material", "n_c", cf.corners);
    add("Material", "A of the cold-formed section", cf.area, "mm²");
    add("Material", "b", cf.b, "mm");
    add("Material", "h", cf.h, "mm");
    add("Material", "d", cf.d, "mm");
  }

  add("Section", "Shape", d.shape);
  add("Section", "Fabrication", d.fabrication);
  if (d.custom) {
    const plates = d.plates.filter((p) => p.width !== null || p.thickness !== null).length;
    if (plates > 0) add("Section", "Plates typed in the table", plates);
  }
  add("Section", "d", d.d, "mm");
  add("Section", "h", d.h, "mm");
  add("Section", "b", d.b, "mm");
  add("Section", "t", d.t, "mm");
  add("Section", "t_w", d.tw, "mm");
  add("Section", "t_f", d.tf, "mm");
  add("Section", "r", d.r, "mm");
  add("Section", "s", d.s, "mm");
  add("Section", "c_stem", d.cStem, "mm");
  add("Section", "r_o", d.rO, "mm");
  add("Section", "A", t.area, "mm²");
  if (t.hasHoles) add("Section", "Holes in the section", "yes");

  add("Factors", "γ_M0", t.gammaM0);
  add("Factors", "Ω", d.omega);
  add("Factors", "ν", d.poissonRatio);

  const kRows = Object.entries(d.kSigma).filter(([, k]) => k !== null);
  for (const [role, k] of kRows) add("Compression", `k_σ, ${role}`, k);
  add("Compression", "σ_cr,cs typed", d.sigmaCr, "N/mm²");

  rows.push(...bendingRows("Bending", "", inputs.bending, true));

  add("Combined", "N_Ed (compression positive)", c.nEd, "kN");
  add("Combined", "M_y,Ed", c.myEd, "kN·m");
  add("Combined", "M_z,Ed", c.mzEd, "kN·m");
  add("Combined", "M_Ed (tube)", c.mEd, "kN·m");
  rows.push(...bendingRows("Combined", "About y-y: ", c.y, false), ...bendingRows("Combined", "About z-z: ", c.z, false), ...bendingRows("Combined", "Tube: ", c.tube, false));

  add("Member", "Member type", member.type);
  add("Member", "λ̄_y", member.lambdaY);
  add("Member", "λ̄_z", member.lambdaZ);
  return rows;
}
