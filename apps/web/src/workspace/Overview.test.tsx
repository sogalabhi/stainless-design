import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { formatKnM } from "../lib/format";
import { exampleInputs, findExample } from "../projects/examples";
import combinedIB23 from "../test/fixtures/combined_i_b23.json";
import bending from "../test/fixtures/result_bending.json";
import compression from "../test/fixtures/result_compression.json";
import summary from "../test/fixtures/result_summary.json";
import tension from "../test/fixtures/result_tension.json";
import { installMockApi } from "../test/mockApi";
import { emptyInputs, newProject, type Inputs } from "./model";
import { saveProjects } from "./persist";
import { StoreProvider } from "./store";
import { WorkspaceApp } from "./WorkspaceApp";

const json = (data: unknown, status = 200) => new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json" } });

/** The recorded answers of the current API for the rolled I, on top of the older mock (which serves the rest). */
function installFixtures() {
  installMockApi();
  const base = globalThis.fetch;
  globalThis.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const path = String(input);
    if (path.endsWith("/tension")) return json(tension);
    if (path.endsWith("/compression")) return json(compression);
    if (path.endsWith("/bending")) return json(bending);
    if (path.endsWith("/combined")) return json(combinedIB23);
    if (path.endsWith("/summary")) return json(summary);
    return base(input, init);
  }) as typeof fetch;
}

function completeInputs(): Inputs {
  const inputs = exampleInputs(findExample("rolled-i")!);
  return {
    ...inputs,
    deformation: { ...inputs.deformation, r: 12, kSigma: { web: 4, flange: 0.43, stem: null, leg: null } },
    tension: { ...inputs.tension, area: 2848.42 },
    bending: { ...inputs.bending, axis: "major", wEl: 194318, wPl: 220640, lambdaLT: 0.15, kSigma: { web: 23.9, flange: 0.43, stem: null, leg: null } },
  };
}

function mount(inputs: Inputs) {
  saveProjects([newProject("p1", "Rolled I", 1, inputs, "rolled-i")]);
  window.location.hash = "#/p/p1/overview";
  return render(
    <QueryClientProvider client={new QueryClient()}>
      <StoreProvider>
        <WorkspaceApp />
      </StoreProvider>
    </QueryClientProvider>,
  );
}

const kn = (n: number) => (n / 1000).toFixed(1);
const row = (name: string) => within(screen.getByRole("heading", { name: "Resistances" }).closest("section")!).getByRole("rowheader", { name }).closest("tr") as HTMLElement;

beforeEach(() => {
  installFixtures();
  localStorage.clear();
});
afterEach(cleanup);

describe("Overview", () => {
  it("has a row per load case with the engine's values, the traditional value and the gain", async () => {
    mount(completeInputs());
    expect(await screen.findByRole("heading", { name: "Rolled I", level: 1 })).toBeInTheDocument();
    const t = row("Tension");
    expect(await within(t).findByText(`${kn(tension.resistance)} kN`)).toBeInTheDocument();
    expect(t).toHaveTextContent(`${kn(tension.yield_resistance)} kN`);
    expect(t).toHaveTextContent(/\+\d+\.\d %/);
    expect(t).toHaveTextContent("computed");
    expect(await within(row("Compression")).findByText(`${kn(compression.resistance)} kN`)).toBeInTheDocument();
    expect(await within(row("Bending")).findByText(`${formatKnM(bending.design_resistance)} kN·m`)).toBeInTheDocument();
    const combined = row("Combined");
    expect(await within(combined).findByText(/Satisfied|Not satisfied/)).toBeInTheDocument();
  }, 20000);

  it("lists the inputs as entered, with units, and the working of each computed case", async () => {
    mount(completeInputs());
    const inputs = screen.getByRole("heading", { name: "Inputs" }).closest("section")!;
    expect(within(inputs).getByText("1.4301")).toBeInTheDocument();
    expect(within(inputs).getAllByText("N/mm²").length).toBeGreaterThan(0);
    expect(within(inputs).getByText("2848.42")).toBeInTheDocument();
    expect(await screen.findByRole("heading", { name: "Full working: tension" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Full working: compression" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Full working: bending" })).toBeInTheDocument();
  });

  it("prints with the Print button", async () => {
    const print = vi.fn();
    window.print = print;
    const user = userEvent.setup();
    mount(completeInputs());
    await user.click(screen.getByRole("button", { name: /Print/ }));
    expect(print).toHaveBeenCalledTimes(1);
  });

  it("always says where σ_cr,cs comes from, and mentions the B.6.3.3 approximation only when the axis is used", async () => {
    const first = mount(completeInputs());
    const notes = screen.getByRole("heading", { name: "Notes" }).closest("section")!;
    expect(notes).toHaveTextContent("σcr,cs is from the plate formula B.9; the finite strip value is not available in this website");
    expect(notes).not.toHaveTextContent(/mid-distance approximation/i);
    first.unmount();
    const inputs = completeInputs();
    mount({ ...inputs, bending: { ...inputs.bending, symmetric: false } });
    expect(screen.getByRole("heading", { name: "Notes" }).closest("section")).toHaveTextContent(/mid-distance approximation of B\.6\.3\.3\(3\) used/i);
  });

  it("shows the scope checks in words", async () => {
    mount(completeInputs());
    const scope = (await screen.findByRole("heading", { name: /Scope of Annex B/ })).closest("section")!;
    expect(await within(scope).findAllByText(/satisfied|not checked/)).not.toHaveLength(0);
  });

  it("says plainly that a load case has no result yet, and invents nothing", () => {
    mount(emptyInputs());
    for (const name of ["Tension", "Compression", "Bending", "Combined"]) {
      expect(row(name)).toHaveTextContent("No result yet");
      expect(row(name)).toHaveTextContent("waiting");
    }
    expect(screen.getByText("Nothing has been entered in this project.")).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: /Full working/ })).toBeNull();
  });
});
