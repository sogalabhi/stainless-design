import type { Inputs } from "../workspace/model";
import { emptyInputs } from "../workspace/model";
import { platesFromLinks, withSectionType } from "../lib/geometry";
import type { Fabrication } from "../lib/sectionTemplates";
import type { SectionType } from "../api/types";
import type { BendingFormState } from "../lib/bending";
import type { CombinedFormState } from "../lib/combined";

/**
 * Read-only project templates. Nothing here is a default: a new project starts empty, and an example only
 * fills the fields listed, each with where it comes from. Opening an example copies it into a project of the
 * user's own, so this file never changes. The grade is a designation: f_y and f_u come from Table 5.1 through
 * the API, so they are not typed here. Values the sources do not give are left empty on purpose.
 */
export type ExampleField = { label: string; source: string; apply: (inputs: Inputs) => Inputs };
export type Example = { id: string; name: string; shows: string; fields: ExampleField[] };

const SRC_E = "EN 1993-1-4, 5.1.5";
const SRC_G = "EN 1993-1-4, 8.1 NOTE (a National Annex may give another value)";
const SRC_OMEGA = "EN 1993-1-4, 7.4.3.5(3) NOTE (15 unless the National Annex gives a different value)";
const SRC_NU = "EN 1993-1-4, 5.1.5";

const grade = (designation: string): ExampleField => ({
  label: `Grade ${designation}`,
  source: "EN 1993-1-4, Table 5.1 (f_y, f_u and the family are read from it)",
  apply: (i) => ({ ...i, material: { ...i.material, designation } }),
});
const modulus: ExampleField = {
  label: "E = 200 000 N/mm²",
  source: SRC_E,
  apply: (i) => ({ ...i, material: { ...i.material, elasticModulus: 200000 } }),
};
const gamma: ExampleField = {
  label: "γ_M0 = 1.10",
  source: SRC_G,
  apply: (i) => ({ ...i, tension: { ...i.tension, gammaM0: 1.1 } }),
};
const omega: ExampleField = {
  label: "Ω = 15",
  source: SRC_OMEGA,
  apply: (i) => ({ ...i, deformation: { ...i.deformation, omega: 15 } }),
};
const nu: ExampleField = {
  label: "ν = 0.3",
  source: SRC_NU,
  apply: (i) => ({ ...i, deformation: { ...i.deformation, poissonRatio: 0.3 } }),
};


const SRC_HELPER = "the engine's geometry helper (POST /api/v1/section-properties) for this section, six figures as the Use button copies it; geometry, not a rule of the standard";
const SRC_K_PAPER = "EN 1993-1-5 factors of the paper's worked example (docs/paper/build_paper.py, 5.1): 4.0 web and 0.43 flange outstand in compression, 23.9 web in bending";
const SRC_ACTION = "illustrative action chosen for this example, not from a standard or a test";

const patch = (label: string, source: string, apply: (i: Inputs) => Inputs): ExampleField => ({ label, source, apply });
const area = (a: number, source: string): ExampleField =>
  patch(`A = ${a} mm²`, source, (i) => ({ ...i, tension: { ...i.tension, area: a } }));
const kCompression = (web: number, flange: number, source: string): ExampleField =>
  patch(`Compression: k_σ web ${web}, flange ${flange}`, source, (i) => ({ ...i, deformation: { ...i.deformation, kSigma: { ...i.deformation.kSigma, web, flange } } }));
const bendingOf = (b: BendingFormState, axis: BendingFormState["axis"], wEl: number, wPl: number, lambdaLT: number, kWeb: number | null, kFlange: number | null): BendingFormState => ({
  ...b,
  axis,
  wEl,
  wPl,
  lambdaLT,
  kSigma: { ...b.kSigma, ...(kWeb !== null ? { web: kWeb } : {}), ...(kFlange !== null ? { flange: kFlange } : {}) },
});
const bending = (axis: "major", wEl: number, wPl: number, lambdaLT: number, kWeb: number, kFlange: number, source: string): ExampleField =>
  patch(`Bending about y-y: W_el = ${wEl} mm³, W_pl = ${wPl} mm³, λ_LT = ${lambdaLT}, k_σ web ${kWeb}, flange ${kFlange}`, source, (i) => ({ ...i, bending: bendingOf(i.bending, axis, wEl, wPl, lambdaLT, kWeb, kFlange) }));
