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
import { SlendernessChart } from "./SlendernessView";
import deformationFixture from "../test/fixtures/deformation.json";
import type { DeformationResponse } from "../api/types";
import combinedB24 from "../test/fixtures/combined_b24.json";
import combinedChs from "../test/fixtures/combined_chs_b28.json";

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
  const { selectStep } = useStore();
  return (
    <>
      <Canvas project={project} loadCase={loadCase} />
      <button type="button" hidden data-testid="pick-f_csm" onClick={() => selectStep("f_csm")} />
      <button type="button" hidden data-testid="pick-eps_csm" onClick={() => selectStep("ε_csm/ε_y")} />
      <button type="button" hidden data-testid="pick-other" onClick={() => selectStep("A")} />
    </>
  );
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
  it("offers each load case the views that apply to it; combined has the interaction and the material", async () => {
    open("tension", "stress", false);
    await screen.findByLabelText(/The section with its strain and stress/);
    expect(tabs()).toEqual(["Strain · stress", "3D", "Material"]);
    cleanup();
    open("compression", "stress", false);
    await screen.findByLabelText(/The section with its strain and stress/);
    expect(tabs()).toEqual(["Strain · stress", "3D", "Material", "Slenderness"]);
    cleanup();
    open("combined", "interaction", false);
    expect(tabs()).toEqual(["Interaction", "Material"]);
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

/** jsdom has no layout: give the svg a box so the pointer maps onto the plot (960 wide viewBox, drawn 960 px wide). */
function hoverAt(chart: Element, fraction: number, left: number, right: number) {
  (chart as SVGSVGElement).getBoundingClientRect = () => ({ left: 0, top: 0, width: 960, height: 440, right: 960, bottom: 440, x: 0, y: 0, toJSON: () => ({}) });
  fireEvent.pointerMove(chart, { clientX: left + fraction * (960 - left - right), clientY: 100 });
}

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

  it("reads both curves where the pointer is", async () => {
    const { container } = open("bending", "material");
    const chart = await screen.findByRole("img", { name: /Stress against strain/ });
    expect(screen.getByText("Move over the chart to read the curves.")).toBeInTheDocument();
    hoverAt(chart, 0.5, 64, 190);
    await waitFor(() => expect(container.querySelector(".hover-line")).not.toBeNull());
    expect(chart).toHaveTextContent(/stainless [\d.]+ N\/mm², traditional [\d.]+ N\/mm²/);
    expect(container.querySelector(".hover-readout")).toHaveTextContent(/stainless [\d.]+ N\/mm², traditional [\d.]+ N\/mm²/);
    expect(chart).toHaveTextContent(/[\d.]+ × the traditional stress/); // how many times the flat f_y line, at each point
    fireEvent.pointerLeave(chart);
    expect(container.querySelector(".hover-line")).toBeNull();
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

  it("reads the allowed strain where the pointer is, and says when there is none", async () => {
    const { container } = open("compression", "slenderness");
    const chart = await screen.findByRole("img", { name: /allowed strain against the relative slenderness/i });
    hoverAt(chart, 0.2, 64, 24);
    await waitFor(() => expect(container.querySelector(".hover-line")).not.toBeNull());
    expect(container.querySelector(".hover-readout")).toHaveTextContent(/allowed strain ε_?csm\/ε_?y = [\d.]+/);
    hoverAt(chart, 0.99, 64, 24);
    await waitFor(() => expect(container.querySelector(".hover-readout")).toHaveTextContent(/no strain limit/));
  });
});

/** The combined answer the next request of the mock returns, for the cases the mock does not pick on its own. */
function answer(data: unknown) {
  const plain = globalThis.fetch;
  globalThis.fetch = (async (input: RequestInfo | URL, init?: RequestInit) =>
    String(input).endsWith("/combined")
      ? new Response(JSON.stringify(data), { status: 200, headers: { "Content-Type": "application/json" } })
      : plain(input, init)) as typeof fetch;
}

const points = (testId: string) => document.querySelector(`[data-testid="${testId}"]`) as SVGRectElement | null;

describe("the interaction view", () => {
  it("draws the engine's curve with the design point inside, in green, in kN and kN·m (rolled I, B.23)", async () => {
    const { container } = open("combined", "interaction", false);
    const chart = await screen.findByRole("img", { name: /About y-y/ });
    expect(chart).toHaveTextContent("B.25");
    expect(chart).toHaveTextContent("Axial force N, kN");
    expect(chart).toHaveTextContent(/Moment resistance M_?N,y, kN·m/);
    // N_Ed 200 kN and M_y,Ed 10 kN m are the example's; the dot stands at them and is inside
    expect(points("design-point-y")!.getAttribute("data-inside")).toBe("true");
    expect(points("design-point-contour")!.getAttribute("data-inside")).toBe("true");
    expect(points("design-point-contour")!.getAttribute("class")).toContain("ok");
    expect(container.querySelectorAll("path.curve").length).toBe(3); // y, z, and the B.23 contour
    expect(screen.getByText(/Satisfied/)).toBeInTheDocument();
    expect(screen.getByText(/Annex B criterion alone/)).toBeInTheDocument(); // not member buckling
    expect(screen.getByText(/Formula used, B\.23/)).toBeInTheDocument();
  });

  it("puts the design point outside, in red, when the criterion is not met", async () => {
    const inputs = completeInputs();
    const project = newProject("p1", "Rolled I", 1, { ...inputs, combined: { ...inputs.combined, myEd: 45 } }, "rolled-i");
    saveProjects([{ ...project, loadCase: "combined", view: "interaction" }]);
    localStorage.setItem("stainless-csm.explain.v1", "off");
    window.location.hash = "#/p/p1/combined/interaction";
    mount();
    await screen.findByRole("img", { name: /Biaxial bending/ });
    expect(points("design-point-contour")!.getAttribute("data-inside")).toBe("false");
    expect(points("design-point-contour")!.getAttribute("class")).toContain("bad");
    expect(screen.getByText(/Not satisfied/)).toBeInTheDocument();
  });

  it("reads the nearest curve point on hover", async () => {
    open("combined", "interaction", false);
    const chart = await screen.findByRole("img", { name: /About y-y/ });
    expect(screen.getByText("Hover a curve to read a point.")).toBeInTheDocument();
    chart.getBoundingClientRect = () => ({ left: 0, top: 0, width: 440, height: 360, right: 440, bottom: 360, x: 0, y: 0, toJSON: () => ({}) });
    fireEvent.mouseMove(chart, { clientX: 62, clientY: 40 }); // the left edge of the plot: N = 0
    const readout = document.querySelector(".ix-readout")!.textContent!;
    expect(readout).toMatch(/^B\.25: N = 0 kN, M_N,y = \d/);
    fireEvent.mouseLeave(chart);
    expect(screen.getByText("Hover a curve to read a point.")).toBeInTheDocument();
  });

  it("draws both curves of a circular tube and says which one is used (B.28 and B.29)", async () => {
    answer(combinedChs);
    const { container } = open("combined", "interaction", false);
    const chart = await screen.findByRole("img", { name: /Axial force and moment/ });
    expect(chart).toHaveTextContent("B.28, used");
    expect(chart).toHaveTextContent("B.29");
    expect(container.querySelectorAll("path.curve")).toHaveLength(1);
    expect(container.querySelectorAll("path.classic")).toHaveLength(1);
    expect(points("design-point-tube")!.getAttribute("data-inside")).toBe("true");
  });

  it("adds up the ratios where the engine returns no curve (B.24)", async () => {
    answer(combinedB24);
    open("combined", "interaction", false);
    await screen.findByRole("img", { name: /ratios of the linear sum/ });
    expect(screen.getByText(/returns no curve/)).toBeInTheDocument();
    expect(points("design-point-sum")!.getAttribute("data-inside")).toBe("true");
  });

  it("shows the engine's reason where n_csm is 1 or more", async () => {
    const over = (await import("../test/fixtures/combined_n_over.json")).default;
    answer(over);
    open("combined", "interaction", false);
    expect(await screen.findByText(/alone reaches N_?csm,Rd|axial force alone reaches/)).toBeInTheDocument();
    expect(screen.getByText(/Not satisfied/)).toBeInTheDocument();
  });

  it("says so while the combined case waits for inputs", () => {
    const project = { ...newProject("p3", "Empty", 1), loadCase: "combined" as const, view: "interaction" as const };
    saveProjects([project]);
    window.location.hash = "#/p/p3/combined/interaction";
    mount();
    expect(screen.getByText(/appear when the combined load case is calculated/)).toBeInTheDocument();
  });

  it("offers the material curve for combined, without the strain slider", async () => {
    const user = userEvent.setup();
    open("combined", "interaction", false);
    await screen.findByRole("img", { name: /About y-y/ });
    await user.click(screen.getByRole("tab", { name: "Material" }));
    expect(await screen.findByRole("img", { name: /Stress against strain/ })).toBeInTheDocument();
    expect(document.querySelector("#load-slider")).toBeNull();
  });
});

describe("a clicked key value lights its quantity on the material view", () => {
  it("lights the strain limit for ε_csm and the stress for f_csm, and nothing for another value", async () => {
    const { container } = open("tension", "material");
    await screen.findByRole("img", { name: /Stress against strain/ });
    await waitFor(() => expect(container.querySelector("circle.dot")).not.toBeNull());
    expect(container.querySelector(".lit")).toBeNull();
    fireEvent.click(screen.getByTestId("pick-eps_csm"));
    expect(container.querySelector("path.limit.lit")).not.toBeNull();
    expect(container.querySelectorAll("text.lit")).toHaveLength(1);
    fireEvent.click(screen.getByTestId("pick-f_csm"));
    expect(container.querySelectorAll("path.limit.lit")).toHaveLength(1); // the horizontal line at f_csm; the strain limit is no longer lit
    expect(container.textContent).toMatch(/f_?csm = [\d.]+ N\/mm²/);
    fireEvent.click(screen.getByTestId("pick-other"));
    expect(container.querySelector(".lit")).toBeNull();
  });
});


describe("the branch of the base curve", () => {
  it("cites Formula B.6 for a section of flat plates and B.7 for a circular hollow section, whichever branch", () => {
    const plates = deformationFixture as unknown as DeformationResponse;
    const { unmount } = render(<SlendernessChart answer={plates} />);
    expect(screen.getByText(/branch of the base curve \(B\.6\)/)).toBeInTheDocument();
    unmount();
    render(<SlendernessChart answer={{ ...plates, family: "circular_hollow" }} />);
    expect(screen.getByText(/branch of the base curve \(B\.7\)/)).toBeInTheDocument();
  });
});
