import type {
  CombinedAxisRequest,
  CombinedRequest,
  DeformationRequest,
  SectionType,
} from "../api/types";
import { defaultBendingForm, KN_TO_N, KNM_TO_NMM, needsMcRd, withBendingStress, type BendingFormState } from "./bending";
import {
  CIRCULAR,
  customPropertiesRequest,
  deformationRequest,
  missingDeformationItems,
  type DeformationFormState,
} from "./geometry";
import { uniqueItems, type MissingItem } from "./inputs";
import { plateRoles } from "./sectionTemplates";
import type { TensionFormState } from "./tension";

/**
 * The combined load case (B.6.4): the design actions, and per loaded axis the bending resistance inputs of
 * the bending stress pattern. Forces are typed in kN and moments in kN m. Nothing is pre-filled.
 */
export type CombinedFormState = {
  nEd: number | null; // kN, compression positive
  myEd: number | null; // kN m, the magnitude; 0 for none
  mzEd: number | null;
  mEd: number | null; // kN m, circular hollow section only
  tubeMoment: "resultant" | "single"; // CHS: M_y,Ed and M_z,Ed (combined as the resultant) or the one M_Ed of B.6.4.3
  y: BendingFormState; // the bending inputs about y-y (I-section: major; RHS: parallel to b)
  z: BendingFormState; // about z-z
  tube: BendingFormState; // circular hollow section: the same about every axis
  rhsB: number | null; // taken from a template or detected section when empty
  rhsH: number | null;
  rhsT: number | null;
  iB: number | null;
  iTf: number | null;
};

export const defaultCombinedForm: CombinedFormState = {
  nEd: null,
  myEd: null,
  mzEd: null,
  mEd: null,
  tubeMoment: "resultant",
  y: structuredClone(defaultBendingForm),
  z: structuredClone(defaultBendingForm),
  tube: structuredClone(defaultBendingForm),
  rhsB: null,
  rhsH: null,
  rhsT: null,
  iB: null,
  iTf: null,
};

/** B.6.4.1 to B.6.4.3: the shapes the combined rules are built for. */
export const COMBINED_SHAPES: SectionType[] = ["rectangular hollow section", "I-section", "circular hollow section"];

const IBEAM: SectionType = "I-section";

/** Which axes carry a moment. An empty moment is not zero: the user types 0 for none. */
function loadedAxes(form: CombinedFormState, shape: SectionType | null): { y: boolean; z: boolean; tube: boolean } {
  if (shape === CIRCULAR) {
    const moment =
      form.tubeMoment === "single" ? form.mEd : form.myEd === null || form.mzEd === null ? null : Math.hypot(form.myEd, form.mzEd);
    return { y: false, z: false, tube: moment !== null && moment !== 0 };
  }
  return { y: (form.myEd ?? 0) !== 0, z: (form.mzEd ?? 0) !== 0, tube: false };
}

export function axisItems(prefix: string, axisName: string, form: BendingFormState, deformation: DeformationFormState): MissingItem[] {
  const own = (label: string, field: string): MissingItem => ({ label: `${label} about ${axisName}`, group: "bending", field: prefix + field });
  const missing: MissingItem[] = [];
  if (form.wEl === null) missing.push(own("W_el", "wEl"));
  if (form.wPl === null) missing.push(own("W_pl", "wPl"));
  if (form.lambdaLT === null) missing.push(own("λ_LT", "lambdaLT"));
  if (deformation.kind === "template") {
    for (const plate of plateRoles(deformation.shape, deformation.fabrication)) {
      if (form.kSigma[plate.role] === null) missing.push(own(`k_σ of the ${plate.name.toLowerCase()} in bending`, `kSigmaB-${plate.role}`));
    }
  }
  if (deformation.kind === "plates") {
    for (const row of deformation.plates) {
      if ((form.plateKSigma[row.id] ?? null) === null) missing.push(own(`k_σ of ${row.label || "the plate"} in bending`, `plate-${row.id}-kSigmaB`));
    }
  }
  if (deformation.kind === "sigma_cr" && form.sigmaCr === null) missing.push(own("σ_cr,cs in bending", "sigmaCrBending"));
  return missing;
}