const combined = (label: string, source: string, change: (c: CombinedFormState) => CombinedFormState): ExampleField =>
  patch(label, source, (i) => ({ ...i, combined: change(i.combined) }));

function template(
  type: SectionType,
  fabrication: Fabrication | null,
  dims: Partial<Record<"h" | "b" | "tw" | "tf" | "t" | "s" | "r" | "rO" | "d", number>>,
  source: string,
  label: string,
): ExampleField {
  return {
    label,
    source,
    apply: (i) => ({
      ...i,
      deformation: { ...withSectionType({ ...i.deformation, custom: false }, type), fabrication, ...dims },
    }),
  };
}

/** k_σ of the five links of the unequal-flange I, by link number: web, then the four flange outstands. */
const UNEQUAL_K: Record<number, number> = { 1: 4.0, 2: 0.43, 3: 0.43, 4: 0.43, 5: 0.43 };
/** B.6.3.3 positions of the unequal-flange I for sagging, as the Use buttons copy them: depth = fibre distances top + bottom, elastic axis = the bottom (tension) fibre distance. */
const UNEQUAL_NA = { depth: 290, elasticAxis: 114.298, plasticAxis: null, method: "equilibrium" as const };

export const EXAMPLES: Example[] = [
  {
    id: "rolled-i",
    name: "Rolled I 200×100×5.6×8.5, 1.4301",
    shows: "The worked example of the paper: tension, compression and bending of a stocky section.",
    fields: [
      grade("1.4301"),
      modulus,
      gamma,
      omega,
      nu,
      template("I-section", "rolled", { h: 200, b: 100, tw: 5.6, tf: 8.5, r: 12 }, "Section and root radius 12 mm of the worked example (docs/paper/build_paper.py, 5.1; docs/ui-requirements.md, section 9)", "I 200×100×5.6×8.5, rolled, r = 12 mm"),
      area(2848.42, `Section A of the paper, 5.1 (A = 2848 mm²): ${SRC_HELPER}`),
      kCompression(4.0, 0.43, SRC_K_PAPER),
      bending(
        "major",
        194318,
        220640,
        0.15,
        23.9,
        0.43,
        `W_el,y and W_pl,y of the paper, 5.1 (194.3 and 220.6 × 10³ mm³): ${SRC_HELPER}; λ_LT = 0.15 typed in the paper; k_σ as ${SRC_K_PAPER}`,
      ),
      combined(
        "Combined: N_Ed = 200 kN, M_y,Ed = 10 kN·m, M_z,Ed = 1 kN·m; y-y and z-z with λ_LT = 0.1, k_σ web 23.9 and flange 0.43",
        `Actions and λ_LT of combined_i_body in tests/test_api.py (B.6.4.2, B.23); W about z-z: ${SRC_HELPER} (28 473.7 and 44 612.2 mm³; the test types 28 387 and 43 935)`,
        (c) => ({
          ...c,
          nEd: 200,
          myEd: 10,
          mzEd: 1,
          y: bendingOf(c.y, "major", 194318, 220640, 0.1, 23.9, 0.43),
          z: bendingOf(c.z, "minor", 28473.7, 44612.2, 0.1, 23.9, 0.43),
        }),
      ),
    ],
  },
  {
    id: "unequal-i",
    name: "Unequal-flange I, drawn from nodes",
    shows: "Shape detection, and bending about an axis that is not a mirror line (B.6.3.3).",
    fields: [
      grade("1.4301"),
      modulus,
      gamma,
      omega,
      nu,
      {
        label: "Section: 6 nodes, 5 links (web 280 × 6, top flange outstands 47 × 10, bottom flange outstands 97 × 10)",
        source: "Entered as two tables; the length of a link is its flat width; k_σ = 4.0 (web) and 0.43 (outstands) from EN 1993-1-5, uniform compression, outside EN 1993-1-4; example only",
        apply: (i) => {
          const nodes = [
            { uid: 1, id: 1, x: 0, y: 0 },
            { uid: 2, id: 2, x: 0, y: 280 },
            { uid: 3, id: 3, x: -47, y: 280 },
            { uid: 4, id: 4, x: 47, y: 280 },
            { uid: 5, id: 5, x: -97, y: 0 },
            { uid: 6, id: 6, x: 97, y: 0 },
          ];
          const link = (uid: number, label: string, from: number, to: number, thickness: number, kSigma: number) => ({ uid, label, from, to, thickness, kSigma });
          const links = [
            link(1, "web", 1, 2, 6, 4.0),
            link(2, "top flange outstand, left", 2, 3, 10, 0.43),
            link(3, "top flange outstand, right", 2, 4, 10, 0.43),
            link(4, "bottom flange outstand, left", 1, 5, 10, 0.43),
            link(5, "bottom flange outstand, right", 1, 6, 10, 0.43),
          ];
          return {
            ...i,
            deformation: {
              ...withSectionType({ ...i.deformation, custom: true, nodes, links }, "I-section"),
              plates: platesFromLinks(nodes, links),
            },
          };
        },
      },
      {
        label: "A = 4560 mm²",
        source: "Σ link length × thickness of the section above; example only",
        apply: (i) => ({ ...i, tension: { ...i.tension, area: 4560 } }),
      },
      {
        label: "Bending about y-y: W_el = 369 942 mm³, W_pl = 479 133 mm³, λ_LT = 0.15; k_σ of the links as in compression; B.6.3.3: depth 290 mm, elastic neutral axis 114.298 mm, design axis from equilibrium",
        source:
          "W_el (smaller, top fibre) and W_pl computed from the nodes and links with the top flange in compression; λ_LT is outside Annex B (8.3); k_σ of the links 4.0 (web) and 0.43 (outstands), the same as in compression because the stress pattern of an axis that is not a mirror line is not tabulated in EN 1993-1-5 for this shape; example only. B.6.3.3 inputs: the engine's geometry helper for the custom section as the Use buttons copy them (depth = top + bottom fibre distances, elastic axis = bottom fibre distance, sagging); 'not symmetric about y-y' is what the engine's shape detection says for these nodes, set here so the B.6.3.3 fields are asked at once; the method 'equilibrium' is the one of the paper's unequal-flange example (docs/paper/build_paper.py, 4, Figure 5)",
        apply: (i) => ({ ...i, bending: { ...i.bending, axis: "major", wEl: 369942, wPl: 479133, lambdaLT: 0.15, plateKSigma: UNEQUAL_K, neutral: UNEQUAL_NA, symmetric: false } }),
      },
      patch(
        "B.6.4.2: flange b = 94 mm, t_f = 10 mm (the compression flange)",
        "B.6.4.2 does not say which flange of an unequal-flange I-section b and t_f are for, so the engine asks; the compression flange of the sagging case (top, 2 × 47 mm outstands, 10 mm) is taken here, a choice for this example only",
        (i) => ({ ...i, combined: { ...i.combined, iB: 94, iTf: 10 } }),
      ),
      combined(
        "Combined: N_Ed = 150 kN, M_y,Ed = 20 kN·m, M_z,Ed = 0; y-y with the bending values above",
        `${SRC_ACTION}; the bending values are those of the line above`,
        (c) => ({
          ...c,
          nEd: 150,
          myEd: 20,
          mzEd: 0,
          y: { ...c.y, axis: "major", wEl: 369942, wPl: 479133, lambdaLT: 0.15, plateKSigma: UNEQUAL_K, neutral: UNEQUAL_NA },
        }),
      ),
    ],
  },
  {
    id: "welded-i",
    name: "Slender welded I 300×150×4×6",
    shows: "A section that buckles before it yields (B.15).",
    fields: [
      grade("1.4301"),
      modulus,
      gamma,
      omega,
      nu,
      template("I-section", "welded", { h: 300, b: 150, tw: 4, tf: 6, s: 4 }, "Section and weld leg of the second worked example (docs/ui-requirements.md, section 9)", "I 300×150×4×6, welded, weld leg 4 mm"),
      area(2984, SRC_HELPER),
      kCompression(4.0, 0.43, `${SRC_K_PAPER} (same factors as section A; the second example has the same grade and shape)`),
      bending(
        "major",
        316770,
        352109,
        0.15,
        23.9,
        0.43,
        `W_el,y and W_pl,y: ${SRC_HELPER}; λ_LT = 0.15 as in the worked example, example only; k_σ as ${SRC_K_PAPER}`,
      ),
      combined(
        "Combined: N_Ed = 100 kN, M_y,Ed = 20 kN·m, M_z,Ed = 0; y-y with the bending values above and λ_LT = 0.1",
        `${SRC_ACTION}; W and k_σ as in the bending line`,
        (c) => ({ ...c, nEd: 100, myEd: 20, mzEd: 0, y: bendingOf(c.y, "major", 316770, 352109, 0.1, 23.9, 0.43) }),
      ),
    ],
  },
  {
    id: "shs-80",
    name: "SHS 80×80×3.75, SCI Design Example 15",
    shows: "The manual's cold-rolled SHS with enhanced strengths. It prints 10.31 kN·m; this gives about 10.0 because the standard's flat width b − 3t is used, not the manual's 63.40 mm.",
    fields: [
      {
        label: "f_y = 326 N/mm², f_u = 540 N/mm² (enhanced), austenitic",
        source: "SCI Design Manual, Design Example 15 (tests/test_validation_sci.py: grade 1.4301, enhanced f_ya, B.3(3))",
        apply: (i) => ({ ...i, material: { ...i.material, designation: "custom", fy: 326, fu: 540, enhanced: true, family: "austenitic" } }),
      },
      modulus,
      gamma,
      omega,
      nu,
      {
        label: "SHS 79.7 × 79.7 × 3.75, outer corner radius 8.15 mm",
        source: "SCI Design Example 15 as in tests/test_validation_sci.py: b = 79.7, t = 3.75, inner radius 4.40, so r_o = 3.75 + 4.40; the template flat width b − 3t = 68.45 mm differs from the manual's 63.40 mm, so the engine gives about 10.0 kN·m against the printed 10.31 kN·m",
        apply: (i) => ({
          ...i,
          deformation: { ...withSectionType({ ...i.deformation, custom: false }, "rectangular hollow section"), fabrication: null, h: 79.7, b: 79.7, t: 3.75, rO: 8.15 },
        }),
      },
      area(1098.85, SRC_HELPER),
      kCompression(4.0, 4.0, "SCI Design Example 15 (Table 5.3 of the manual): k_σ = 4.0 for the plates in uniform compression"),
      {
        label: "Bending about y-y: W_el = 25 967 mm³, W_pl = 30 860 mm³, λ_LT = 0, k_σ web 23.9, flange 4.0",
        source: "W_el, W_pl and k_σ = 4.0 of the flange as printed in SCI Design Example 15 (tests/test_validation_sci.py); λ_LT = 0 there; k_σ = 23.9 for the web in pure bending as in tests/test_combined.py rhs_geometry (the flange governs)",
        apply: (i) => ({ ...i, bending: bendingOf(i.bending, "major", 25967, 30860, 0, 23.9, 4.0) }),
      },
      combined(
        "Combined: N_Ed = 50 kN, M_y,Ed = 5 kN·m, M_z,Ed = 0; y-y with the bending values above, λ_LT = 0.1",
        `${SRC_ACTION}; W and k_σ as in the bending line`,
        (c) => ({ ...c, nEd: 50, myEd: 5, mzEd: 0, y: bendingOf(c.y, "major", 25967, 30860, 0.1, 23.9, 4.0) }),
      ),
    ],
  },
  {
    id: "rhs-150",
    name: "RHS 150×100×6, 1.4307, combined loading",
    shows: "Combined bending and compression of a rectangular hollow section about both axes (B.21 to B.23).",
    fields: [
      grade("1.4307"),
      modulus,
      gamma,
      omega,
      nu,
      template("rectangular hollow section", null, { h: 150, b: 100, t: 6, rO: 12 }, "combined_body in tests/test_api.py (B.6.4.1): RHS 150 × 100 × 6, r_o = 12 mm", "RHS 150×100×6, r_o = 12 mm"),
      area(2800, "combined_body in tests/test_api.py: A typed 2800 mm² (the geometry helper gives 2763.28 mm²)"),
      kCompression(4.0, 4.0, "combined_body in tests/test_api.py: compression k_σ 4.0 on both plates (EN 1993-1-5)"),
      {
        label: "Bending about y-y: W_el = 150 000 mm³, W_pl = 190 000 mm³, λ_LT = 0.1, k_σ web 23.9, flange 4.0",
        source: "bending_y of combined_body in tests/test_api.py (typed values, as in tests/test_combined.py)",
        apply: (i) => ({ ...i, bending: bendingOf(i.bending, "major", 150000, 190000, 0.1, 23.9, 4.0) }),
      },
      combined(
        "Combined: N_Ed = 300 kN, M_y,Ed = 10 kN·m, M_z,Ed = 5 kN·m; z-z: W_el = 100 000 mm³, W_pl = 120 000 mm³, k_σ 4.0 and 4.0",
        "combined_body in tests/test_api.py and test_service_rhs_150_100_6_through_compression_and_both_bending_axes in tests/test_combined.py (B.23)",
        (c) => ({
          ...c,
          nEd: 300,
          myEd: 10,
          mzEd: 5,
          y: bendingOf(c.y, "major", 150000, 190000, 0.1, 23.9, 4.0),
          z: bendingOf(c.z, "minor", 100000, 120000, 0.1, 4.0, 4.0),
        }),
      ),
    ],
  },
  {
    id: "chs-100",
    name: "CHS 100×2.5, 1.4307, combined loading",
    shows: "Combined bending and compression of a circular hollow section (B.28, B.29).",
    fields: [
      grade("1.4307"),
      modulus,
      gamma,
      omega,
      nu,
      template("circular hollow section", null, { d: 100, t: 2.5 }, "combined_chs_body in tests/test_api.py (B.6.4.3): CHS 100 × 2.5", "CHS 100×2.5"),
      area(785.398, "combined_chs_body in tests/test_api.py: A = π d t typed (the geometry helper gives 765.76 mm²)"),
      {
        label: "Bending: W_el = 30 000 mm³, W_pl = 40 000 mm³, λ_LT = 0.1",
        source: "combined_chs_body in tests/test_api.py (typed values, as in tests/test_combined.py)",
        apply: (i) => ({ ...i, bending: { ...i.bending, wEl: 30000, wPl: 40000, lambdaLT: 0.1 } }),
      },
      combined(
        "Combined: N_Ed = 100 kN, M_Ed = 3 kN·m (one moment)",
        "combined_chs_body in tests/test_api.py and tests/test_combined.py: n_csm = 0.596, criterion 0.618 (B.28)",
        (c) => ({ ...c, nEd: 100, tubeMoment: "single", mEd: 3, tube: { ...c.tube, wEl: 30000, wPl: 40000, lambdaLT: 0.1 } }),
      ),
    ],
  },
];

export function exampleInputs(example: Example): Inputs {
  return example.fields.reduce((inputs, field) => field.apply(inputs), emptyInputs());
}

export function findExample(id: string): Example | undefined {
  return EXAMPLES.find((e) => e.id === id);
}
