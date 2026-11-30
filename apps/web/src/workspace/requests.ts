import type {
  BendingRequest,
  CombinedRequest,
  CompressionRequest,
  SummaryRequest,
  TensionRequest,
} from "../api/types";
import { bendingRequest, missingBendingItems, asksForAxis } from "../lib/bending";
import { combinedRequest, missingCombinedItems } from "../lib/combined";
import { compressionRequest } from "../lib/compression";
import { customPropertiesRequest, missingDeformationItems } from "../lib/geometry";
import type { MissingItem } from "../lib/inputs";
import { materialInput, missingMaterialItems } from "../lib/material";
import { symmetricAboutAxis } from "../lib/sectionTemplates";
import type { Inputs, LoadCase } from "./model";

export type StepKey = "material" | "section" | "case" | "factors" | "member";

/** What the last answer of the engine told about the section, so that fields it needs can appear. */
export type EngineHints = { neutralAxis: boolean };
export const noHints: EngineHints = { neutralAxis: false };

/** B.6.3.3 inputs are asked where the template is not symmetric about the axis, where the user says so, or where the engine said so. */
export function needsNeutralAxis(inputs: Inputs, hints: EngineHints = noHints): boolean {
  const { deformation, bending } = inputs;
  if (bending.symmetric === false) return true;
  if (!deformation.custom && deformation.kind === "template" && symmetricAboutAxis(deformation.shape, bending.axis) === false) return true;
  return hints.neutralAxis && bending.symmetric !== true;
}

function stepOf(item: MissingItem): StepKey {
  if (item.field === "gammaM0" || item.field === "omega" || item.field === "nu") return "factors";
  if (item.field === "area") return "case";
  if (item.group === "material") return "material";
  if (item.group === "section") return "section";
  return "case";
}

function allMissing(inputs: Inputs, loadCase: LoadCase, hints: EngineHints): MissingItem[] {
  const { deformation, tension, bending, combined } = inputs;
  const material = missingMaterialItems(inputs.material);
  const shape = deformation.shape;
  switch (loadCase) {
    case "tension": {
      const items: MissingItem[] = [];
      if (tension.area === null) items.push({ label: "the area A", group: "section", field: "area" });
      if (tension.gammaM0 === null) items.push({ label: "γM0", group: "section", field: "gammaM0" });
      return [...material, ...items];
    }
    case "compression": {
      const items = missingDeformationItems(deformation, true);
      if (tension.area === null) items.push({ label: "the area A", group: "section", field: "area" });
      if (tension.gammaM0 === null) items.push({ label: "γM0", group: "section", field: "gammaM0" });
      return [...material, ...items];
    }
    case "bending":
      return [...material, ...missingBendingItems(shape, deformation, bending, tension, needsNeutralAxis(inputs, hints))];
    case "combined":
      return [...material, ...missingCombinedItems(deformation, combined, tension)];
  }
}

/** What is still missing, by step. Computed from the inputs only: no engine value is involved. */
export function missingBySection(inputs: Inputs, loadCase: LoadCase, hints: EngineHints = noHints): Record<StepKey, MissingItem[]> {
  const out: Record<StepKey, MissingItem[]> = { material: [], section: [], case: [], factors: [], member: [] };
  const seen = new Set<string>();
  for (const item of allMissing(inputs, loadCase, hints)) {
    const key = `${item.group}/${item.field}`;
    if (seen.has(key)) continue;
    seen.add(key);
    out[stepOf(item)].push(item);
  }
  return out;
}

export function missingCount(inputs: Inputs, loadCase: LoadCase, hints: EngineHints = noHints): number {
  const m = missingBySection(inputs, loadCase, hints);
  return m.material.length + m.section.length + m.case.length + m.factors.length;
}

type Built =
  | { loadCase: "tension"; body: TensionRequest }
  | { loadCase: "compression"; body: CompressionRequest }
  | { loadCase: "bending"; body: BendingRequest }
  | { loadCase: "combined"; body: CombinedRequest };

/** The request of one load case from the inputs, or null while something is missing. */
export function buildRequest(inputs: Inputs, loadCase: LoadCase, hints: EngineHints = noHints): Built | null {
  const material = materialInput(inputs.material);
  if (material === null) return null;
  const { deformation, tension, bending, combined } = inputs;
  switch (loadCase) {
    case "tension":
      if (tension.area === null || tension.gammaM0 === null) return null;
      return {
        loadCase,
        body: {
          material,
          graph_view: "schematic",
          tension: { area: tension.area, section_type: deformation.shape, has_holes: tension.hasHoles, gamma_m0: tension.gammaM0 },
        },
      };
    case "compression": {
      const body = compressionRequest(material, deformation, tension, "schematic");
      if (body === null) return null;
      const custom = customPropertiesRequest(deformation);
      return { loadCase, body: custom ? { ...body, custom_section: custom } : body };
    }
    case "bending": {
      const body = bendingRequest(material, deformation.shape, deformation, bending, tension, needsNeutralAxis(inputs, hints));
      return body === null ? null : { loadCase, body };
    }
    case "combined": {
      const body = combinedRequest(material, deformation, combined, tension);
      return body === null ? null : { loadCase, body };
    }
  }
}

/** The summary request: whatever load cases are complete, the member scope inputs, and the material. */
export function buildSummary(inputs: Inputs, hints: EngineHints = noHints): SummaryRequest | null {
  const material = materialInput(inputs.material);
  if (material === null) return null;
  const body: SummaryRequest = { material, bending: [] };
  const tension = buildRequest(inputs, "tension", hints);
  if (tension?.loadCase === "tension") body.tension = tension.body.tension;
  const compression = buildRequest(inputs, "compression", hints);
  if (compression?.loadCase === "compression") {
    const { material: _m, graph_view: _g, ...rest } = compression.body;
    body.compression = rest;
  }
  const bending = buildRequest(inputs, "bending", hints);
  if (bending?.loadCase === "bending") {
    const { material: _m, ...rest } = bending.body;
    body.bending = [rest];
  }
  const combined = buildRequest(inputs, "combined", hints);
  if (combined?.loadCase === "combined") {
    const { material: _m, ...rest } = combined.body;
    body.combined = rest;
  }
  const { member } = inputs;
  if (member.type !== null) body.member_type = member.type;
  if (member.lambdaY !== null) body.member_lambda_major = member.lambdaY;
  if (member.lambdaZ !== null) body.member_lambda_minor = member.lambdaZ;
  return body;
}

export { asksForAxis };
