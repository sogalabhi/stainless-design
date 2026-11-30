import type { ColdFormedInput, ColdFormedProductKey, GradeOut, MaterialInput, StainlessFamily } from "../api/types";
import type { MissingItem } from "./inputs";

export const CUSTOM = "custom";

/**
 * 5.1.2.3: f_ya and f_ua computed by the engine from the product and its dimensions, all typed. Elongation is typed
 * in percent (the product standards print it so) and sent as a fraction.
 */
export type ColdFormedForm = {
  product: ColdFormedProductKey | null;
  thickness: number | null; // t, mm
  elongationPercent: number | null;
  radius: number | null; // internal bend radius r, mm
  radiusAs2t: boolean; // Table 5.3: take r = 2 t, an explicit choice
  corners: number | null; // n_c of a press braked section
  area: number | null; // A, mm2 (press braked, RHS)
  b: number | null; // RHS outer width
  h: number | null; // RHS outer depth
  d: number | null; // CHS outer diameter
};

export const emptyColdFormed: ColdFormedForm = {
  product: null,
  thickness: null,
  elongationPercent: null,
  radius: null,
  radiusAs2t: false,
  corners: null,
  area: null,
  b: null,
  h: null,
  d: null,
};

/** Every number starts empty. Table 5.1 only fills f_y, f_u and the family when a grade is picked. */
export type MaterialFormState = {
  designation: string; // a Table 5.1 designation, or CUSTOM
  family: StainlessFamily | null;
  fy: number | null;
  fu: number | null;
  elasticModulus: number | null;
  enhanced: boolean;
  coldFormed: ColdFormedForm | null; // non-null: f_ya and f_ua are computed from 5.1.2.3 (not together with `enhanced`)
};

export const defaultMaterialForm: MaterialFormState = {
  designation: CUSTOM,
  family: null,
  fy: null,
  fu: null,
  elasticModulus: null,
  enhanced: false,
  coldFormed: null,
};

/** The cold-formed inputs still empty, by product (the API schema names which product needs which). */
export function missingColdFormedItems(cf: ColdFormedForm): MissingItem[] {
  const item = (label: string, field: string): MissingItem => ({ label, group: "material", field });
  const missing: MissingItem[] = [];
  if (cf.product === null) return [item("the product", "coldProduct")];
  if (cf.thickness === null) missing.push(item("t", "coldThickness"));
  if (cf.elongationPercent === null) missing.push(item("the elongation after fracture", "elongation"));
  if (cf.product !== "chs" && cf.area === null) missing.push(item("A of the cold-formed section", "coldArea"));
  if (cf.product !== "chs" && cf.radius === null && !cf.radiusAs2t) missing.push(item("r (or take r = 2t)", "bendRadius"));
  if (cf.product === "press_braked" && cf.corners === null) missing.push(item("n_c", "corners"));
  if (cf.product === "rhs" && cf.b === null) missing.push(item("b of the RHS", "coldB"));
  if (cf.product === "rhs" && cf.h === null) missing.push(item("h of the RHS", "coldH"));
  if (cf.product === "chs" && cf.d === null) missing.push(item("d of the CHS", "coldD"));
  return missing;
}

/** What the user still has to give before the material can be calculated. */
export function missingMaterialItems(form: MaterialFormState): MissingItem[] {
  const missing: MissingItem[] = [];
  if (form.coldFormed) missing.push(...missingColdFormedItems(form.coldFormed));
  // a Table 5.1 grade gives f_y, f_u and the family itself (the engine reads the table); only a custom material is typed
  if (form.designation === CUSTOM) {
    if (form.fy === null) missing.push({ label: "f_y", group: "material", field: "fy" });
    if (form.fu === null) missing.push({ label: "f_u", group: "material", field: "fu" });
  }
  if (form.elasticModulus === null) missing.push({ label: "E", group: "material", field: "E" });
  if (form.designation === CUSTOM && form.family === null) missing.push({ label: "the family", group: "material", field: "family" });
  return missing;
}

export function missingMaterial(form: MaterialFormState): string[] {
  return missingMaterialItems(form).map((item) => item.label);
}

