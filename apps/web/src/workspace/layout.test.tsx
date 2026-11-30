import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { INPUTS_MAX, INPUTS_MIN, Splitter, clamp, loadLayout } from "./layout";

function storage(value: string | null): Storage {
  return { getItem: () => value } as unknown as Storage;
}

describe("layout", () => {
  it("falls back to the defaults for missing or broken storage", () => {
    expect(loadLayout(storage(null)).inputs).toBe(300);
    expect(loadLayout(storage("{not json")).drawer).toBe(260);
  });

  it("keeps a stored width inside its limits", () => {
    expect(loadLayout(storage(JSON.stringify({ inputs: 9000, inputsOpen: false, drawer: 10 })))).toEqual({ inputs: INPUTS_MAX, inputsOpen: false, drawer: 120 });
    expect(clamp(1, INPUTS_MIN, INPUTS_MAX)).toBe(INPUTS_MIN);
  });
});

describe("Splitter", () => {
  it("moves with the arrow keys and resets on double click", () => {
    const onChange = vi.fn();
    const onReset = vi.fn();
    render(<Splitter orientation="vertical" label="Width" value={300} min={240} max={560} direction={1} onChange={onChange} onReset={onReset} />);
    const bar = screen.getByRole("separator", { name: "Width" });
    fireEvent.keyDown(bar, { key: "ArrowRight" });
    expect(onChange).toHaveBeenLastCalledWith(312);
    fireEvent.keyDown(bar, { key: "ArrowLeft", shiftKey: true });
    expect(onChange).toHaveBeenLastCalledWith(252);
    fireEvent.doubleClick(bar);
    expect(onReset).toHaveBeenCalled();
  });

  it("grows a bottom panel when moved up", () => {
    const onChange = vi.fn();
    render(<Splitter orientation="horizontal" label="Height" value={260} min={120} max={600} direction={-1} onChange={onChange} onReset={() => {}} />);
    fireEvent.keyDown(screen.getByRole("separator"), { key: "ArrowUp" });
    expect(onChange).toHaveBeenLastCalledWith(272);
  });
});
