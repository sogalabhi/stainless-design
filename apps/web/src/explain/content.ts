import type { LoadCase, View } from "../workspace/model";

/** Plain-language names and one-line reasons shown while Explain is on (docs/ui-v2-spec.md section 2). */
export const LOAD_CASE_NAMES: Record<LoadCase, { plain: string; technical: string }> = {
  tension: { plain: "Pull", technical: "Tension" },
  compression: { plain: "Squeeze", technical: "Compression" },
  bending: { plain: "Bending", technical: "Bending" },
  combined: { plain: "Squeeze + bending", technical: "Combined" },
};

export const LOAD_CASE_QUESTIONS: Record<LoadCase, string> = {
  tension: "How much pull can the section carry?",
  compression: "How much compression can the section carry?",
  bending: "How much bending can the section carry?",
  combined: "Can the section carry this squeeze and bending together?",
};

export const LOAD_CASE_STEP_TITLES: Record<LoadCase, { plain: string; technical: string }> = {
  tension: { plain: "Pull: what the section needs", technical: "Tension inputs" },
  compression: { plain: "Squeeze: what the section needs", technical: "Compression inputs" },
  bending: { plain: "Bending: what the section needs", technical: "Bending inputs" },
  combined: { plain: "Squeeze + bending: the loads", technical: "Combined inputs" },
};

export const VIEW_NAMES: Record<View, { plain: string; technical: string; hint: string }> = {
  stress: { plain: "What happens inside", technical: "Strain · stress", hint: "Drag the load slider to see the section fill up." },
  "3d": { plain: "3D", technical: "3D", hint: "Drag to turn the member. Arrows press in and pull out." },
  material: { plain: "Why stainless is stronger", technical: "Material", hint: "The shaded gap is strength traditional design leaves unused." },
  slenderness: { plain: "How far it may strain", technical: "Slenderness", hint: "Slender plates buckle sooner, so they may strain less." },
  interaction: { plain: "Squeeze and bending together", technical: "Interaction", hint: "Inside the curve is safe." },
};

export const DRAWER_TABS = [
  { id: "path", plain: "How the rule was chosen", technical: "Decision path" },
  { id: "values", plain: "Key values", technical: "Key values" },
  { id: "working", plain: "Full working", technical: "Full working" },
] as const;
export type DrawerTab = (typeof DRAWER_TABS)[number]["id"];

export const STEP_HINTS = {
  material: "The steel grade and its stiffness.",
  section: "The shape and its dimensions.",
  factors: "Safety and modelling factors, typed once.",
  member: "Only used to check that Annex B applies to the member.",
} as const;

export function loadCaseName(loadCase: LoadCase, explain: boolean): string {
  return LOAD_CASE_NAMES[loadCase][explain ? "plain" : "technical"];
}
export function viewName(view: View, explain: boolean): string {
  return VIEW_NAMES[view][explain ? "plain" : "technical"];
}
export function drawerTabName(id: DrawerTab, explain: boolean): string {
  const tab = DRAWER_TABS.find((t) => t.id === id)!;
  return explain ? tab.plain : tab.technical;
}

/** Plain-language names of the inputs, shown before the symbol while Explain is on. Keys are the input-help keys. */
export const INPUT_NAMES: Record<string, string> = {
  grade: "Steel grade",
  fy: "Yield strength",
  fu: "Ultimate strength",
  E: "Stiffness",
  area: "Cross-section area",
  gammaM0: "Safety factor",
  omega: "Strain limit factor",
  nu: "Poisson's ratio",
  wEl: "Elastic modulus",
  wPl: "Plastic modulus",
  lambdaLT: "Twisting slenderness",
  mCRd: "Ordinary resistance",
  nEd: "Squeeze force",
  myEd: "Moment about y-y",
  mzEd: "Moment about z-z",
  mEd: "Design moment",
  axis: "Bending about",
  lambdaMember: "Member slenderness",
  memberType: "Member type",
  sectionType: "Shape",
  fabrication: "Made by",
  naDepth: "Depth of the section",
  elasticAxis: "Elastic neutral axis",
  plasticAxis: "Plastic neutral axis",
  designAxisMethod: "Design axis from",
};

/**
 * One plain sentence on why a step of the decision path matters, by the first clause the engine names for the step.
 * Shown under a step while Explain is on; a clause without an entry shows none.
 */
const CLAUSE_WHY: [RegExp, string][] = [
  [/^B\.6\.3\.3/, "One side reaches its limit first, so this rule checks both sides."],
  [/^B\.6\.3\.2/, "The section is the same on both sides of the bending axis, so one strain limit serves both."],
  [/^B\.6\.3\.1/, "A beam that can buckle sideways loses the full CSM resistance: it applies up to λ_LT 0.2 and fades out by 0.4."],
  [/^B\.18/, "Between the ordinary and the full CSM resistance, in step with how far the beam may twist."],
  [/^B\.(19|20)/, "Whether the strain limit passes first yield decides which formula gives the moment."],
  [/^B\.6\.2|^B\.(15|16)/, "A section that buckles before it yields cannot use strain hardening; one that yields first can."],
  [/^B\.6\.1/, "A tension member cannot buckle, so only the material limits how far it may strain."],
  [/^B\.5/, "Slender plates buckle sooner, so they may strain less before the section fails."],
  [/^B\.6(?!\.)/, "Slender plates buckle sooner, so they may strain less before the section fails."],
];

export function whyForClause(clause: string): string | null {
  const first = clause.split(",")[0].trim();
  return CLAUSE_WHY.find(([pattern]) => pattern.test(first))?.[1] ?? null;
}
