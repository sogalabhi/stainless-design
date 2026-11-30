import type { MemberTypeKey } from "../api/types";
import { defaultBendingForm, type BendingFormState } from "../lib/bending";
import { defaultCombinedForm, type CombinedFormState } from "../lib/combined";
import { defaultDeformationForm, type DeformationFormState } from "../lib/geometry";
import { defaultMaterialForm, type MaterialFormState } from "../lib/material";
import { defaultTensionForm, type TensionFormState } from "../lib/tension";

export type LoadCase = "tension" | "compression" | "bending" | "combined";
export const LOAD_CASES: LoadCase[] = ["tension", "compression", "bending", "combined"];

export type View = "stress" | "3d" | "material" | "slenderness" | "interaction";

/** Which views a load case offers (docs/ui-v2-spec.md section 3). */
export const VIEWS_BY_CASE: Record<LoadCase, View[]> = {
  tension: ["stress", "3d", "material"],
  compression: ["stress", "3d", "material", "slenderness"],
  bending: ["stress", "3d", "material", "slenderness"],
  combined: ["interaction", "material"],
};

/** Everything the user types, in the form shapes the request builders already read. Empty by default. */
export type Inputs = {
  material: MaterialFormState;
  deformation: DeformationFormState; // the section, its plates and the factors Omega and nu
  tension: TensionFormState; // A and gamma_M0
  bending: BendingFormState;
  combined: CombinedFormState; // N_Ed and the moments, and the bending inputs per loaded axis
  member: { type: MemberTypeKey | null; lambdaY: number | null; lambdaZ: number | null }; // the optional scope check only
};

export function emptyInputs(): Inputs {
  return {
    material: { ...defaultMaterialForm },
    deformation: structuredClone(defaultDeformationForm),
    tension: { ...defaultTensionForm },
    bending: structuredClone(defaultBendingForm),
    combined: structuredClone(defaultCombinedForm),
    member: { type: null, lambdaY: null, lambdaZ: null },
  };
}

export type Project = {
  id: string;
  name: string;
  createdAt: number;
  updatedAt: number;
  exampleId: string | null; // the example this project was copied from, if any
  inputs: Inputs;
  loadCase: LoadCase;
  view: View;
};

export function defaultView(loadCase: LoadCase): View {
  return VIEWS_BY_CASE[loadCase][0];
}

export function newProject(id: string, name: string, now: number, inputs: Inputs = emptyInputs(), exampleId: string | null = null): Project {
  return { id, name, createdAt: now, updatedAt: now, exampleId, inputs, loadCase: "tension", view: "stress" };
}

export function isLoadCase(value: string | undefined): value is LoadCase {
  return LOAD_CASES.includes(value as LoadCase);
}

export function isView(value: string | undefined): value is View {
  return value === "stress" || value === "3d" || value === "material" || value === "slenderness" || value === "interaction";
}

/** The summary keys that belong to each load case (bending has one per axis, or one for a tube). */
export const SUMMARY_KEYS: Record<LoadCase, string[]> = {
  tension: ["tension"],
  compression: ["compression"],
  bending: ["bending", "bending-major", "bending-minor"],
  combined: ["combined"],
};
