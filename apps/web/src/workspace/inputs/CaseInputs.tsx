import { useContext } from "react";
import type { DesignAxisMethodKey, MemberTypeKey } from "../../api/types";
import { asksForAxis, needsMcRd, type BendingFormState } from "../../lib/bending";
import { COMBINED_SHAPES, isIBeam, type CombinedFormState } from "../../lib/combined";
import { CIRCULAR, type DeformationFormState } from "../../lib/geometry";
import { plateRoles } from "../../lib/sectionTemplates";
import { needsNeutralAxis } from "../requests";
import { useHints, useMemberTypes } from "../queries";
import type { Inputs } from "../model";
import { CheckInput, Contextual, Hint, NumInput, SelectInput, Source } from "./fields";
import { GeometryRefContext, ReferenceNote } from "./SectionInputs";

type Update = (change: (inputs: Inputs) => Inputs) => void;

/** Pull: the area, and whether the section has holes (B.6.1(2) refuses them). */
export function TensionInputs({ inputs, update }: { inputs: Inputs; update: Update }) {
  const ref = useContext(GeometryRefContext);
  const { tension } = inputs;
  return (
    <>
      <NumInput
        fieldKey="area"
        name="A"
        unit="mm²"
        step={100}
        value={tension.area}
        onChange={(area) => update((i) => ({ ...i, tension: { ...i.tension, area } }))}
        note={<ReferenceNote value={ref.area} unit="mm²" current={tension.area} onUse={(area) => update((i) => ({ ...i, tension: { ...i.tension, area } }))} />}
      />
      <CheckInput fieldKey="hasHoles" name="Section has holes (bolt holes, slots)" checked={tension.hasHoles} onChange={(hasHoles) => update((i) => ({ ...i, tension: { ...i.tension, hasHoles } }))} />
    </>
  );
}

/** Squeeze: the area, and k_σ of every plate in uniform compression (or the typed critical stress). */
export function CompressionInputs({ inputs, update }: { inputs: Inputs; update: Update }) {
  const ref = useContext(GeometryRefContext);
  const { deformation, tension } = inputs;
  const roles = deformation.kind === "template" ? plateRoles(deformation.shape, deformation.fabrication) : [];
  return (
    <>
      <NumInput
        fieldKey="area"
        name="A"
        unit="mm²"
        step={100}
        value={tension.area}
        onChange={(area) => update((i) => ({ ...i, tension: { ...i.tension, area } }))}
        note={<ReferenceNote value={ref.area} unit="mm²" current={tension.area} onUse={(area) => update((i) => ({ ...i, tension: { ...i.tension, area } }))} />}
      />
      {deformation.kind === null ? <Hint>Choose the shape in the Section step: it decides which plates are asked for.</Hint> : null}
      {roles.map((plate) => (
        <NumInput
          key={plate.role}
          fieldKey={`kSigma-${plate.role}`}
          name={`k_σ, ${plate.name.toLowerCase()}`}
          step={0.01}
          value={deformation.kSigma[plate.role]}
          onChange={(value) => update((i) => ({ ...i, deformation: { ...i.deformation, kSigma: { ...i.deformation.kSigma, [plate.role]: value } } }))}
          note={<Source>{`${plate.kind} plate: ${plate.formula}`}</Source>}
        />
      ))}
      {deformation.kind === "plates" ? <Hint>k_σ of each plate is a column of the links table: open it with Edit nodes and links in the Section step.</Hint> : null}
      {deformation.kind === "sigma_cr" ? (
        <NumInput fieldKey="sigmaCr" name="σ_cr,cs" unit="N/mm²" step={10} value={deformation.sigmaCr} onChange={(sigmaCr) => update((i) => ({ ...i, deformation: { ...i.deformation, sigmaCr } }))} />
      ) : null}
      {deformation.kind === "chs" ? <Hint>A circular hollow section needs no k_σ: B.11 uses the diameter and the thickness.</Hint> : null}
    </>
  );
}

