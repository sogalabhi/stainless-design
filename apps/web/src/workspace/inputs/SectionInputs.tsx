import { createContext, useContext, useMemo, useRef, useState } from "react";
import type { SectionPropertiesResponse, SectionType } from "../../api/types";
import { NodeLinkPreview } from "../../components/CustomSection";
import { CustomSectionModal } from "../../components/CustomSectionModal";
import { GeometryModal } from "../../components/GeometryModal";
import { Modal } from "../../components/Modal";
import { GEOMETRY_LABEL, formatProperty } from "../../components/PropertiesTable";
import { SectionSketch } from "../../components/SectionSketch";
import { platesFromLinks, usesDimensions, withCustom, withSectionType, dimsOf, CIRCULAR, type DeformationFormState } from "../../lib/geometry";
import { templateNodesAndLinks } from "../../lib/templateTables";
import {
  needsFabrication,
  sectionFields,
  symmetricAboutAxis,
  type DimKey,
  type PlateRoleKey,
} from "../../lib/sectionTemplates";
import type { DetectedSectionOut } from "../../api/types";
import type { Inputs } from "../model";
import { CheckInput, Contextual, Hint, NumInput, SelectInput, Source } from "./fields";
import type { UseQueryResult } from "@tanstack/react-query";
import type { ApiError } from "../../api/client";

export const SECTION_TYPES: { value: SectionType; label: string }[] = [
  { value: "I-section", label: "I-section" },
  { value: "channel", label: "Channel" },
  { value: "T-section", label: "T-section" },
  { value: "angle", label: "Angle" },
  { value: "rectangular hollow section", label: "Rectangular hollow section" },
  { value: "circular hollow section", label: "Circular hollow section" },
];

/** What the engine computed from the dimensions: reference values the user may copy into an input, never used by themselves. */
export type GeometryRef = {
  properties: SectionPropertiesResponse | null;
  area: number | null;
  /** W_el or W_pl about the chosen axis (a circular hollow section: y-y), or null */
  modulus: (which: "el" | "pl", axis: "major" | "minor" | null) => number | null;
  /**
   * B.6.3.3 positions measured from the extreme tension fibre (sagging: the bottom one): for bending about y-y, and for
   * an angle about either principal axis (u major, v minor), across the axis. Null where the geometry does not give them.
   */
  neutralAxis: (hogging: boolean, axis?: "major" | "minor" | null) => { depth: number; elastic: number; plastic: number } | null;
};

export const GeometryRefContext = createContext<GeometryRef>({ properties: null, area: null, modulus: () => null, neutralAxis: () => null });

/** `shape` is the section type of the Section step: an angle bends about its principal axes u and v, not y and z. */
export function geometryRef(properties: SectionPropertiesResponse | null, shape: SectionType | null = null): GeometryRef {
  const principal = shape === "angle" ? (properties?.principal ?? null) : null;
  const about = (axis: "major" | "minor" | null | undefined) => (principal === null || !axis ? null : axis === "major" ? principal.about_u : principal.about_v);
  return {
    properties,
    area: properties?.area ?? null,
    modulus: (which, axis) => {
      if (!properties || axis === null) return null;
      if (principal !== null) {
        const a = about(axis);
        return a === null ? null : which === "el" ? a.w_el : a.w_pl;
      }
      const major = axis === "major";
      return which === "el" ? (major ? properties.w_el_y : properties.w_el_z).value : major ? properties.w_pl_y : properties.w_pl_z;
    },
    neutralAxis: (hogging, axis = "major") => {
      if (!properties) return null;
      if (principal !== null) {
        const a = about(axis);
        if (a === null) return null;
        return hogging
          ? { depth: a.depth, elastic: a.depth - a.elastic_axis, plastic: a.depth - a.plastic_axis }
          : { depth: a.depth, elastic: a.elastic_axis, plastic: a.plastic_axis };
      }
      if (axis !== "major") return null;
      const depth = properties.fibres.top + properties.fibres.bottom;
      return hogging
        ? { depth, elastic: properties.fibres.top, plastic: properties.height - properties.plastic_axis_y }
        : { depth, elastic: properties.fibres.bottom, plastic: properties.plastic_axis_y };
    },
  };
}

/** Under a field: the value the geometry gives, with a Use button that copies it only on a click. */
/** The engine's value as the tables show it: six significant figures, which is also what Use copies. */
export const shown = (value: number): number => Number(value.toPrecision(6));

