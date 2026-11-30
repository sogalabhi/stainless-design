import type { BendingAxisKey, BendingRequest, DeformationRequest, DesignAxisMethodKey, SectionType } from "../api/types";
import {
  CIRCULAR,
  deformationRequest,
  missingDeformationItems,
  type DeformationFormState,
  customPropertiesRequest,
} from "./geometry";
import type { MissingItem } from "./inputs";
import { plateRoles, type PlateRoleKey } from "./sectionTemplates";
import type { TensionFormState } from "./tension";

/**
 * The Bending group of the dock (B.6.3.1(1), B.6.3.2). Every value outside Annex B starts empty:
 * W_el and W_pl about the chosen axis, λ_LT, and the plate buckling factors of the *bending* stress
 * pattern. Those k_σ are separate from the compression ones (a web in pure bending is held back less
 * than one in uniform compression), so the compression fields stay as they are.
 */
/** Sagging: compression at the top, +M. Hogging: compression at the bottom, -M (see Help, Sign convention). */
export type BendingDirection = "sagging" | "hogging";

/** Moments are typed in kN m and sent in N mm; forces in kN and N. The only conversions in the browser. */
export const KNM_TO_NMM = 1e6;
export const KN_TO_N = 1e3;

/** B.6.3.3: the depth, the elastic and plastic neutral axes of a section that bends about an axis that is not a mirror line. */
export type NeutralAxisForm = {
  depth: number | null; // mm
  elasticAxis: number | null; // mm from the extreme tension fibre
  plasticAxis: number | null; // mm, for the midway method
  method: DesignAxisMethodKey | null;
};

export type BendingFormState = {
  direction: BendingDirection; // a drawing and sign choice, not an engineering value: Annex B gives magnitudes
  axis: BendingAxisKey | null; // y-y is major, z-z is minor; a circular hollow section needs no choice
  wEl: number | null; // mm3, about the axis of bending
  wPl: number | null; // mm3
  lambdaLT: number | null;
  kSigma: Record<PlateRoleKey, number | null>; // one per plate role (section template route)
  plateKSigma: Record<number, number | null>; // one per plate of the manual route, by row id
  sigmaCr: number | null; // a typed σ_cr,cs for bending (typed-stress route)
  mCRd: number | null; // kN m, M_c,Rd of 8.2.4: asked only for 0.2 < λ_LT <= 0.4; left empty the engine computes it for a template
  neutral: NeutralAxisForm; // B.6.3.3 inputs, asked only where the axis is not a mirror line
  symmetric: boolean | null; // null: as detected or by the shape; false sends the section through B.6.3.3
};

export const defaultBendingForm: BendingFormState = {
  direction: "sagging",
  axis: null,
  wEl: null,
  wPl: null,
  lambdaLT: null,
  kSigma: { web: null, flange: null, stem: null, leg: null },
  plateKSigma: {},
  sigmaCr: null,
  mCRd: null,
  neutral: { depth: null, elasticAxis: null, plasticAxis: null, method: null },
  symmetric: null,
};

/** B.6.3.1(2): between these slenderness values the interpolation of B.18 applies, so M_c,Rd is asked for. */
export function needsMcRd(lambdaLT: number | null): boolean {
  return lambdaLT !== null && lambdaLT > 0.2 && lambdaLT <= 0.4;
}

/** A circular hollow section bends alike about every axis (Table B.2: any), so it is asked no axis. */
export function asksForAxis(sectionType: SectionType | null): boolean {
  return sectionType !== null && sectionType !== CIRCULAR;
}

/**
 * The B.5 form of the section in bending: the same section, but with the bending k_σ (or the typed
 * bending σ_cr,cs) in place of the compression ones. Everything else is shared.
 */
export function withBendingStress(
  deformation: DeformationFormState,
  bending: BendingFormState,
): DeformationFormState {
  return {
    ...deformation,
    kSigma: bending.kSigma,
    sigmaCr: bending.sigmaCr,
    plates: deformation.plates.map((row) => ({ ...row, kSigma: bending.plateKSigma[row.id] ?? null })),
  };
}