/** The bending resistance inputs about one axis. `prefix` keeps the combined case's three sets of keys apart. */
export function AxisFields({
  prefix = "",
  axisName,
  form,
  deformation,
  onChange,
  axis,
  withDirection = false,
}: {
  prefix?: string;
  axisName: string | null;
  form: BendingFormState;
  deformation: DeformationFormState;
  onChange: (change: (form: BendingFormState) => BendingFormState) => void;
  /** the axis that sets which section modulus the geometry offers */
  axis: "major" | "minor" | null;
  withDirection?: boolean;
}) {
  const ref = useContext(GeometryRefContext);
  const roles = deformation.kind === "template" ? plateRoles(deformation.shape, deformation.fabrication) : [];
  const set = (patch: Partial<BendingFormState>) => onChange((f) => ({ ...f, ...patch }));
  const where = axisName ? ` about ${axisName}` : "";
  return (
    <>
      {withDirection ? (
        <SelectInput
          fieldKey="direction"
          name="Direction"
          value={form.direction}
          options={[
            { value: "sagging", label: "Sagging: compression at the top" },
            { value: "hogging", label: "Hogging: compression at the bottom" },
          ]}
          onChange={(direction) => direction && set({ direction })}
        />
      ) : null}
      <NumInput
        fieldKey={`${prefix}wEl`}
        name={`W_el${where}`}
        unit="mm³"
        step={1000}
        value={form.wEl}
        onChange={(wEl) => set({ wEl })}
        note={<ReferenceNote value={ref.modulus("el", axis)} unit="mm³" current={form.wEl} onUse={(wEl) => set({ wEl })} />}
      />
      <NumInput
        fieldKey={`${prefix}wPl`}
        name={`W_pl${where}`}
        unit="mm³"
        step={1000}
        value={form.wPl}
        onChange={(wPl) => set({ wPl })}
        note={<ReferenceNote value={ref.modulus("pl", axis)} unit="mm³" current={form.wPl} onUse={(wPl) => set({ wPl })} />}
      />
      <NumInput fieldKey={`${prefix}lambdaLT`} name="λ_LT" step={0.05} value={form.lambdaLT} onChange={(lambdaLT) => set({ lambdaLT })} />
      {needsMcRd(form.lambdaLT) ? (
        <Contextual title="B.6.3.1(2): between 0.2 and 0.4">
          <NumInput
            fieldKey={`${prefix}mCRd`}
            name="M_c,Rd"
            unit="kN·m"
            step={1}
            value={form.mCRd}
            onChange={(mCRd) => set({ mCRd })}
          />
          <Hint>
            {deformation.kind === "template"
              ? "Left empty, the engine computes M_c,Rd from the section by 8.2.4 (classification of 7.5, Formula 8.8)."
              : "For a custom section M_c,Rd from 8.2.4 is typed: the engine does not compute it for nodes and links."}
          </Hint>
        </Contextual>
      ) : null}
      {roles.map((plate) => (
        <NumInput
          key={plate.role}
          fieldKey={`${prefix}kSigmaB-${plate.role}`}
          name={`k_σ, ${plate.name.toLowerCase()}${where}`}
          step={0.01}
          value={form.kSigma[plate.role]}
          onChange={(value) => onChange((f) => ({ ...f, kSigma: { ...f.kSigma, [plate.role]: value } }))}
          note={<Source>{`${plate.kind} plate`}</Source>}
        />
      ))}
      {deformation.kind === "plates"
        ? deformation.plates.map((row) => (
            <NumInput
              key={row.id}
              fieldKey={`${prefix}plate-${row.id}-kSigmaB`}
              name={`k_σ, ${row.label || "plate"}${where}`}
              step={0.01}
              value={form.plateKSigma[row.id] ?? null}
              onChange={(value) => onChange((f) => ({ ...f, plateKSigma: { ...f.plateKSigma, [row.id]: value } }))}
            />
          ))
        : null}
      {deformation.kind === "sigma_cr" ? (
        <NumInput fieldKey={`${prefix}sigmaCrBending`} name={`σ_cr,cs in bending${where}`} unit="N/mm²" step={10} value={form.sigmaCr} onChange={(sigmaCr) => set({ sigmaCr })} />
      ) : null}
    </>
  );
}