export function ReferenceNote({ value: exact, unit, current, onUse }: { value: number | null; unit: string; current: number | null; onUse: (value: number) => void }) {
  if (exact === null) return null;
  const value = shown(exact);
  const same = current === value;
  return (
    <p className="fref">
      Geometry gives {formatProperty(value)} {unit}
      {same ? (
        <span> (copied)</span>
      ) : (
        <>
          {" "}
          <button type="button" className="link" onClick={() => onUse(value)}>
            Use
          </button>
        </>
      )}
    </p>
  );
}

type SectionProps = {
  inputs: Inputs;
  update: (change: (inputs: Inputs) => Inputs) => void;
  loadCase: string;
  propertiesState: {
    query: UseQueryResult<SectionPropertiesResponse, ApiError>;
    properties: SectionPropertiesResponse | null;
    stale: boolean;
    missing: import("../../lib/inputs").MissingItem[];
    customRoute: boolean;
  };
  /** the engine's latest answer for this load case, for the flat widths, the governing plate and the detection */
  engine: {
    cValues: Partial<Record<PlateRoleKey, number>> | null;
    governing: PlateRoleKey | "tube" | null;
    detected: DetectedSectionOut | null;
    symmetryUsed: boolean | null;
    symmetrySource: string | null;
  };
};

