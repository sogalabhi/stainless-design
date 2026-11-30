import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useEffect } from "react";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { ApiError } from "../api/client";
import type { SummaryResponse } from "../api/types";
import { exampleInputs, findExample } from "../projects/examples";
import bending from "../test/fixtures/result_bending.json";
import compression from "../test/fixtures/result_compression.json";
import summary from "../test/fixtures/result_summary.json";
import tension from "../test/fixtures/result_tension.json";
import combinedChs from "../test/fixtures/combined_chs_b28.json";
import combinedIB23 from "../test/fixtures/combined_i_b23.json";
import combinedIOutside from "../test/fixtures/combined_i_outside.json";
import combinedNOver from "../test/fixtures/combined_n_over.json";
import oldTension from "../test/fixtures/tension.json";
import { installMockApi } from "../test/mockApi";
import { Drawer } from "./Drawer";
import { emptyInputs, newProject, type Inputs, type LoadCase, type Project } from "./model";
import { saveProjects } from "./persist";
import { ResultHeader } from "./ResultPanel";
import type { Result, RunRecord } from "./status";
import { StoreProvider, useStore } from "./store";

/** The rolled I with every input the load cases still ask for, as the earlier tests type them. */
function completeInputs(): Inputs {
  const inputs = exampleInputs(findExample("rolled-i")!);
  return {
    ...inputs,
    deformation: { ...inputs.deformation, r: 12, kSigma: { web: 4, flange: 0.43, stem: null, leg: null } },
    tension: { ...inputs.tension, area: 2848.42 },
    bending: { ...inputs.bending, axis: "major", wEl: 194318, wPl: 220640, lambdaLT: 0.15, kSigma: { web: 23.9, flange: 0.43, stem: null, leg: null } },
  };
}

type Setup = { runs?: Partial<Record<LoadCase, RunRecord>>; summary?: unknown };

function Harness({ loadCase, setup }: { loadCase: LoadCase; setup: Setup }) {
  const { projects, setRun, setSummary } = useStore();
  const project = projects[0];
  useEffect(() => {
    for (const [lc, run] of Object.entries(setup.runs ?? {})) setRun(project.id, lc as LoadCase, run);
    setSummary(project.id, (setup.summary ?? null) as SummaryResponse | null);
  }, [project.id, setup, setRun, setSummary]);
  return (
    <>
      <ResultHeader project={project} loadCase={loadCase} />
      <Drawer project={project} loadCase={loadCase} />
    </>
  );
}

const done = (data: unknown): RunRecord => ({ data: data as Result, error: null, fetching: false });
const refused = (message: string): RunRecord => ({ data: null, error: new ApiError(message, "NotApplicableError"), fetching: false });

function mount(loadCase: LoadCase, setup: Setup = {}, explain = true, inputs: Inputs = completeInputs()) {
  const project: Project = { ...newProject("p1", "Rolled I", 1, inputs, "rolled-i"), loadCase };
  saveProjects([project]);
  localStorage.setItem("stainless-csm.explain.v1", explain ? "on" : "off");
  window.location.hash = `#/p/p1/${loadCase}/stress`;
  return render(
    <QueryClientProvider client={new QueryClient()}>
      <StoreProvider>
        <Harness loadCase={loadCase} setup={setup} />
      </StoreProvider>
    </QueryClientProvider>,
  );
}

const header = () => document.querySelector(".result-header") as HTMLElement;
const kn = (n: number) => (n / 1000).toFixed(1);

beforeEach(() => {
  installMockApi();
  localStorage.clear();
});
afterEach(cleanup);