const AXES = [
  { value: "major" as const, label: "Major axis, y-y" },
  { value: "minor" as const, label: "Minor axis, z-z" },
];
const METHODS: { value: DesignAxisMethodKey; label: string }[] = [
  { value: "midway", label: "Midway between the elastic and plastic axes" },
  { value: "equilibrium", label: "From equilibrium of the cross-section" },
];

/** Bending: the axis, W_el, W_pl, λ_LT, the bending k_σ; M_c,Rd and the B.6.3.3 inputs appear only where they apply. */
export function BendingInputs({ inputs, update, projectId }: { inputs: Inputs; update: Update; projectId: string }) {
  const { deformation, bending } = inputs;
  const hints = useHints(projectId);
  const asked = needsNeutralAxis(inputs, hints);
  const setBending = (change: (b: BendingFormState) => BendingFormState) => update((i) => ({ ...i, bending: change(i.bending) }));
  const axis = deformation.shape === CIRCULAR ? "major" : bending.axis;
  const ref = useContext(GeometryRefContext);
  const na = ref.neutralAxis(bending.direction === "hogging", axis);
  const angle = deformation.shape === "angle";
  return (
    <>
      {asksForAxis(deformation.shape) ? (
        <SelectInput fieldKey="axis" name="Axis of bending" value={bending.axis} options={AXES} onChange={(a) => setBending((b) => ({ ...b, axis: a }))} />
      ) : deformation.shape !== null ? (
        <Hint>A circular hollow section bends alike about every axis: no axis is asked for.</Hint>
      ) : (
        <Hint>Choose the shape in the Section step first: it decides the axis and the plates.</Hint>
      )}
      <AxisFields axisName={null} form={bending} deformation={deformation} onChange={setBending} axis={axis} withDirection />
      {asked ? (
        <Contextual title="B.6.3.3: an axis that is not a mirror line">
          <NumInput fieldKey="naDepth" name="Depth of the section" unit="mm" value={bending.neutral.depth} onChange={(depth) => setBending((b) => ({ ...b, neutral: { ...b.neutral, depth } }))} note={<ReferenceNote value={na?.depth ?? null} unit="mm" current={bending.neutral.depth} onUse={(depth) => setBending((b) => ({ ...b, neutral: { ...b.neutral, depth } }))} />} />
          <NumInput fieldKey="elasticAxis" name="Elastic neutral axis" unit="mm" value={bending.neutral.elasticAxis} onChange={(elasticAxis) => setBending((b) => ({ ...b, neutral: { ...b.neutral, elasticAxis } }))} note={<ReferenceNote value={na?.elastic ?? null} unit="mm" current={bending.neutral.elasticAxis} onUse={(elasticAxis) => setBending((b) => ({ ...b, neutral: { ...b.neutral, elasticAxis } }))} />} />
          <SelectInput fieldKey="designAxisMethod" name="Design axis from" value={bending.neutral.method} options={METHODS} onChange={(method) => setBending((b) => ({ ...b, neutral: { ...b.neutral, method } }))} />
          {bending.neutral.method === "midway" ? (
            <NumInput fieldKey="plasticAxis" name="Plastic neutral axis" unit="mm" value={bending.neutral.plasticAxis} onChange={(plasticAxis) => setBending((b) => ({ ...b, neutral: { ...b.neutral, plasticAxis } }))} note={<ReferenceNote value={na?.plastic ?? null} unit="mm" current={bending.neutral.plasticAxis} onUse={(plasticAxis) => setBending((b) => ({ ...b, neutral: { ...b.neutral, plasticAxis } }))} />} />
          ) : null}
          <Hint>
            {angle
              ? `An angle bends about its principal axes, tilted to its legs: ${axis === "minor" ? "v-v" : "u-u"} here. Distances are measured across that axis from the extreme tension fibre. W_el is the modulus for the fibre that yields first.`
              : axis === "minor"
                ? "Distances are measured from the extreme tension fibre; for the minor axis read them from the section window. W_el is the modulus for the fibre that yields first."
                : "Distances are measured from the extreme tension fibre. W_el is the modulus for the fibre that yields first."}
          </Hint>
        </Contextual>
      ) : null}
    </>
  );
}