export function coldFormedInput(cf: ColdFormedForm): ColdFormedInput | null {
  if (missingColdFormedItems(cf).length > 0 || cf.product === null || cf.thickness === null) return null;
  const input: ColdFormedInput = {
    product: cf.product,
    thickness: cf.thickness,
    elongation_after_fracture: cf.elongationPercent === null ? null : cf.elongationPercent / 100,
  };
  if (cf.product !== "chs") {
    input.area = cf.area;
    if (cf.radiusAs2t) input.bend_radius_as_2t = true;
    else input.corner_radius = cf.radius;
  }
  if (cf.product === "press_braked") input.corners = cf.corners;
  if (cf.product === "rhs") {
    input.b = cf.b;
    input.h = cf.h;
  }
  if (cf.product === "chs") input.d = cf.d;
  return input;
}

export function materialInput(form: MaterialFormState): MaterialInput | null {
  if (form.elasticModulus === null) return null;
  const cold = form.coldFormed ? coldFormedInput(form.coldFormed) : null;
  if (form.coldFormed && cold === null) return null;
  if (form.designation !== CUSTOM) {
    return { designation: form.designation, elastic_modulus: form.elasticModulus, ...(cold ? { cold_formed: cold } : {}) };
  }
  if (form.family === null || form.fy === null || form.fu === null) return null;
  return {
    family: form.family,
    fy: form.fy,
    fu: form.fu,
    elastic_modulus: form.elasticModulus,
    enhanced: cold ? false : form.enhanced,
    ...(cold ? { cold_formed: cold } : {}),
  };
}

// Several Table 5.1 grades share the same f_y and f_u (they behave identically in CSM).
// When typed values match more than one, show the most common one.
const PREFERRED = ["1.4307", "1.4404", "1.4462", "1.4003"];

function choose(candidates: GradeOut[], current: string, preferred?: (grade: GradeOut) => boolean) {
  const keep = candidates.find((grade) => grade.designation === current);
  if (keep) return keep;
  const narrowed = preferred ? candidates.filter(preferred) : [];
  const pool = narrowed.length > 0 ? narrowed : candidates;
  for (const designation of PREFERRED) {
    const match = pool.find((grade) => grade.designation === designation);
    if (match) return match;
  }
  return pool[0];
}

function fromGrade(grade: GradeOut, form: MaterialFormState): MaterialFormState {
  return { ...form, designation: grade.designation, family: grade.family, fy: grade.fy, fu: grade.fu };
}

/** Pick a grade: its f_y, f_u and family fill in. Picking Custom keeps the current numbers. */
export function selectGrade(grades: GradeOut[], designation: string, form: MaterialFormState) {
  const grade = grades.find((item) => item.designation === designation);
  return grade ? fromGrade(grade, form) : { ...form, designation: CUSTOM };
}

/** Type f_y: if Table 5.1 has a grade with that f_y, the grade and f_u follow; else Custom. */
export function withFy(
  grades: GradeOut[],
  fy: number | null,
  form: MaterialFormState,
): MaterialFormState {
  const candidates = fy === null ? [] : grades.filter((grade) => grade.fy === fy);
  if (candidates.length === 0) return { ...form, designation: CUSTOM, fy };
  return fromGrade(choose(candidates, form.designation, (g) => g.fu === form.fu), form);
}

/** Type f_u: the same, the other way round. */
export function withFu(
  grades: GradeOut[],
  fu: number | null,
  form: MaterialFormState,
): MaterialFormState {
  const candidates = fu === null ? [] : grades.filter((grade) => grade.fu === fu);
  if (candidates.length === 0) return { ...form, designation: CUSTOM, fu };
  return fromGrade(choose(candidates, form.designation, (g) => g.fy === form.fy), form);
}

/** Other grades with exactly the same f_y, f_u and family as the chosen one. */
export function equivalentGrades(grades: GradeOut[], form: MaterialFormState): string[] {
  if (form.designation === CUSTOM) return [];
  return grades
    .filter(
      (grade) =>
        grade.designation !== form.designation &&
        grade.fy === form.fy &&
        grade.fu === form.fu &&
        grade.family === form.family,
    )
    .map((grade) => grade.designation);
}
