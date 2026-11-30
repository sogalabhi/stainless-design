import { missingBendingItems } from "../lib/bending";
import { missingDeformationItems } from "../lib/geometry";
import type { MissingItem } from "../lib/inputs";
import { CUSTOM } from "../lib/material";
import { missingTensionItems } from "../lib/tension";
import { emptyInputs, type Inputs, type LoadCase } from "./model";

export type StepKey = "material" | "section" | "case" | "factors" | "member";

/** What is still missing in each step. Computed from the inputs only: no engine value is involved. */
export function missingBySection(inputs: Inputs, loadCase: LoadCase): Record<StepKey, MissingItem[]> {
  const { material, deformation, tension, bending } = inputs;
  const mat: MissingItem[] = [];
  if (material.elasticModulus === null) mat.push({ label: "E", group: "material", field: "E" });
  if (material.designation === CUSTOM) {
    if (material.fy === null) mat.push({ label: "f_y", group: "material", field: "fy" });
    if (material.fu === null) mat.push({ label: "f_u", group: "material", field: "fu" });
    if (material.family === null) mat.push({ label: "the family", group: "material", field: "family" });
  }
  const deformationItems = missingDeformationItems(deformation, loadCase !== "tension" && loadCase !== "combined");
  const section = deformationItems.filter((i) => i.group === "section");
  const factors: MissingItem[] = [];
  if (tension.gammaM0 === null) factors.push({ label: "γ_M0", group: "section", field: "gammaM0" });
  for (const i of deformationItems) if (i.group === "deformation" && (i.field === "omega" || i.field === "nu")) factors.push(i);
  let own: MissingItem[] = [];
  if (loadCase === "tension") own = missingTensionItems(tension).filter((i) => i.field === "area");
  else if (loadCase === "compression") own = deformationItems.filter((i) => i.group === "deformation" && i.field !== "omega" && i.field !== "nu");
  else if (loadCase === "bending") own = missingBendingItems(deformation.shape, deformation, bending, tension).filter((i) => i.group === "bending");
  return { material: mat, section, case: own, factors, member: [] };
}

export type CaseState = "empty" | "waiting" | "ready";

export function isEmptyProject(inputs: Inputs): boolean {
  return JSON.stringify(inputs) === JSON.stringify(emptyInputs());
}

export function caseState(inputs: Inputs, loadCase: LoadCase): CaseState {
  if (isEmptyProject(inputs)) return "empty";
  if (loadCase === "combined") return "waiting";
  const missing = missingBySection(inputs, loadCase);
  const count = missing.material.length + missing.section.length + missing.case.length + missing.factors.length;
  return count === 0 ? "ready" : "waiting";
}