export function missingCombinedItems(
  deformation: DeformationFormState,
  form: CombinedFormState,
  section: TensionFormState,
): MissingItem[] {
  const shape = deformation.shape;
  const own = (label: string, field: string): MissingItem => ({ label, group: "bending", field });
  const missing: MissingItem[] = [...missingDeformationItems(deformation, true)];
  if (shape !== null && !COMBINED_SHAPES.includes(shape)) {
    missing.push({ label: "a section type with a combined rule (RHS, I-section or CHS)", group: "section", field: "sectionType" });
  }
  if (section.area === null) missing.push({ label: "the area A", group: "section", field: "area" });
  if (section.gammaM0 === null) missing.push({ label: "γM0", group: "section", field: "gammaM0" });
  if (form.nEd === null) missing.push(own("N_Ed", "nEd"));
  if (shape === CIRCULAR) {
    if (form.tubeMoment === "single") {
      if (form.mEd === null) missing.push(own("M_Ed", "mEd"));
    } else {
      if (form.myEd === null) missing.push(own("M_y,Ed", "myEd"));
      if (form.mzEd === null) missing.push(own("M_z,Ed", "mzEd"));
    }
  } else {
    if (form.myEd === null) missing.push(own("M_y,Ed", "myEd"));
    if (form.mzEd === null) missing.push(own("M_z,Ed", "mzEd"));
  }
  const loaded = loadedAxes(form, shape);
  if (loaded.y) missing.push(...axisItems("cy-", "y-y", form.y, deformation));
  if (loaded.z) missing.push(...axisItems("cz-", "z-z", form.z, deformation));
  if (loaded.tube) missing.push(...axisItems("ct-", "the tube", form.tube, deformation));
  return uniqueItems(missing);
}

function axisRequest(
  material: DeformationRequest["material"],
  deformation: DeformationFormState,
  form: BendingFormState,
): CombinedAxisRequest | null {
  const geometry = deformationRequest(material, withBendingStress(deformation, form));
  if (geometry === null || form.wEl === null || form.wPl === null || form.lambdaLT === null) return null;
  return {
    geometry: geometry.geometry,
    w_el: form.wEl,
    w_pl: form.wPl,
    lambda_lt: form.lambdaLT,
    ...(needsMcRd(form.lambdaLT) && form.mCRd !== null ? { m_c_rd: form.mCRd * KNM_TO_NMM } : {}),
  };
}

/** The API request, or null while something is missing. */
export function combinedRequest(
  material: DeformationRequest["material"],
  deformation: DeformationFormState,
  form: CombinedFormState,
  section: TensionFormState,
): CombinedRequest | null {
  const shape = deformation.shape;
  if (shape === null || missingCombinedItems(deformation, form, section).length > 0) return null;
  const compression = deformationRequest(material, deformation);
  if (compression === null || section.area === null || section.gammaM0 === null || form.nEd === null) return null;
  const custom = customPropertiesRequest(deformation);
  const loaded = loadedAxes(form, shape);
  const body: CombinedRequest = {
    material,
    section_type: shape,
    geometry: compression.geometry,
    omega: compression.omega,
    poisson_ratio: compression.poisson_ratio,
    area: section.area,
    gamma_m0: section.gammaM0,
    n_ed: form.nEd * KN_TO_N,
  };
  if (shape === CIRCULAR && form.tubeMoment === "single") body.m_ed = (form.mEd ?? 0) * KNM_TO_NMM;
  else {
    body.m_y_ed = (form.myEd ?? 0) * KNM_TO_NMM;
    body.m_z_ed = (form.mzEd ?? 0) * KNM_TO_NMM;
  }
  if (loaded.y) {
    const axis = axisRequest(material, deformation, form.y);
    if (axis === null) return null;
    body.bending_y = axis;
  }
  if (loaded.z) {
    const axis = axisRequest(material, deformation, form.z);
    if (axis === null) return null;
    body.bending_z = axis;
  }
  if (loaded.tube) {
    const axis = axisRequest(material, deformation, form.tube);
    if (axis === null) return null;
    body.bending = axis;
  }
  if (form.rhsB !== null) body.rhs_b = form.rhsB;
  if (form.rhsH !== null) body.rhs_h = form.rhsH;
  if (form.rhsT !== null) body.rhs_t = form.rhsT;
  if (form.iB !== null) body.i_b = form.iB;
  if (form.iTf !== null) body.i_t_f = form.iTf;
  if (custom) body.custom_section = custom;
  return body;
}

export const isIBeam = (shape: SectionType | null) => shape === IBEAM;
