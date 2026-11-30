import type { Inputs } from "../workspace/model";
import { emptyInputs } from "../workspace/model";
import { platesFromLinks, withSectionType } from "../lib/geometry";
import type { Fabrication } from "../lib/sectionTemplates";
import type { SectionType } from "../api/types";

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

function template(
  type: SectionType,
  fabrication: Fabrication | null,
  dims: Partial<Record<"h" | "b" | "tw" | "tf" | "t" | "s", number>>,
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
      template("I-section", "rolled", { h: 200, b: 100, tw: 5.6, tf: 8.5 }, "Section designation of the worked example (docs/ui-requirements.md, section 9); the root radius is not given there, so it is left empty", "I 200×100×5.6×8.5, rolled"),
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
        label: "Bending about y-y: W_el = 369 942 mm³, W_pl = 479 133 mm³, λ_LT = 0.15",
        source: "W_el (smaller, top fibre) and W_pl computed from the nodes and links with the top flange in compression; λ_LT is outside Annex B (8.3); example only",
        apply: (i) => ({ ...i, bending: { ...i.bending, axis: "major", wEl: 369942, wPl: 479133, lambdaLT: 0.15 } }),
      },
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
    ],
  },
  {
    id: "shs-80",
    name: "SHS 80×80×4, SCI Design Example 15",
    shows: "Validation against a published result.",
    fields: [
      {
        label: "f_y = 326 N/mm², f_u = 540 N/mm² (enhanced)",
        source: "SCI Design Manual, Design Example 15 (family left for the user to choose)",
        apply: (i) => ({ ...i, material: { ...i.material, designation: "custom", fy: 326, fu: 540, enhanced: true } }),
      },
      modulus,
      gamma,
      omega,
      nu,
      template("rectangular hollow section", null, { h: 80, b: 80, t: 4 }, "SCI Design Manual, Design Example 15", "SHS 80×80×4"),
    ],
  },
];

export function exampleInputs(example: Example): Inputs {
  return example.fields.reduce((inputs, field) => field.apply(inputs), emptyInputs());
}

export function findExample(id: string): Example | undefined {
  return EXAMPLES.find((e) => e.id === id);
}
