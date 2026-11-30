import { PanelLeftClose, PanelLeftOpen } from "lucide-react";
import { useCallback, useEffect, useState, type KeyboardEvent, type PointerEvent } from "react";

const KEY = "stainless-csm.layout.v1";

export const INPUTS_DEFAULT = 300;
export const INPUTS_MIN = 240;
export const INPUTS_MAX = 560;
export const DRAWER_DEFAULT = 260;
export const DRAWER_MIN = 120;
export const DRAWER_MAX_SHARE = 0.7;

export type Layout = { inputs: number; inputsOpen: boolean; drawer: number };
const defaults: Layout = { inputs: INPUTS_DEFAULT, inputsOpen: true, drawer: DRAWER_DEFAULT };

export const clamp = (v: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, v));

/** Storage can be missing or throw: the layout then just is not remembered. */
export function loadLayout(storage: Storage | undefined = safeStorage()): Layout {
  try {
    const raw = storage?.getItem(KEY);
    if (!raw) return defaults;
    const p = JSON.parse(raw) as Partial<Layout>;
    return {
      inputs: typeof p.inputs === "number" ? clamp(p.inputs, INPUTS_MIN, INPUTS_MAX) : defaults.inputs,
      inputsOpen: p.inputsOpen !== false,
      drawer: typeof p.drawer === "number" ? Math.max(DRAWER_MIN, p.drawer) : defaults.drawer,
    };
  } catch {
    return defaults;
  }
}

function safeStorage(): Storage | undefined {
  try {
    return typeof window === "undefined" ? undefined : window.localStorage;
  } catch {
    return undefined;
  }
}

export function useLayout() {
  const [layout, setLayout] = useState<Layout>(() => loadLayout());
  useEffect(() => {
    try {
      safeStorage()?.setItem(KEY, JSON.stringify(layout));
    } catch {
      /* not remembered */
    }
  }, [layout]);
  const setInputs = useCallback((inputs: number) => setLayout((l) => ({ ...l, inputs: clamp(inputs, INPUTS_MIN, INPUTS_MAX) })), []);
  const setDrawer = useCallback(
    (drawer: number) => setLayout((l) => ({ ...l, drawer: clamp(drawer, DRAWER_MIN, Math.max(DRAWER_MIN, window.innerHeight * DRAWER_MAX_SHARE)) })),
    [],
  );
  const toggleInputs = useCallback(() => setLayout((l) => ({ ...l, inputsOpen: !l.inputsOpen })), []);
  return { layout, setInputs, setDrawer, toggleInputs };
}

type SplitterProps = {
  orientation: "vertical" | "horizontal";
  label: string;
  value: number;
  min: number;
  max: number;
  /** Maps pointer movement (pixels from the pointer-down position) to a new value. */
  onChange: (value: number) => void;
  /** `+1` when moving right or down makes the panel larger, `-1` when it makes it smaller. */
  direction: 1 | -1;
  onReset: () => void;
};

/** A drag handle between two panels. Keyboard: arrow keys move it, Home and End go to the limits, double click resets. */
export function Splitter({ orientation, label, value, min, max, onChange, direction, onReset }: SplitterProps) {
  const vertical = orientation === "vertical";
  const down = (e: PointerEvent<HTMLDivElement>) => {
    e.preventDefault();
    const start = vertical ? e.clientX : e.clientY;
    const from = value;
    const move = (m: globalThis.PointerEvent) => onChange(from + direction * ((vertical ? m.clientX : m.clientY) - start));
    const up = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", up);
      document.body.classList.remove("resizing");
    };
    document.body.classList.add("resizing");
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
  };
  const key = (e: KeyboardEvent<HTMLDivElement>) => {
    const grow = vertical ? "ArrowRight" : "ArrowDown";
    const shrink = vertical ? "ArrowLeft" : "ArrowUp";
    const step = e.shiftKey ? 48 : 12;
    if (e.key === grow) onChange(value + direction * step);
    else if (e.key === shrink) onChange(value - direction * step);
    else if (e.key === "Home") onChange(direction === 1 ? min : max);
    else if (e.key === "End") onChange(direction === 1 ? max : min);
    else return;
    e.preventDefault();
  };
  return (
    <div
      role="separator"
      aria-orientation={orientation}
      aria-label={label}
      aria-valuemin={min}
      aria-valuemax={max}
      aria-valuenow={Math.round(value)}
      tabIndex={0}
      className={`splitter ${orientation}`}
      onPointerDown={down}
      onKeyDown={key}
      onDoubleClick={onReset}
      title="Drag to resize, double click to reset"
    />
  );
}

export function InputsToggle({ open, onToggle }: { open: boolean; onToggle: () => void }) {
  const Icon = open ? PanelLeftClose : PanelLeftOpen;
  return (
    <button type="button" className="panel-toggle" onClick={onToggle} aria-label={open ? "Hide the inputs" : "Show the inputs"} aria-expanded={open} title={open ? "Hide the inputs" : "Show the inputs"}>
      <Icon size={16} aria-hidden="true" />
    </button>
  );
}