describe("result header", () => {
  it("shows the question, the headline with unit, symbol and clause, the gain and the comparison bar from the response", async () => {
    mount("tension", { runs: { tension: done(tension) } });
    const head = within(header());
    expect(await head.findByText("How much pull can the section carry?")).toBeInTheDocument();
    expect(head.getByLabelText("Headline value")).toHaveTextContent(`${kn(tension.resistance)} kN`);
    expect(head.getByLabelText("Headline value").querySelector(".badge")).toHaveTextContent("B.6.1(1), B.14");
    expect(head.getByText(/more than traditional design/)).toHaveTextContent(`${kn(tension.yield_resistance)} kN`);
    const bar = head.getByRole("img");
    expect(bar).toHaveAttribute("aria-label", expect.stringContaining(`${kn(tension.yield_resistance)} kN`));
    expect(bar).toHaveAttribute("aria-label", expect.stringContaining(`CSM ${kn(tension.resistance)} kN`));
    expect(bar.querySelector(".cmp-trad")).not.toBeNull();
    expect(bar.querySelector(".cmp-extra")).not.toBeNull();
  });

  it("gives the engine's last answer as the why-line, with a link that opens the decision path, only while Explain is on", async () => {
    const user = userEvent.setup();
    const { unmount } = mount("tension", { runs: { tension: done(tension) } });
    const last = tension.decision_path.at(-1)!.answer;
    expect(await screen.findByText(last.slice(0, 20), { exact: false })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "How the rule was chosen" }));
    expect(screen.getByRole("tabpanel")).toHaveTextContent("Step 1");
    unmount();
    mount("tension", { runs: { tension: done(tension) } }, false);
    expect(await screen.findByText("Design resistance")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "How the rule was chosen", hidden: false })).toBeNull();
    expect(header()).not.toHaveTextContent(last.slice(0, 20));
    expect(header().querySelector(".gain")).toHaveTextContent(/on A fy\/γM0/);
  });

  it("bending against M_pl, and compression against A f_y/γ_M0", async () => {
    mount("bending", { runs: { bending: done(bending) } });
    await screen.findByLabelText("Headline value");
    expect(header().querySelector(".gain")).toHaveTextContent(`more than traditional design (${(bending.plastic_moment / 1e6).toFixed(2)} kN·m)`);
    cleanup();
    mount("compression", { runs: { compression: done(compression) } }, false);
    await screen.findByLabelText("Headline value");
    expect(header().querySelector(".gain")).toHaveTextContent(`on A fy/γM0 (${kn(compression.yield_resistance)} kN)`);
  });

  it("dims and says calculating while a new answer is on its way", async () => {
    mount("tension", { runs: { tension: { data: tension as unknown as Result, error: null, fetching: true } } });
    expect(await screen.findByText("calculating…")).toBeInTheDocument();
    expect(header()).toHaveClass("busy");
  });

  it("does not crash on an answer recorded before decision_path and the source fields existed", async () => {
    mount("tension", { runs: { tension: done(oldTension) } });
    expect(await screen.findByLabelText("Headline value")).toHaveTextContent("kN");
    expect(screen.queryByRole("button", { name: "How the rule was chosen", hidden: false })).toBeNull();
    const user = userEvent.setup();
    for (const tab of ["How the rule was chosen", "Key values", "Full working"]) {
      await user.click(screen.getByRole("tab", { name: tab }));
      expect(screen.getByRole("tabpanel")).toBeInTheDocument();
    }
  });
});

describe("status block", () => {
  it("empty project", async () => {
    mount("tension", {}, true, emptyInputs());
    expect(await screen.findByText("Nothing to calculate yet")).toBeInTheDocument();
    expect(screen.getByLabelText("Headline value")).toHaveTextContent("–");
  });

  it("waiting lists what is still to give", async () => {
    const inputs = completeInputs();
    mount("combined", { summary }, true, { ...inputs, combined: { ...inputs.combined, nEd: null, myEd: null } });
    expect(await screen.findByText("Waiting for inputs")).toBeInTheDocument();
    expect(header()).toHaveTextContent(/Still to give: .+/);
  });

  it("not applicable shows the engine's reason", async () => {
    mount("bending", { runs: { bending: refused("Lateral-torsional buckling governs: λ_LT = 0.5 is above 0.4.") } });
    expect(await screen.findByText("Annex B does not apply here")).toBeInTheDocument();
    expect(header()).toHaveTextContent("λLT = 0.5 is above 0.4");
  });

  it("too slender shows the engine's reason", async () => {
    mount("compression", { runs: { compression: refused("The cross-section is too slender for the CSM: λ_cs = 1.9 is above 1.60.") } });
    expect(await screen.findByText("Too slender for the CSM")).toBeInTheDocument();
    expect(header()).toHaveTextContent("above 1.60");
  });

  it("calculating before there is any answer", async () => {
    mount("tension", { runs: { tension: { data: null, error: null, fetching: true } } });
    expect(await screen.findByText("Calculating")).toBeInTheDocument();
  });

  it("carries the scope line of the summary", async () => {
    const user = userEvent.setup();
    mount("compression", { runs: { compression: done(compression) }, summary });
    await user.click(await screen.findByRole("button", { name: /B\.2 scope:/ }));
    expect(screen.getByRole("tabpanel")).toHaveTextContent("Scope of Annex B (B.2)");
  });
});