/** Squeeze + bending: the design actions, and the bending inputs about each axis that carries a moment. */
export function CombinedInputs({ inputs, update }: { inputs: Inputs; update: Update }) {
  const ref = useContext(GeometryRefContext);
  const { deformation, tension, combined } = inputs;
  const shape = deformation.shape;
  const set = (patch: Partial<CombinedFormState>) => update((i) => ({ ...i, combined: { ...i.combined, ...patch } }));
  const tube = shape === CIRCULAR;
  const roles = deformation.kind === "template" ? plateRoles(deformation.shape, deformation.fabrication) : [];
  const yLoaded = (combined.myEd ?? 0) !== 0;
  const zLoaded = (combined.mzEd ?? 0) !== 0;
  const tubeMoment = combined.tubeMoment === "single" ? combined.mEd : combined.myEd !== null && combined.mzEd !== null ? Math.hypot(combined.myEd, combined.mzEd) : null;
  const wrongShape = shape !== null && !COMBINED_SHAPES.includes(shape);
  const manualDims = deformation.custom || deformation.kind === "sigma_cr";
  return (
    <>
      {wrongShape ? <Hint>Annex B gives combined rules for the rectangular hollow section, the I-section and the circular hollow section only.</Hint> : null}
      <NumInput
        fieldKey="area"
        name="A"
        unit="mm²"
        step={100}
        value={tension.area}
        onChange={(area) => update((i) => ({ ...i, tension: { ...i.tension, area } }))}
        note={<ReferenceNote value={ref.area} unit="mm²" current={tension.area} onUse={(area) => update((i) => ({ ...i, tension: { ...i.tension, area } }))} />}
      />
      {roles.map((plate) => (
        <NumInput
          key={plate.role}
          fieldKey={`kSigma-${plate.role}`}
          name={`k_σ in compression, ${plate.name.toLowerCase()}`}
          step={0.01}
          value={deformation.kSigma[plate.role]}
          onChange={(value) => update((i) => ({ ...i, deformation: { ...i.deformation, kSigma: { ...i.deformation.kSigma, [plate.role]: value } } }))}
        />
      ))}
      {deformation.kind === "sigma_cr" ? (
        <NumInput fieldKey="sigmaCr" name="σ_cr,cs in compression" unit="N/mm²" step={10} value={deformation.sigmaCr} onChange={(sigmaCr) => update((i) => ({ ...i, deformation: { ...i.deformation, sigmaCr } }))} />
      ) : null}
      <NumInput fieldKey="nEd" name="N_Ed" unit="kN" step={10} value={combined.nEd} onChange={(nEd) => set({ nEd })} note={<Source>Compression is positive; a tension is refused.</Source>} />
      {tube ? (
        <SelectInput
          fieldKey="tubeMoment"
          name="Moment given as"
          value={combined.tubeMoment}
          options={[
            { value: "resultant", label: "M_y,Ed and M_z,Ed (their resultant)" },
            { value: "single", label: "One design moment M_Ed" },
          ]}
          onChange={(tubeMoment) => tubeMoment && set({ tubeMoment })}
        />
      ) : null}
      {tube && combined.tubeMoment === "single" ? (
        <NumInput fieldKey="mEd" name="M_Ed" unit="kN·m" step={1} value={combined.mEd} onChange={(mEd) => set({ mEd })} />
      ) : (
        <>
          <NumInput fieldKey="myEd" name="M_y,Ed" unit="kN·m" step={1} value={combined.myEd} onChange={(myEd) => set({ myEd })} note={<Source>The magnitude; 0 for none.</Source>} />
          <NumInput fieldKey="mzEd" name="M_z,Ed" unit="kN·m" step={1} value={combined.mzEd} onChange={(mzEd) => set({ mzEd })} note={<Source>The magnitude; 0 for none.</Source>} />
        </>
      )}
      {yLoaded ? (
        <Contextual title="Bending resistance about y-y">
          <AxisFields prefix="cy-" axisName="y-y" form={combined.y} deformation={deformation} axis="major" onChange={(f) => update((i) => ({ ...i, combined: { ...i.combined, y: f(i.combined.y) } }))} />
        </Contextual>
      ) : null}
      {zLoaded ? (
        <Contextual title="Bending resistance about z-z">
          <AxisFields prefix="cz-" axisName="z-z" form={combined.z} deformation={deformation} axis="minor" onChange={(f) => update((i) => ({ ...i, combined: { ...i.combined, z: f(i.combined.z) } }))} />
        </Contextual>
      ) : null}
      {tube && tubeMoment !== null && tubeMoment !== 0 ? (
        <Contextual title="Bending resistance of the tube">
          <AxisFields prefix="ct-" axisName={null} form={combined.tube} deformation={deformation} axis="major" onChange={(f) => update((i) => ({ ...i, combined: { ...i.combined, tube: f(i.combined.tube) } }))} />
        </Contextual>
      ) : null}
      {manualDims && shape === "rectangular hollow section" ? (
        <Contextual title="Outer dimensions of the tube">
          <Hint>Detected from the nodes where possible; typed values win.</Hint>
          <NumInput fieldKey="rhsB" name="b" unit="mm" value={combined.rhsB} onChange={(rhsB) => set({ rhsB })} />
          <NumInput fieldKey="rhsH" name="h" unit="mm" value={combined.rhsH} onChange={(rhsH) => set({ rhsH })} />
          <NumInput fieldKey="rhsT" name="t" unit="mm" value={combined.rhsT} onChange={(rhsT) => set({ rhsT })} />
        </Contextual>
      ) : null}
      {manualDims && isIBeam(shape) ? (
        <Contextual title="Flanges, for the parameter a (B.25)">
          <Hint>Detected from the nodes where the flanges are equal; typed values win, and unequal flanges need them.</Hint>
          <NumInput fieldKey="iB" name="b" unit="mm" value={combined.iB} onChange={(iB) => set({ iB })} />
          <NumInput fieldKey="iTf" name="t_f" unit="mm" value={combined.iTf} onChange={(iTf) => set({ iTf })} />
        </Contextual>
      ) : null}
    </>
  );
}