/** The shape and its dimensions with the live drawing; the nodes and links of a custom section; the detection banner. */
export function SectionInputs({ inputs, update, propertiesState, engine }: SectionProps) {
  const form = inputs.deformation;
  const [windowOpen, setWindowOpen] = useState(false);
  const [editing, setEditing] = useState(false);
  const [focused, setFocused] = useState<DimKey | null>(null);
  const container = useRef<HTMLDivElement>(null);
  const setForm = (change: (f: DeformationFormState) => DeformationFormState) => update((i) => ({ ...i, deformation: change(i.deformation) }));
  const shape = form.shape;
  const typedStress = form.kind === "sigma_cr";
  const showDims = shape !== null && usesDimensions(form);
  const fields = showDims ? sectionFields(shape, form.fabrication) : [];
  const dims = dimsOf(form);
  const types = form.custom ? SECTION_TYPES.filter((t) => t.value !== CIRCULAR) : SECTION_TYPES;
  const geometryChoice = typedStress ? "stress" : form.custom ? "custom" : "template";
  const mirror = useMemo(() => {
    if (shape === null || form.custom || form.kind !== "template") return [];
    const axes: ("y" | "z")[] = [];
    if (symmetricAboutAxis(shape, "major")) axes.push("y");
    if (symmetricAboutAxis(shape, "minor")) axes.push("z");
    return axes;
  }, [shape, form.custom, form.kind]);
  const bendingAxis = inputs.bending.axis;
  const modulusAxis = shape === CIRCULAR ? "major" : bendingAxis;
  const useProperty = (key: string, value: number) => {
    if (key.startsWith("W_el_")) update((i) => ({ ...i, bending: { ...i.bending, wEl: value } }));
    else if (key.startsWith("W_pl_")) update((i) => ({ ...i, bending: { ...i.bending, wPl: value } }));
  };
  const editAsTables = () => {
    const tables = templateNodesAndLinks(shape, dims, form.kSigma);
    if (!tables) return;
    setForm((f) => withCustom({ ...f, ...tables, plates: platesFromLinks(tables.nodes, tables.links) }, true));
    setWindowOpen(false);
  };
  const pickGeometry = (choice: string | null) =>
    setForm((f) => {
      if (choice === "stress") return { ...f, kind: "sigma_cr", family: f.shape === CIRCULAR ? "circular_hollow" : "flat_plates" };
      const next = withCustom(f.kind === "sigma_cr" ? { ...f, kind: null } : f, choice === "custom");
      return next.shape ? withSectionType(next, next.shape) : next;
    });
  const detectedBanner = form.custom && !typedStress ? (engine.detected ?? propertiesState.properties?.detected ?? null) : null;
  return (
    <div
      ref={container}
      onFocus={(event) => {
        const key = (event.target as HTMLElement).closest<HTMLElement>("[data-field]")?.dataset.field;
        setFocused(fields.some((f) => f.key === key) ? (key as DimKey) : null);
      }}
      onBlur={() => setFocused(null)}
    >
      <SelectInput
        fieldKey="geometry"
        name="Geometry given as"
        value={geometryChoice}
        options={[
          { value: "template", label: "A standard shape with its dimensions" },
          { value: "custom", label: "Nodes and links (flat plates)" },
          { value: "stress", label: "A critical stress σ_cr,cs, typed" },
        ]}
        onChange={pickGeometry}
      />
      <SelectInput
        fieldKey="sectionType"
        name="Shape"
        value={shape}
        options={types}
        onChange={(type) => update((i) => ({ ...i, deformation: type === null ? { ...i.deformation, shape: null, kind: i.deformation.kind === "sigma_cr" ? "sigma_cr" : null } : withSectionType(i.deformation, type) }))}
      />
      {shape !== null && !form.custom && form.kind === "template" && needsFabrication(shape) ? (
        <SelectInput
          fieldKey="fabrication"
          name="Made by"
          value={form.fabrication}
          options={[
            { value: "rolled", label: "Rolling (root radius r)" },
            { value: "welded", label: "Welding (weld leg s)" },
          ]}
          onChange={(fabrication) => setForm((f) => ({ ...f, fabrication }))}
        />
      ) : null}
      {shape !== null && shape !== CIRCULAR && form.kind === "template" ? (
        <SelectInput
          fieldKey="sigmaCrMethod"
          name="σ_cr,cs from"
          value={form.sigmaCrMethod}
          options={[
            { value: "plates", label: "Most slender plate, k_σ typed (B.9)" },
            { value: "finite_strip", label: "Finite strip of the whole section" },
          ]}
          onChange={(method) => setForm((f) => ({ ...f, sigmaCrMethod: method ?? "plates" }))}
          note={
            form.sigmaCrMethod === "finite_strip" ? (
              <Source>B.5.2(2): the first local minimum of the signature curve. The plates hold each other back, so no k_σ is typed.</Source>
            ) : null
          }
        />
      ) : null}
      {fields.map((field) => (
        <NumInput
          key={field.key}
          fieldKey={field.key}
          name={field.label}
          unit={field.unit}
          step={field.key === "r" || field.key === "s" || field.key === "rO" ? 1 : 0.5}
          value={dims[field.key]}
          onChange={(value) => setForm((f) => ({ ...f, [field.key]: value }))}
          note={field.hint ? <Source>{field.hint}</Source> : null}
        />
      ))}
      {typedStress ? <Hint>A typed σ_cr,cs needs no dimensions; the area A is typed in the load case step. It is entered for compression and for bending separately.</Hint> : null}
      {shape !== null && showDims ? (
        <figure className="sketch-box">
          <SectionSketch
            shape={shape}
            fabrication={form.fabrication}
            dims={dims}
            highlight={focused}
            cValues={form.kind === "template" ? engine.cValues : null}
            lit={engine.governing}
            mirror={mirror}
            properties={propertiesState.properties}
            onSelect={(key) => container.current?.querySelector<HTMLElement>(`[data-field="${key}"] input`)?.focus()}
          />
        </figure>
      ) : null}
      {form.custom && !typedStress ? (
        <>
          <NodeLinkPreview nodes={form.nodes} links={form.links} plates={form.plates} properties={propertiesState.properties} maxHeight={180} />
          {detectedBanner ? (
            <div className="detected" role="status">
              <p>
                <strong>Detected:</strong> {detectedBanner.description}
                {engine.symmetryUsed !== null ? (
                  <>
                    . {engine.symmetryUsed ? "Symmetric about the bending axis: B.6.3.2" : "Not symmetric about the bending axis: B.6.3.3"}
                    {engine.symmetrySource ? ` (${engine.symmetrySource})` : ""}
                  </>
                ) : null}
              </p>
              <Source>{detectedBanner.label}</Source>
              <button type="button" className="link" onClick={() => setEditing(true)}>
                Wrong? Edit
              </button>
            </div>
          ) : null}
        </>
      ) : null}
      {(shape !== null && showDims) || (form.custom && !typedStress) ? (
        <button type="button" className="btn wide-btn" aria-haspopup="dialog" onClick={() => setWindowOpen(true)}>
          {form.custom ? "Edit nodes and links" : "Open the section window"}
        </button>
      ) : null}
      <ReferenceValues inputs={inputs} update={update} modulusAxis={modulusAxis} />
      {windowOpen && form.custom && !typedStress ? (
        <CustomSectionModal
          form={form}
          onFormChange={(next) => setForm(() => next)}
          query={propertiesState.query}
          properties={propertiesState.properties}
          stale={propertiesState.stale}
          missing={propertiesState.missing}
          currentValues={{ wEl: inputs.bending.wEl, wPl: inputs.bending.wPl }}
          bendingAxis={modulusAxis}
          onUse={useProperty}
          onClose={() => setWindowOpen(false)}
        />
      ) : null}
      {windowOpen && !form.custom && shape !== null && usesDimensions(form) ? (
        <GeometryModal
          sectionType={shape}
          form={form}
          onFormChange={(next) => setForm(() => next)}
          cValues={form.kind === "template" ? engine.cValues : null}
          query={propertiesState.query}
          properties={propertiesState.properties}
          stale={propertiesState.stale}
          missing={propertiesState.missing}
          currentValues={{ wEl: inputs.bending.wEl, wPl: inputs.bending.wPl }}
          bendingAxis={modulusAxis}
          onUse={useProperty}
          onEditAsTables={editAsTables}
          onClose={() => setWindowOpen(false)}
        />
      ) : null}
      {editing ? <DetectionDialog inputs={inputs} update={update} onClose={() => setEditing(false)} /> : null}
    </div>
  );
}

