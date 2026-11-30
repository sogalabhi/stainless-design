import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { exampleInputs, findExample } from "../projects/examples";
import bendingForces from "../test/fixtures/bending_forces.json";
import { installMockApi, requests } from "../test/mockApi";
import { newProject, type Inputs, type LoadCase, type Project, type View } from "../workspace/model";
import { saveProjects } from "../workspace/persist";
import { Canvas } from "../workspace/Canvas";
import { useRuns } from "../workspace/queries";
import { StoreProvider, useStore } from "../workspace/store";
import { HARDENING_NOTE } from "./StressView";

/** The rolled I of the worked example with every input the three load cases still ask for typed in, as a user would. */
function completeInputs(): Inputs {
  const inputs = exampleInputs(findExample("rolled-i")!);
  return {
    ...inputs,
    deformation: { ...inputs.deformation, r: 12, kSigma: { web: 4, flange: 0.43, stem: null, leg: null } },
    tension: { ...inputs.tension, area: 2848.42 },
    bending: {
      ...inputs.bending,
      axis: "major",
      wEl: 194318,
      wPl: 220640,
      lambdaLT: 0.15,
      kSigma: { web: 23.9, flange: 0.43, stem: null, leg: null },
    },
  };
}

/** The canvas alone with the engine runs of its project: the results panel is not under test here. */
function Harness() {
  const { projects, route } = useStore();
  const project = projects[0];
  const loadCase = route.page === "workspace" ? route.loadCase : "tension";
  useRuns(project);
  return <Canvas project={project} loadCase={loadCase} />;
}

function mount() {
  return render(
    <QueryClientProvider client={new QueryClient()}>
      <StoreProvider>
        <Harness />
      </StoreProvider>
    </QueryClientProvider>,
  );
}

function open(loadCase: LoadCase, view: View, explain = true) {
  const project: Project = { ...newProject("p1", "Rolled I", 1, completeInputs(), "rolled-i"), loadCase, view };
  saveProjects([project]);
  localStorage.setItem("stainless-csm.explain.v1", explain ? "on" : "off");
  window.location.hash = `#/p/p1/${loadCase}/${view}`;
  return mount();
}

const slider = () => screen.getByRole("slider") as HTMLInputElement;
const output = () => document.querySelector(".slider-row output") as HTMLOutputElement;
const tabs = () => within(screen.getByRole("tablist", { name: "View" })).getAllByRole("tab").map((t) => t.textContent);

beforeEach(() => {
  installMockApi();
  localStorage.clear();
});
afterEach(cleanup);

describe("view tabs", () => {
  it("offers each load case the views that apply to it, and combined only the interaction", async () => {
    open("tension", "stress", false);
    await screen.findByLabelText(/The section with its strain and stress/);
    expect(tabs()).toEqual(["Strain · stress", "3D", "Material"]);
    cleanup();
    open("compression", "stress", false);
    await screen.findByLabelText(/The section with its strain and stress/);
    expect(tabs()).toEqual(["Strain · stress", "3D", "Material", "Slenderness"]);
    cleanup();
    open("combined", "interaction", false);
    expect(tabs()).toEqual(["Interaction"]);
    expect(screen.getByText(/The interaction curve is not built yet/)).toBeInTheDocument();
    expect(document.querySelector("#load-slider")).toBeNull();
  });

  it("uses the plain names while Explain is on", async () => {
    open("bending", "stress", true);
    await screen.findByLabelText(/The section with its strain and stress/);
    expect(tabs()).toEqual(["What happens inside", "3D", "Why stainless is stronger", "How far it may strain"]);
  });
});

