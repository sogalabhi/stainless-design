import { Check } from "lucide-react";
import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import type { PlateRoleKey } from "../lib/sectionTemplates";
import { InputHelpProvider } from "../components/FieldHelp";
import { renderSymbols } from "../components/Symbols";
import { STEP_HINTS, LOAD_CASE_STEP_TITLES } from "../explain/content";
import type { MissingItem } from "../lib/inputs";
import { placeError } from "./errors";
import { CaseHelp } from "./inputs/CaseHelp";
import { BendingInputs, CombinedInputs, CompressionInputs, FactorInputs, MemberInputs, TensionInputs } from "./inputs/CaseInputs";
import { FieldErrorsContext } from "./inputs/fields";
import { MaterialInputs } from "./inputs/MaterialInputs";
import { GeometryRefContext, SectionInputs, geometryRef } from "./inputs/SectionInputs";
import type { Inputs, LoadCase, Project } from "./model";
import { useHints, useProperties } from "./queries";
import { missingBySection, type StepKey } from "./requests";
import { emptyRun } from "./status";
import { useStore } from "./store";

function Step({
  n,
  id,
  title,
  hint,
  state,
  open,
  onToggle,
  children,
}: {
  n: number;
  id: StepKey;
  title: string;
  hint?: string;
  state: "done" | "next" | "optional";
  open: boolean;
  onToggle: () => void;
  children: ReactNode;
}) {
  return (
    <section className="step" data-step={id}>
      <button type="button" className="step-head" aria-expanded={open} onClick={onToggle}>
        <span className={`step-num ${state}`} aria-hidden="true">{state === "done" ? <Check size={14} strokeWidth={3} aria-hidden="true" /> : n}</span>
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

const ALL_STEPS: StepKey[] = ["material", "section", "case", "factors", "member"];

export function InputsPanel({ project, loadCase }: { project: Project; loadCase: LoadCase }) {
  const store = useStore();
  const { explain } = store;
  const inputs = project.inputs;
  const hints = useHints(project.id);
  const missing = missingBySection(inputs, loadCase, hints);
  const run = store.runs[project.id]?.[loadCase] ?? emptyRun;
  const propertiesState = useProperties(inputs.deformation);
  const update = (change: (i: Inputs) => Inputs) => store.setInputs(project.id, change);

  // The engine's refusal belongs on the field it names; a rule that does not apply is a status, not an input error.
  const total = missing.material.length + missing.section.length + missing.case.length + missing.factors.length;
  const placed = useMemo(() => {
    if (!run.error || run.error.errorType === "NotApplicableError" || total > 0) return { fields: {}, general: null };
    return placeError(run.error, loadCase);
  }, [run.error, loadCase, total]);

  const [open, setOpen] = useState<Record<StepKey, boolean>>({ material: true, section: true, case: true, factors: true, member: false });
  const root = useRef<HTMLElement>(null);
  const [focusRequest, setFocusRequest] = useState<{ field: string; nonce: number } | null>(null);
  const goTo = (item: MissingItem) => {
    const step = ALL_STEPS.find((k) => missing[k].includes(item)) ?? "case";
    setOpen((o) => ({ ...o, [step]: true }));
    setFocusRequest((p) => ({ field: item.field, nonce: (p?.nonce ?? 0) + 1 }));
  };
  useEffect(() => {
    if (!focusRequest) return;
    const target = root.current?.querySelector<HTMLElement>(`[data-field="${focusRequest.field}"] input, [data-field="${focusRequest.field}"] select`);
    target?.focus();
    target?.scrollIntoView?.({ block: "center" });
  }, [focusRequest]);

  const firstOpen = (["material", "section", "case", "factors"] as StepKey[]).find((k) => missing[k].length > 0);
  const stateOf = (k: StepKey): "done" | "next" | "optional" => (missing[k].length === 0 ? "done" : k === firstOpen ? "next" : "optional");
  const title = LOAD_CASE_STEP_TITLES[loadCase][explain ? "plain" : "technical"];

  // From the engine's latest answer: the flat widths, the plate that governs, the detection, the symmetry used
  const answer = run.data as null | {
    slenderness?: { plates: { role?: PlateRoleKey | null; width: number; governing: boolean }[] };
    detected_section?: import("../api/types").DetectedSectionOut | null;
    symmetry_used?: boolean | null;
    symmetry_source?: string | null;
  };
  const answerFresh = answer !== null && !run.fetching && total === 0;
  const plates = answerFresh ? (answer.slenderness?.plates ?? []) : [];
  const cValues = plates.some((p) => p.role) ? (Object.fromEntries(plates.flatMap((p) => (p.role ? [[p.role, p.width]] : []))) as Partial<Record<PlateRoleKey, number>>) : null;
  const governing: PlateRoleKey | "tube" | null =
    inputs.deformation.kind === "chs" ? (answerFresh ? "tube" : null) : (plates.find((p) => p.governing)?.role ?? null);
  const engine = {
    cValues,
    governing,
    detected: answerFresh ? (answer.detected_section ?? null) : null,
    symmetryUsed: answerFresh ? (answer.symmetry_used ?? null) : null,
    symmetrySource: answerFresh ? (answer.symmetry_source ?? null) : null,
  };
  const waiting = [...missing.material, ...missing.section, ...missing.case, ...missing.factors];
  const ref = useMemo(() => geometryRef(propertiesState.properties, inputs.deformation.shape), [propertiesState.properties, inputs.deformation.shape]);

  return (
    <InputHelpProvider>
      <aside className="inputs" aria-label="Inputs" ref={root}>
        <FieldErrorsContext.Provider value={placed.fields}>
          <GeometryRefContext.Provider value={ref}>
            <Step n={1} id="material" title="Material" hint={explain ? STEP_HINTS.material : undefined} state={stateOf("material")} open={open.material} onToggle={() => setOpen((o) => ({ ...o, material: !o.material }))}>
              <MaterialInputs form={inputs.material} onChange={(material) => update((i) => ({ ...i, material }))} />
            </Step>
            <Step n={2} id="section" title="Section" hint={explain ? STEP_HINTS.section : undefined} state={stateOf("section")} open={open.section} onToggle={() => setOpen((o) => ({ ...o, section: !o.section }))}>
              <SectionInputs inputs={inputs} update={update} loadCase={loadCase} propertiesState={propertiesState} engine={engine} />
            </Step>
            <Step n={3} id="case" title={title} state={stateOf("case")} open={open.case} onToggle={() => setOpen((o) => ({ ...o, case: !o.case }))}>
              {placed.general ? <p className="ferror" role="alert">{placed.general}</p> : null}
              {loadCase === "tension" ? <TensionInputs inputs={inputs} update={update} /> : null}
              {loadCase === "compression" ? <CompressionInputs inputs={inputs} update={update} /> : null}
              {loadCase === "bending" ? <BendingInputs inputs={inputs} update={update} projectId={project.id} /> : null}
              {loadCase === "combined" ? <CombinedInputs inputs={inputs} update={update} /> : null}
              <CaseHelp loadCase={loadCase} />
            </Step>
            <Step n={4} id="factors" title="Factors" hint={explain ? STEP_HINTS.factors : undefined} state={stateOf("factors")} open={open.factors} onToggle={() => setOpen((o) => ({ ...o, factors: !o.factors }))}>
              <FactorInputs inputs={inputs} update={update} />
            </Step>
            <Step n={5} id="member" title="Member (optional)" hint={explain ? STEP_HINTS.member : undefined} state="optional" open={open.member} onToggle={() => setOpen((o) => ({ ...o, member: !o.member }))}>
              <MemberInputs inputs={inputs} update={update} />
            </Step>
          </GeometryRefContext.Provider>
        </FieldErrorsContext.Provider>
        {waiting.length > 0 ? (
          <div className="waiting" role="status">
            <strong>Still to enter</strong>
            <ul>
              {waiting.map((item) => (
                <li key={`${item.group}/${item.field}`}>
                  <button type="button" className="link" onClick={() => goTo(item)}>
                    {renderSymbols(item.label)}
                  </button>
                </li>
              ))}
            </ul>
          </div>
        ) : null}
        <p className="inputs-foot">
          {project.exampleId ? "Values copied from an example; its sources are listed on the home page." : "Nothing is pre-filled: every value is yours."}
        </p>
      </aside>
    </InputHelpProvider>
  );
}