const shown0 = (v: number | null) => (v === null ? null : shown(v));

/** The helper of the Section step: A, W_el and W_pl the engine computed from the geometry, to copy by a click. */
function ReferenceValues({ inputs, update, modulusAxis }: { inputs: Inputs; update: SectionProps["update"]; modulusAxis: "major" | "minor" | null }) {
  const ref = useContext(GeometryRefContext);
  if (ref.properties === null) return null;
  const rows: { name: string; unit: string; value: number | null; current: number | null; use: (v: number) => void }[] = [
    { name: "A", unit: "mm²", value: ref.area === null ? null : shown(ref.area), current: inputs.tension.area, use: (v) => update((i) => ({ ...i, tension: { ...i.tension, area: v } })) },
    { name: "W_el", unit: "mm³", value: shown0(ref.modulus("el", modulusAxis)), current: inputs.bending.wEl, use: (v) => update((i) => ({ ...i, bending: { ...i.bending, wEl: v } })) },
    { name: "W_pl", unit: "mm³", value: shown0(ref.modulus("pl", modulusAxis)), current: inputs.bending.wPl, use: (v) => update((i) => ({ ...i, bending: { ...i.bending, wPl: v } })) },
  ];
  return (
    <Contextual title="Reference values from the geometry">
      <Source>{`${GEOMETRY_LABEL}. Copied into an input only when you click Use.`}</Source>
      <table className="ref-table">
        <tbody>
          {rows.map((row) =>
            row.value === null ? null : (
              <tr key={row.name}>
                <th scope="row">{row.name}</th>
                <td>
                  {formatProperty(row.value)} {row.unit}
                </td>
                <td>
                  {row.current === row.value ? (
                    "copied"
                  ) : (
                    <button type="button" className="link" aria-label={`Use ${row.name} in the inputs`} onClick={() => row.use(row.value as number)}>
                      Use
                    </button>
                  )}
                </td>
              </tr>
            ),
          )}
        </tbody>
      </table>
      {modulusAxis === null ? <Source>W_el and W_pl appear once the axis of bending is chosen.</Source> : null}
    </Contextual>
  );
}

/** "Wrong? Edit": the section type and whether the section is symmetric about the bending axis, typed by the user (typed always wins). */
function DetectionDialog({ inputs, update, onClose }: { inputs: Inputs; update: SectionProps["update"]; onClose: () => void }) {
  const symmetric = inputs.bending.symmetric;
  return (
    <Modal title="Edit the detected section" titleId="detect-title" onClose={onClose}>
      <div className="dialog-body">
        <Hint>The type picks α and the axes of bending (Table B.2). Your choice always wins over the detection.</Hint>
        <SelectInput
          fieldKey="sectionType"
          name="Section type"
          value={inputs.deformation.shape}
          options={SECTION_TYPES.filter((t) => t.value !== CIRCULAR)}
          onChange={(type) => type && update((i) => ({ ...i, deformation: withSectionType(i.deformation, type) }))}
        />
        <SelectInput
          fieldKey="symmetricAboutAxis"
          name="Symmetric about the bending axis"
          value={symmetric === null ? "detected" : symmetric ? "yes" : "no"}
          placeholder="as detected"
          options={[
            { value: "detected", label: "As detected" },
            { value: "yes", label: "Yes: B.6.3.2" },
            { value: "no", label: "No: B.6.3.3" },
          ]}
          onChange={(choice) => update((i) => ({ ...i, bending: { ...i.bending, symmetric: choice === "yes" ? true : choice === "no" ? false : null } }))}
        />
        <button type="button" className="btn primary" onClick={onClose}>
          Done
        </button>
      </div>
    </Modal>
  );
}

export { CheckInput };