describe("the strain and stress view", () => {
  it.each([["tension"], ["compression"], ["bending"]] as const)("draws the four panels from the engine's frames: %s", async (loadCase) => {
    const { container } = open(loadCase, "stress");
    const drawing = await screen.findByLabelText(/The section with its strain and stress/);
    for (const heading of ["Strain", "Stress (N/mm²)"]) expect(drawing).toHaveTextContent(heading);
    expect(drawing).toHaveTextContent(/Section/);
    expect(container.querySelector(".st-comp-f, .st-tens-f")).not.toBeNull();
    expect(drawing).toHaveTextContent(/f_?y 210/); // the dashed lines at +-f_y
  });

  it("draws the neutral axis, the two forces and the lever arm in bending (frames recorded with the section's forces)", async () => {
    const plain = globalThis.fetch;
    globalThis.fetch = (async (input: RequestInfo | URL, init?: RequestInit) =>
      String(input).endsWith("/bending")
        ? new Response(JSON.stringify(bendingForces), { status: 200, headers: { "Content-Type": "application/json" } })
        : plain(input, init)) as typeof fetch;
    const { container } = open("bending", "stress");
    const drawing = await screen.findByLabelText(/The section with its strain and stress/);
    expect(drawing).toHaveTextContent("Forces (kN)");
    expect(drawing).toHaveTextContent("neutral axis");
    expect(drawing).toHaveTextContent("lever arm");
    expect(container.querySelectorAll(".st-force-head")).toHaveLength(2);
    expect(drawing).toHaveTextContent(/F_?c = [\d.]+/);
  });

  it("starts at the strain limit; the slider moves the readout and the picture from the engine's frames", async () => {
    const { container } = open("bending", "stress");
    await screen.findByLabelText(/The section with its strain and stress/);
    expect(output().textContent).toMatch(/^15\.0 × first yield, M = [\d.]+ kN·m$/);
    expect(slider().max).toBe("121");
    expect(slider().value).toBe("121");
    expect(container.querySelector(".st-comp-h")).not.toBeNull(); // the hatched part beyond f_y
    fireEvent.change(slider(), { target: { value: "0" } });
    expect(output().textContent).toBe("unloaded, M = 0.0 kN·m");
    expect(container.querySelector(".st-comp-h")).toBeNull();
    fireEvent.change(slider(), { target: { value: "8" } });
    expect(output().textContent).toMatch(/^1\.0\d? × first yield/);
  });

  it("marks unloaded, first yield and limit from the engine's frames", async () => {
    open("compression", "stress");
    await screen.findByLabelText(/The section with its strain and stress/);
    const marks = Array.from(document.querySelectorAll(".slider-row .mark")).map((m) => m.textContent);
    expect(marks).toContain("first yield");
    expect(marks).toContain("limit");
  });

  it("explains the hatching only with Explain on and above 1.5 times first yield", async () => {
    open("bending", "stress", true);
    await screen.findByLabelText(/The section with its strain and stress/);
    expect(screen.getByText(HARDENING_NOTE)).toBeInTheDocument();
    fireEvent.change(slider(), { target: { value: "5" } });
    expect(screen.queryByText(HARDENING_NOTE)).toBeNull();
    cleanup();
    open("bending", "stress", false);
    await screen.findByLabelText(/The section with its strain and stress/);
    expect(screen.queryByText(HARDENING_NOTE)).toBeNull();
  });

  it("says so while the result is not computed", () => {
    const project = newProject("p2", "Empty", 1);
    saveProjects([project]);
    window.location.hash = "#/p/p2/bending/stress";
    mount();
    expect(screen.getByText("The drawing appears when the result is computed.")).toBeInTheDocument();
    expect(document.querySelector("#load-slider")).toBeNull();
  });
});

describe("the 3D view", () => {
  it("is offered for the three load cases and shares the slider (it needs WebGL, which jsdom lacks)", async () => {
    open("bending", "3d");
    expect(await screen.findByText(/needs WebGL/)).toBeInTheDocument();
    expect(output().textContent).toMatch(/^15\.0 × first yield/);
    fireEvent.change(slider(), { target: { value: "0" } });
    expect(output().textContent).toBe("unloaded, M = 0.0 kN·m");
  });
});

describe("the material view", () => {
  it.each([["tension"], ["compression"], ["bending"]] as const)("draws the B.4 curve, the flat line and the dot: %s", async (loadCase) => {
    const { container } = open(loadCase, "material");
    const chart = await screen.findByRole("img", { name: /Stress against strain/ });
    expect(chart).toHaveTextContent("Stainless, B.4 curve");
    expect(chart).toHaveTextContent(/Traditional design: flat at f_?y = 210/);
    await waitFor(() => expect(container.querySelector("circle.dot")).not.toBeNull()); // the curve can arrive before the load case's own answer
    expect(chart).toHaveTextContent(/strain limit, [\d.]+ × first yield/);
    expect(container.querySelector(".gap")).not.toBeNull(); // the hatched gap
  });

  it("moves the dot and its label with the slider", async () => {
    const { container } = open("bending", "material");
    await screen.findByRole("img", { name: /Stress against strain/ });
    await waitFor(() => expect(container.querySelector(".dot-label")).not.toBeNull());
    const label = () => container.querySelector(".dot-label")!.textContent;
    expect(label()).toMatch(/^15\.0 × first yield, [\d.]+ N\/mm²$/);
    const before = container.querySelector("circle.dot")!.getAttribute("cx");
    fireEvent.change(slider(), { target: { value: "0" } });
    expect(label()).toBe("unloaded");
    expect(container.querySelector("circle.dot")!.getAttribute("cx")).not.toBe(before);
  });

  it("asks the engine for the schematic curve on the toggle", async () => {
    const user = userEvent.setup();
    open("tension", "material");
    await screen.findByRole("img", { name: /Stress against strain/ });
    expect(requests.some((r) => r.path.endsWith("/material-model") && (r.body as { graph_view?: string }).graph_view === "true_scale")).toBe(true);
    await user.click(screen.getByRole("button", { name: "Schematic" }));
    await waitFor(() => expect(requests.some((r) => r.path.endsWith("/material-model") && (r.body as { graph_view?: string }).graph_view === "schematic")).toBe(true));
    expect(screen.getByRole("button", { name: "Schematic" })).toHaveAttribute("aria-pressed", "true");
  });
});

describe("the slenderness view", () => {
  it.each([["compression"], ["bending"]] as const)("draws the base curve, the lines, the cap and this section's point: %s", async (loadCase) => {
    const { container } = open(loadCase, "slenderness");
    const chart = await screen.findByRole("img", { name: /allowed strain against the relative slenderness/i });
    expect(chart).toHaveTextContent("0.68");
    expect(chart).toHaveTextContent("1.60");
    expect(chart).toHaveTextContent(/cap = min/);
    expect(chart).toHaveTextContent(/λ_?cs = 0\.\d+/);
    expect(container.querySelector("path.curve")).not.toBeNull();
    expect(container.querySelector("circle.dot")).not.toBeNull();
    expect(screen.getByText(/first branch of the base curve|second branch of the base curve/)).toBeInTheDocument();
    expect(document.querySelector("#load-slider")).toBeNull(); // the slenderness is a property of the section, not of the load
  });
});
