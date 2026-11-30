import { createContext, useContext, useEffect, useId, useState, type ReactNode } from "react";
import { renderSymbols } from "../../components/Symbols";
import { useFieldHelp } from "../../components/FieldHelp";
import { INPUT_NAMES } from "../../explain/content";
import type { FieldErrors } from "../errors";
import { useStore } from "../store";

/** The inline errors of the engine's last answer, by field key. Rows read theirs from here. */
export const FieldErrorsContext = createContext<FieldErrors>({});

const DASH = "–";

function useLabel(fieldKey: string | undefined, name: string): ReactNode {
  const { explain } = useStore();
  const plain = explain && fieldKey ? INPUT_NAMES[fieldKey] : undefined;
  // the symbol follows the plain name only where the name carries one (f_y, W_el, γ_M0), not for "Shape" or "Grade"
  if (!plain) return renderSymbols(name);
  if (!/[_σλγΩνεα²]/.test(name)) return plain;
  return (
    <>
      {plain} <span className="sym-note">{renderSymbols(name)}</span>
    </>
  );
}

/** The frame of one field: name, help button, the control, the unit, and the engine's message below it. */
export function Row({
  fieldKey,
  name,
  unit,
  controlId,
  wide = false,
  note,
  children,
}: {
  fieldKey?: string;
  name: string;
  unit?: string;
  controlId: string;
  /** a select or a long control: the name on its own line, the control below */
  wide?: boolean;
  note?: ReactNode;
  children: ReactNode;
}) {
  const errors = useContext(FieldErrorsContext);
  const error = fieldKey ? errors[fieldKey] : undefined;
  const unprefixed = fieldKey?.replace(/^c[yzt]-/, "");
  const help = useFieldHelp(unprefixed, name);
  const label = useLabel(unprefixed, name);
  return (
    <div className={`frow${wide ? " wide" : ""}${error ? " has-error" : ""}`} data-field={fieldKey}>
      <label htmlFor={controlId} className="flabel">
        {label}
      </label>
      {help.button}
      <div className="fcontrol">{children}</div>
      <span className="unit">{unit ?? ""}</span>
      {help.panel}
      {error ? (
        <p className="ferror" id={`${controlId}-error`} role="alert">
          {error}
        </p>
      ) : null}
      {note}
    </div>
  );
}

/** A number the user must give. Empty is "not given yet" (null); nothing is ever pre-filled. */
export function NumInput({
  fieldKey,
  name,
  unit,
  value,
  onChange,
  step,
  note,
}: {
  fieldKey: string;
  name: string;
  unit?: string;
  value: number | null;
  onChange: (value: number | null) => void;
  step?: number;
  note?: ReactNode;
}) {
  const id = useId();
  const errors = useContext(FieldErrorsContext);
  const [text, setText] = useState(value === null ? "" : String(value));
  useEffect(() => {
    const current = text === "" ? null : Number(text);
    if (current !== value) setText(value === null ? "" : String(value));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [value]);
  return (
    <Row fieldKey={fieldKey} name={name} unit={unit} controlId={id} note={note}>
      <input
        id={id}
        type="number"
        inputMode="decimal"
        className={text === "" ? "empty" : ""}
        value={text}
        step={step}
        placeholder={DASH}
        aria-invalid={errors[fieldKey] ? true : undefined}
        aria-describedby={errors[fieldKey] ? `${id}-error` : undefined}
        onChange={(event) => {
          setText(event.target.value);
          const parsed = event.target.valueAsNumber;
          onChange(event.target.value === "" || Number.isNaN(parsed) ? null : parsed);
        }}
      />
    </Row>
  );
}

/** A value the engine or a source gave, shown where an input would be, with where it came from. */
export function ShownValue({ fieldKey, name, unit, value, source }: { fieldKey: string; name: string; unit?: string; value: number | null; source: string }) {
  const id = useId();
  return (
    <Row fieldKey={fieldKey} name={name} unit={unit} controlId={id} note={value !== null ? <p className="fsource">{source}</p> : null}>
      <output id={id} className={value === null ? "empty" : ""}>
        {value === null ? DASH : value}
      </output>
    </Row>
  );
}

export function SelectInput<T extends string>({
  fieldKey,
  name,
  value,
  options,
  onChange,
  placeholder = "choose",
  note,
}: {
  fieldKey: string;
  name: string;
  value: T | null;
  options: { value: T; label: string }[];
  onChange: (value: T | null) => void;
  placeholder?: string;
  note?: ReactNode;
}) {
  const id = useId();
  const errors = useContext(FieldErrorsContext);
  return (
    <Row fieldKey={fieldKey} name={name} controlId={id} wide note={note}>
      <select
        id={id}
        className={value === null ? "empty" : ""}
        value={value ?? ""}
        aria-invalid={errors[fieldKey] ? true : undefined}
        aria-describedby={errors[fieldKey] ? `${id}-error` : undefined}
        onChange={(event) => onChange(event.target.value === "" ? null : (event.target.value as T))}
      >
        <option value="">{placeholder}</option>
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </Row>
  );
}

export function CheckInput({
  fieldKey,
  name,
  checked,
  onChange,
  note,
}: {
  fieldKey: string;
  name: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
  note?: ReactNode;
}) {
  const id = useId();
  const help = useFieldHelp(fieldKey, name);
  return (
    <div className="frow check" data-field={fieldKey}>
      <input id={id} type="checkbox" checked={checked} onChange={(event) => onChange(event.target.checked)} />
      <label htmlFor={id} className="flabel">
        {renderSymbols(name)}
      </label>
      {help.button}
      {help.panel}
      {note}
    </div>
  );
}

/** A short line under a step's fields. */
export function Hint({ children }: { children: ReactNode }) {
  return <p className="note">{typeof children === "string" ? renderSymbols(children) : children}</p>;
}

/** A small source or unit line under a field, with symbols typeset. */
export function Source({ children }: { children: ReactNode }) {
  return <p className="fsource">{typeof children === "string" ? renderSymbols(children) : children}</p>;
}

/** An empty-state sentence or a contextual explanation that appears where extra fields can appear. */
export function Contextual({ title, children }: { title?: string; children: ReactNode }) {
  return (
    <div className="contextual">
      {title ? <h4>{renderSymbols(title)}</h4> : null}
      {children}
    </div>
  );
}
