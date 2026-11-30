import { useState, type ReactNode } from "react";
import { STEP_HINTS, LOAD_CASE_STEP_TITLES } from "../explain/content";
import { dimensionFields } from "../lib/sectionTemplates";
import { dimsOf } from "../lib/geometry";
import type { LoadCase, Project } from "./model";
import { missingBySection, type StepKey } from "./status";
import { useStore } from "./store";

const DASH = "–";

/** One field row: name, a right-aligned value and the unit. Read-only until the input panel is wired (M2). */
function Field({ name, value, unit }: { name: ReactNode; value: string | number | null; unit?: string }) {
  const empty = value === null || value === "";
  return (
    <div className="field">
      <span>{name}</span>
      <span className={`value${empty ? " empty" : ""}`}>{empty ? DASH : value}</span>
      <span className="unit">{unit ?? ""}</span>
    </div>
  );
}

function Step({ n, title, hint, state, children, open: initial = true }: { n: number; title: string; hint?: string; state: "done" | "next" | "optional"; children: ReactNode; open?: boolean }) {
  const [open, setOpen] = useState(initial);
  return (
    <section className="step">
      <button type="button" className="step-head" aria-expanded={open} onClick={() => setOpen(!open)}>
        <span className={`step-num ${state}`} aria-hidden="true">{state === "done" ? "✓" : n}</span>
        {title}
      </button>
      {open ? (
        <div className="step-body">
          {hint ? <p className="note" style={{ marginTop: 0 }}>{hint}</p> : null}
          {children}
        </div>
      ) : null}
    </section>
  );
}

function caseFields(project: Project, loadCase: LoadCase): ReactNode {
  const { tension, bending } = project.inputs;
  switch (loadCase) {
    case "tension":
      return <Field name="Area A" value={tension.area} unit="mm²" />;
    case "compression":
      return <p className="note">The plate stress ratios k<sub>σ</sub> are entered per plate of the section.</p>;
    case "bending":
      return (
        <>
          <Field name="Axis" value={bending.axis === "major" ? "y-y" : bending.axis === "minor" ? "z-z" : null} />
          <Field name="Elastic modulus W_el" value={bending.wEl} unit="mm³" />
          <Field name="Plastic modulus W_pl" value={bending.wPl} unit="mm³" />
          <Field name="Slenderness λ_LT" value={bending.lambdaLT} />
          <p className="note">Shown only when they apply: M<sub>c,Rd</sub> for 0.2 &lt; λ̄<sub>LT</sub> ≤ 0.4, and the B.6.3.3 inputs for a section without a mirror axis about the bending axis.</p>
        </>
      );
    case "combined":
      return <p className="note">The loads N<sub>Ed</sub> and M<sub>Ed</sub> are entered here once the combined inputs are connected.</p>;
  }
}

export function InputsPanel({ project, loadCase }: { project: Project; loadCase: LoadCase }) {
  const { explain } = useStore();
  const { material, deformation, tension, member } = project.inputs;
  const missing = missingBySection(project.inputs, loadCase);
  const states = (k: StepKey): "done" | "next" => (missing[k].length === 0 ? "done" : "next");
  const firstOpen = (["material", "section", "case", "factors"] as StepKey[]).find((k) => missing[k].length > 0);
  const stateOf = (k: StepKey): "done" | "next" | "optional" => (states(k) === "done" ? "done" : k === firstOpen ? "next" : "optional");
  const dims = dimsOf(deformation);
  const sectionFields = dimensionFields(deformation.shape, deformation.fabrication);
  const title = LOAD_CASE_STEP_TITLES[loadCase][explain ? "plain" : "technical"];
  return (
    <aside className="inputs" aria-label="Inputs">
      <Step n={1} title="Material" hint={explain ? STEP_HINTS.material : undefined} state={stateOf("material")}>
        <Field name="Grade" value={material.designation === "custom" ? null : material.designation} />
        <Field name="Yield strength f_y" value={material.fy} unit="N/mm²" />
        <Field name="Ultimate strength f_u" value={material.fu} unit="N/mm²" />
        <Field name="Elastic modulus E" value={material.elasticModulus} unit="N/mm²" />
      </Step>
      <Step n={2} title="Section" hint={explain ? STEP_HINTS.section : undefined} state={stateOf("section")}>
        <Field name="Shape" value={deformation.custom ? `${deformation.shape ?? "custom"}, from nodes` : deformation.shape} />
        {sectionFields.map((f) => (
          <Field key={f.key} name={f.label} value={dims[f.key]} unit="mm" />
        ))}
      </Step>
      <Step n={3} title={title} state={stateOf("case")}>
        {caseFields(project, loadCase)}
      </Step>
      <Step n={4} title="Factors" hint={explain ? STEP_HINTS.factors : undefined} state={stateOf("factors")}>
        <Field name="Partial factor γ_M0" value={tension.gammaM0} />
        <Field name="Ω" value={deformation.omega} />
        <Field name="Poisson ratio ν" value={deformation.poissonRatio} />
      </Step>
      <Step n={5} title="Member (optional)" hint={explain ? STEP_HINTS.member : undefined} state="optional" open={false}>
        <Field name="Slenderness λ̄_y" value={member.lambdaY} />
        <Field name="Slenderness λ̄_z" value={member.lambdaZ} />
      </Step>
      <p className="inputs-foot">
        {project.exampleId ? "Values copied from an example; its sources are listed on the home page." : "Nothing is pre-filled: every value is yours."}
      </p>
    </aside>
  );
}
