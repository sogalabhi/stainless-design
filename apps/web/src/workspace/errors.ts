import type { ApiError } from "../api/client";
import type { LoadCase } from "./model";

/** API field names (the last segment of the path of a 422) and the input keys they belong to. */
const FIELD_KEYS: Record<string, string> = {
  area: "area",
  gamma_m0: "gammaM0",
  omega: "omega",
  poisson_ratio: "nu",
  elastic_modulus: "E",
  fy: "fy",
  fu: "fu",
  family: "family",
  designation: "grade",
  w_el: "wEl",
  w_pl: "wPl",
  lambda_lt: "lambdaLT",
  m_c_rd: "mCRd",
  n_ed: "nEd",
  m_y_ed: "myEd",
  m_z_ed: "mzEd",
  m_ed: "mEd",
  rhs_b: "rhsB",
  rhs_h: "rhsH",
  rhs_t: "rhsT",
  i_b: "iB",
  i_t_f: "iTf",
  sigma_cr_cs: "sigmaCr",
  depth: "naDepth",
  elastic_axis: "elasticAxis",
  plastic_axis: "plasticAxis",
  method: "designAxisMethod",
  axis: "axis",
  h: "h",
  b: "b",
  t: "t",
  d: "d",
  r: "r",
  s: "s",
  t_w: "tw",
  t_f: "tf",
  c_stem: "cStem",
  r_o: "rO",
  fabrication: "fabrication",
  thickness: "coldThickness",
  elongation_after_fracture: "elongation",
  corner_radius: "bendRadius",
  corners: "corners",
  member_lambda_major: "lambdaMember",
  member_lambda_minor: "lambdaMember",
};

/** How a domain error names an input it wants ("please give r", "please give ν"): the same keys. */
const NAMED: Record<string, string> = {
  r: "r",
  s: "s",
  h: "h",
  b: "b",
  t: "t",
  d: "d",
  "t_w": "tw",
  "t_f": "tf",
  "c_stem": "cStem",
  a: "area",
  area: "area",
  ω: "omega",
  ν: "nu",
  "γ_m0": "gammaM0",
  "γm0": "gammaM0",
  "w_el": "wEl",
  "w_pl": "wPl",
  "λ_lt": "lambdaLT",
  "m_c,rd": "mCRd",
  "m_c_rd": "mCRd",
  "n_ed": "nEd",
  "σ_cr,cs": "sigmaCr",
  "n_c": "corners",
};

/** The prefix of the keys of the combined case's per-axis fields. */
const AXIS_PREFIX: Record<string, string> = { bending_y: "cy-", bending_z: "cz-", bending: "ct-" };

export type FieldErrors = Record<string, string>;

/**
 * Where an error from the engine belongs. A FastAPI 422 names the field in its path; a domain error (a 422 with
 * `error_type`) sometimes says "please give X". What cannot be placed on a field comes back as `general`, shown
 * at the head of the load case's step.
 */
export function placeError(error: ApiError, loadCase: LoadCase): { fields: FieldErrors; general: string | null } {
  const fields: FieldErrors = {};
  for (const { path, message } of error.fields) {
    const last = path[path.length - 1];
    const key = FIELD_KEYS[last];
    if (!key) continue;
    const axis = path.find((part) => part in AXIS_PREFIX);
    const prefix = loadCase === "combined" && axis ? AXIS_PREFIX[axis] : "";
    const field = prefix && !/^(nEd|myEd|mzEd|mEd)$/.test(key) ? prefix + key : key;
    fields[field] = message === "Field required" ? "Required" : message;
  }
  if (Object.keys(fields).length > 0) return { fields, general: null };
  const asked = /please give\s+(?:the\s+)?([^\s.;,:]+(?:,[a-z]+)?)/i.exec(error.message);
  if (asked) {
    const key = NAMED[asked[1].toLowerCase()] ?? NAMED[asked[1]];
    if (key) return { fields: { [key]: error.message }, general: null };
  }
  return { fields: {}, general: error.message };
}