describe("drawer", () => {
  it("opens a tab on a click and closes it on the second", async () => {
    const user = userEvent.setup();
    mount("tension", { runs: { tension: done(tension) } });
    const tab = await screen.findByRole("tab", { name: "Key values" });
    expect(screen.queryByRole("tabpanel")).toBeNull();
    await user.click(tab);
    expect(screen.getByRole("tabpanel")).toBeInTheDocument();
    await user.click(tab);
    expect(screen.queryByRole("tabpanel")).toBeNull();
  });

  it("decision path: a chain of steps with the answer, the clause, the why-line with Explain on, and a result box", async () => {
    const user = userEvent.setup();
    mount("bending", { runs: { bending: done(bending) } });
    await user.click(await screen.findByRole("tab", { name: "How the rule was chosen" }));
    const panel = screen.getByRole("tabpanel");
    const steps = Array.from(panel.querySelectorAll(".chain-step:not(.result)"));
    expect(steps).toHaveLength(bending.decision_path.length);
    expect(within(panel).getByText("Step 1")).toBeInTheDocument();
    expect(steps[0].querySelector("strong")).toHaveTextContent("Stocky");
    expect(steps[0].querySelector(".badge")).toHaveTextContent(bending.decision_path[0].clause);
    expect(panel.querySelectorAll(".chain-why").length).toBeGreaterThan(0);
    expect(panel.querySelector(".chain-step.result")).toHaveTextContent(`${(bending.design_resistance / 1e6).toFixed(2)} kN·m`);
    cleanup();
    mount("bending", { runs: { bending: done(bending) } }, false);
    await user.click(await screen.findByRole("tab", { name: "Decision path" }));
    expect(screen.getByRole("tabpanel").querySelectorAll(".chain-why")).toHaveLength(0);
  });

  it("key values: symbol, name, value, unit and clause of the engine's own steps, and the gain", async () => {
    const user = userEvent.setup();
    mount("compression", { runs: { compression: done(compression) } });
    await user.click(await screen.findByRole("tab", { name: "Key values" }));
    const rows = Array.from(screen.getByRole("table", { name: "Key values" }).querySelectorAll('[role="row"]'));
    const result = rows.find((r) => r.textContent?.includes("N_csm,Rd") || r.querySelector(".kv-symbol")?.textContent === "Ncsm,Rd")!;
    expect(result).toHaveTextContent(`${(compression.resistance / 1000).toFixed(1)} kN`);
    expect(result.querySelector(".badge")).toHaveTextContent("B.6.2");
    expect(rows.at(-1)).toHaveTextContent("%");
    expect(rows.some((r) => /λ.*cs/.test(r.textContent ?? "") && /web/.test(r.textContent ?? ""))).toBe(true); // the governing plate
  });

  it("key values also lists the scope checks and the notes of the engine", async () => {
    const user = userEvent.setup();
    mount("compression", { runs: { compression: done(compression) }, summary });
    await user.click(await screen.findByRole("tab", { name: "Key values" }));
    const panel = screen.getByRole("tabpanel");
    expect(within(panel).getAllByText("satisfied").length).toBeGreaterThan(0);
    expect(within(panel).getByRole("heading", { name: "Notes" })).toBeInTheDocument();
    expect(panel).toHaveTextContent(compression.notes[0].slice(0, 30));
  });

  it("full working: one row per trace step with the numbers and the source", async () => {
    const user = userEvent.setup();
    mount("tension", { runs: { tension: done(tension) } });
    await user.click(await screen.findByRole("tab", { name: "Full working" }));
    const rows = within(screen.getByRole("tabpanel")).getAllByRole("row");
    expect(rows).toHaveLength(tension.trace.length + 1); // and the head
    const last = rows.at(-1)!;
    expect(last).toHaveTextContent(tension.trace.at(-1)!.latex); // KaTeX keeps the TeX in its MathML annotation
    expect(last).toHaveTextContent(tension.trace.at(-1)!.source.citation);
  });

  it("click a key value: Full working opens at that step and marks it", async () => {
    const user = userEvent.setup();
    mount("tension", { runs: { tension: done(tension) } });
    await user.click(await screen.findByRole("tab", { name: "Key values" }));
    await user.click(screen.getByRole("button", { name: "Show the working of f_csm,t" }));
    expect(screen.getByRole("tab", { name: "Full working" })).toHaveAttribute("aria-selected", "true");
    const picked = document.querySelector('tr[aria-current="true"]')!;
    expect(picked).toHaveTextContent("f_csm,t".replace("_", ""));
    expect(picked).toHaveClass("picked");
  });
});

