import type { ColdFormedProductKey, StainlessFamily } from "../../api/types";
import { CUSTOM, emptyColdFormed, selectGrade, type MaterialFormState } from "../../lib/material";
import { useGrades } from "../queries";
import { CheckInput, Contextual, Hint, NumInput, SelectInput, Source, ShownValue } from "./fields";

const FAMILIES: { value: StainlessFamily; label: string }[] = [
  { value: "austenitic", label: "Austenitic" },
  { value: "duplex", label: "Duplex" },
  { value: "ferritic", label: "Ferritic" },
];

const PRODUCTS: { value: ColdFormedProductKey; label: string }[] = [
  { value: "press_braked", label: "Press braked section" },
  { value: "rhs", label: "Cold-formed rectangular hollow section" },
  { value: "chs", label: "Cold-formed circular hollow section" },
];

type Strengths = "nominal" | "enhanced" | "cold";

export function strengthsOf(form: MaterialFormState): Strengths {
  return form.coldFormed ? "cold" : form.enhanced ? "enhanced" : "nominal";
}

/** Step 1. A grade fills f_y and f_u from Table 5.1 (through the API); a custom material is typed. E is always typed. */
export function MaterialInputs({ form, onChange }: { form: MaterialFormState; onChange: (form: MaterialFormState) => void }) {
  const grades = useGrades();
  const table = grades.data ?? [];
  const custom = form.designation === CUSTOM;
  const grade = table.find((g) => g.designation === form.designation);
  const strengths = strengthsOf(form);
  const cf = form.coldFormed;
  const setCold = (patch: Partial<NonNullable<typeof cf>>) => onChange({ ...form, coldFormed: { ...(cf ?? emptyColdFormed), ...patch } });
  const setStrengths = (next: Strengths | null) =>
    onChange({
      ...form,
      enhanced: next === "enhanced",
      coldFormed: next === "cold" ? { ...emptyColdFormed } : null,
    });
  const strengthOptions: { value: Strengths; label: string }[] = [
    { value: "nominal", label: "As given (Table 5.1 or typed)" },
    ...(custom ? [{ value: "enhanced" as const, label: "Typed enhanced values, f_ya and f_ua (B.3(3))" }] : []),
    { value: "cold", label: "Computed from cold forming (5.1.2.3)" },
  ];
  return (
    <>
      <SelectInput
        fieldKey="grade"
        name="Grade"
        value={form.designation}
        placeholder="custom material"
        options={[{ value: CUSTOM, label: "Custom: enter f_y and f_u" }, ...table.map((g) => ({ value: g.designation, label: g.label }))]}
        onChange={(designation) => {
          const next = selectGrade(table, designation ?? CUSTOM, form);
          onChange(next.designation === CUSTOM ? next : { ...next, enhanced: false });
        }}
      />
      {custom ? (
        <>
          <NumInput fieldKey="fy" name="f_y" unit="N/mm²" value={form.fy} onChange={(fy) => onChange({ ...form, fy })} />
          <NumInput fieldKey="fu" name="f_u" unit="N/mm²" value={form.fu} onChange={(fu) => onChange({ ...form, fu })} />
          <SelectInput fieldKey="family" name="Family" value={form.family} options={FAMILIES} onChange={(family) => onChange({ ...form, family })} />
        </>
      ) : (
        <>
          <ShownValue fieldKey="fy" name="f_y" unit="N/mm²" value={grade?.fy ?? null} source={`Table 5.1, ${form.designation}`} />
          <ShownValue fieldKey="fu" name="f_u" unit="N/mm²" value={grade?.fu ?? null} source={`Table 5.1, ${form.designation}`} />
          {grade?.note ? <Source>{grade.note}</Source> : null}
        </>
      )}
      <NumInput fieldKey="E" name="E" unit="N/mm²" value={form.elasticModulus} step={1000} onChange={(elasticModulus) => onChange({ ...form, elasticModulus })} />
      <SelectInput
        fieldKey="enhanced"
        name="Strengths used"
        value={strengths}
        options={strengthOptions}
        placeholder="as given"
        onChange={setStrengths}
      />
      {cf ? (
        <Contextual title="Cold-formed strengths, 5.1.2.3">
          <SelectInput fieldKey="coldProduct" name="Product" value={cf.product} options={PRODUCTS} onChange={(product) => setCold({ product })} />
          <NumInput fieldKey="coldThickness" name="t" unit="mm" value={cf.thickness} step={0.5} onChange={(thickness) => setCold({ thickness })} />
          <NumInput fieldKey="elongation" name="Elongation after fracture" unit="%" value={cf.elongationPercent} onChange={(elongationPercent) => setCold({ elongationPercent })} />
          {cf.product === "press_braked" || cf.product === "rhs" ? (
            <>
              <NumInput fieldKey="coldArea" name="A" unit="mm²" value={cf.area} step={100} onChange={(area) => setCold({ area })} />
              {cf.radiusAs2t ? null : <NumInput fieldKey="bendRadius" name="r" unit="mm" value={cf.radius} step={0.5} onChange={(radius) => setCold({ radius })} />}
              <CheckInput fieldKey="bendRadius2t" name="Take r = 2t where r is not known" checked={cf.radiusAs2t} onChange={(radiusAs2t) => setCold({ radiusAs2t })} />
            </>
          ) : null}
          {cf.product === "press_braked" ? <NumInput fieldKey="corners" name="n_c" value={cf.corners} onChange={(corners) => setCold({ corners })} /> : null}
          {cf.product === "rhs" ? (
            <>
              <NumInput fieldKey="coldB" name="b" unit="mm" value={cf.b} onChange={(b) => setCold({ b })} />
              <NumInput fieldKey="coldH" name="h" unit="mm" value={cf.h} onChange={(h) => setCold({ h })} />
            </>
          ) : null}
          {cf.product === "chs" ? <NumInput fieldKey="coldD" name="d" unit="mm" value={cf.d} onChange={(d) => setCold({ d })} /> : null}
          <Hint>The engine computes f_ya and f_ua (Tables 5.3 and 5.4) from the base f_y and f_u above and uses them in Annex B (B.3(3)).</Hint>
        </Contextual>
      ) : null}
    </>
  );
}