/** Factors: typed once, shared by every load case. */
export function FactorInputs({ inputs, update }: { inputs: Inputs; update: Update }) {
  const { tension, deformation } = inputs;
  return (
    <>
      <NumInput fieldKey="gammaM0" name="γ_M0" step={0.05} value={tension.gammaM0} onChange={(gammaM0) => update((i) => ({ ...i, tension: { ...i.tension, gammaM0 } }))} />
      <NumInput fieldKey="omega" name="Ω" step={1} value={deformation.omega} onChange={(omega) => update((i) => ({ ...i, deformation: { ...i.deformation, omega } }))} />
      {deformation.kind !== "sigma_cr" ? (
        <NumInput fieldKey="nu" name="ν" step={0.05} value={deformation.poissonRatio} onChange={(poissonRatio) => update((i) => ({ ...i, deformation: { ...i.deformation, poissonRatio } }))} />
      ) : null}
    </>
  );
}

/** Member (optional): only the B.2 scope check reads these. */
export function MemberInputs({ inputs, update }: { inputs: Inputs; update: Update }) {
  const types = useMemberTypes();
  const { member } = inputs;
  return (
    <>
      <SelectInput
        fieldKey="memberType"
        name="Member type (Table 8.3)"
        value={member.type}
        options={(types.data ?? []).map((t) => ({ value: t.key as MemberTypeKey, label: t.label }))}
        onChange={(type) => update((i) => ({ ...i, member: { ...i.member, type } }))}
      />
      <NumInput fieldKey="lambdaMember" name="λ̄ about y-y" value={member.lambdaY} step={0.05} onChange={(lambdaY) => update((i) => ({ ...i, member: { ...i.member, lambdaY } }))} />
      <NumInput fieldKey="lambdaMember" name="λ̄ about z-z" value={member.lambdaZ} step={0.05} onChange={(lambdaZ) => update((i) => ({ ...i, member: { ...i.member, lambdaZ } }))} />
    </>
  );
}