describe("the combined load case", () => {
  it("shows the verdict instead of a resistance, with the criterion and no traditional bar", async () => {
    mount("combined", { runs: { combined: done(combinedIB23) } });
    const head = await screen.findByLabelText("Headline value");
    expect(head).toHaveTextContent("Satisfied");
    expect(head).toHaveTextContent(/criterion 0\.0786 \(limit 1\)/);
    expect(head).toHaveClass("ok");
    expect(header()).toHaveTextContent(/Annex B criterion alone/);
    expect(header()).toHaveTextContent(/Member buckling \(8\.3\) is outside Annex B/);
    expect(document.querySelector(".cmp")).toBeNull();
  });

  it("says not satisfied in the warning colour when the criterion is above 1", async () => {
    mount("combined", { runs: { combined: done(combinedIOutside) } });
    const head = await screen.findByLabelText("Headline value");
    expect(head).toHaveTextContent("Not satisfied");
    expect(head).toHaveClass("bad");
    expect(head).toHaveTextContent(/criterion 1\.24/);
  });

  it("gives the engine's reason where n_csm is 1 or more, with n_csm as the measure", async () => {
    mount("combined", { runs: { combined: done(combinedNOver) } });
    const head = await screen.findByLabelText("Headline value");
    expect(head).toHaveTextContent("Not satisfied");
    expect(head).toHaveTextContent(/ncsm 1\.5/);
    expect(header()).toHaveTextContent(/axial force alone reaches/);
  });

  it("lists n_csm, a, both M_N values, both alphas, the criterion used and the criterion in Key values", async () => {
    const user = userEvent.setup();
    mount("combined", { runs: { combined: done(combinedIB23) } });
    await user.click(await screen.findByRole("tab", { name: "Key values" }));
    const grid = screen.getByRole("table", { name: "Key values" });
    const symbols = within(grid).getAllByRole("row").map((r) => r.querySelector(".kv-symbol")!.textContent);
    expect(symbols).toEqual(["ncsm", "a", "MN,csm,y,Rd", "MN,csm,z,Rd", "αcsm,y", "αcsm,z", "criterion (B.23)", "formula"]);
    expect(within(grid).getByText("B.23", { selector: ".kv-value" })).toBeInTheDocument();
  });

  it("lists the tube's values for a circular hollow section (B.28)", async () => {
    const user = userEvent.setup();
    mount("combined", { runs: { combined: done(combinedChs) } });
    await user.click(await screen.findByRole("tab", { name: "Key values" }));
    const grid = screen.getByRole("table", { name: "Key values" });
    const symbols = within(grid).getAllByRole("row").map((r) => r.querySelector(".kv-symbol")!.textContent);
    expect(symbols).toEqual(["ncsm", "MN,csm,Rd", "criterion (B.28)", "formula"]);
  });

  it("shows the decision path of the response and ends in the verdict", async () => {
    const user = userEvent.setup();
    mount("combined", { runs: { combined: done(combinedIB23) } });
    await user.click(await screen.findByRole("tab", { name: "How the rule was chosen" }));
    expect(document.querySelectorAll(".chain-step").length).toBe(combinedIB23.decision_path.length + 1);
    expect(document.querySelector(".chain-step.result")).toHaveTextContent("Satisfied");
  });

  it("renders the formulas of the full working with KaTeX and falls back to the text where there is no latex", async () => {
    const user = userEvent.setup();
    const bare = { ...combinedIB23, trace: combinedIB23.trace.map((t, i) => (i === combinedIB23.trace.length - 1 ? { ...t, latex: "" } : t)) };
    mount("combined", { runs: { combined: done(bare) } });
    await user.click(await screen.findByRole("tab", { name: "Full working" }));
    const rows = within(screen.getByRole("tabpanel")).getAllByRole("row");
    expect(rows[1].querySelector(".katex")).not.toBeNull();
    expect(rows.at(-1)!.querySelector(".katex")).toBeNull();
    expect(rows.at(-1)).toHaveTextContent(/criterion/);
  });
});