export function missingNeutralAxisItems(neutral: NeutralAxisForm, prefix = ""): MissingItem[] {
  const own = (label: string, field: string): MissingItem => ({ label, group: "bending", field: prefix + field });
  const missing: MissingItem[] = [];
  if (neutral.depth === null) missing.push(own("the depth of the section", "naDepth"));
  if (neutral.elasticAxis === null) missing.push(own("the elastic neutral axis", "elasticAxis"));
  if (neutral.method === null) missing.push(own("the design-axis method", "designAxisMethod"));
  if (neutral.method === "midway" && neutral.plasticAxis === null) missing.push(own("the plastic neutral axis", "plasticAxis"));
  return missing;
}

/** What the Bending tab still waits for: the shared B.5 inputs, γM0, and the bending inputs. */
export function missingBendingItems(
  sectionType: SectionType | null,
  deformation: DeformationFormState,
  bending: BendingFormState,
  section: TensionFormState,
  needsNeutralAxis = false,
): MissingItem[] {
  const own = (label: string, field: string): MissingItem => ({ label, group: "bending", field });
  const missing: MissingItem[] = missingDeformationItems(deformation, false);
  if (section.gammaM0 === null) missing.push({ label: "γM0", group: "section", field: "gammaM0" });
  if (asksForAxis(sectionType) && bending.axis === null) missing.push(own("the axis of bending", "axis"));
  if (bending.wEl === null) missing.push(own("W_el", "wEl"));
  if (bending.wPl === null) missing.push(own("W_pl", "wPl"));
  if (bending.lambdaLT === null) missing.push(own("λ_LT", "lambdaLT"));
  if (deformation.kind === "template") {
    for (const plate of plateRoles(deformation.shape, deformation.fabrication)) {
      if (bending.kSigma[plate.role] === null) {
        missing.push(own(`k_σ of the ${plate.name.toLowerCase()} in bending`, `kSigmaB-${plate.role}`));
      }
    }
  }
  if (deformation.kind === "plates") {
    for (const row of deformation.plates) {
      if ((bending.plateKSigma[row.id] ?? null) === null) {
        missing.push(own(`k_σ of ${row.label || "the plate"} in bending`, `plate-${row.id}-kSigmaB`));
      }
    }
  }
  if (deformation.kind === "sigma_cr" && bending.sigmaCr === null) {
    missing.push(own("σ_cr,cs in bending", "sigmaCrBending"));
  }
  if (needsNeutralAxis) missing.push(...missingNeutralAxisItems(bending.neutral));
  return missing;
}

/** The API request, or null while something is still missing. */
export function bendingRequest(
  material: DeformationRequest["material"],
  sectionType: SectionType | null,
  deformation: DeformationFormState,
  bending: BendingFormState,
  section: TensionFormState,
  needsNeutralAxis = false,
): BendingRequest | null {
  if (sectionType === null || missingBendingItems(sectionType, deformation, bending, section, needsNeutralAxis).length > 0) {
    return null;
  }
  const geometry = deformationRequest(material, withBendingStress(deformation, bending));
  const customSection = customPropertiesRequest(deformation);
  if (geometry === null || bending.wEl === null || bending.wPl === null) return null;
  if (bending.lambdaLT === null || section.gammaM0 === null) return null;
  return {
    material,
    section_type: sectionType,
    axis: asksForAxis(sectionType) ? bending.axis : null,
    geometry: geometry.geometry,
    omega: geometry.omega,
    poisson_ratio: geometry.poisson_ratio,
    w_el: bending.wEl,
    w_pl: bending.wPl,
    gamma_m0: section.gammaM0,
    lambda_lt: bending.lambdaLT,
    // the nodes and links, and the direction, only draw the stress through the depth and the forces
    // (the neutral axis of an unsymmetric section); the resistance does not use them
    ...(customSection ? { custom_section: customSection } : {}),
    ...(bending.direction === "hogging" ? { hogging: true } : {}),
    ...(needsMcRd(bending.lambdaLT) && bending.mCRd !== null ? { m_c_rd: bending.mCRd * KNM_TO_NMM } : {}),
    ...(needsNeutralAxis && bending.neutral.method !== null
      ? {
          neutral_axis: {
            depth: bending.neutral.depth ?? 0,
            elastic_axis: bending.neutral.elasticAxis ?? 0,
            method: bending.neutral.method,
            ...(bending.neutral.method === "midway" ? { plastic_axis: bending.neutral.plasticAxis } : {}),
          },
        }
      : {}),
    ...(bending.symmetric === false ? { symmetric_about_axis: false } : {}),
  };
}
