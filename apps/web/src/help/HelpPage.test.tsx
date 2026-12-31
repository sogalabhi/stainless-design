import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import symbols from "../test/fixtures/symbols.json";
import { installMockApi } from "../test/mockApi";
import { StoreProvider } from "../workspace/store";
import { DIAGRAMS } from "./diagrams";
import { HelpPage } from "./HelpPage";

function renderHelp() {
  return render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <StoreProvider>
        <HelpPage />
      </StoreProvider>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  installMockApi();
  localStorage.clear();
});
afterEach(cleanup);

async function openTopic(name: string) {
  const user = userEvent.setup();
  await user.click(screen.getByRole("tab", { name }));
  return user;
}

describe("Help page", () => {
  it("starts with what the CSM is and its four steps, with sketches", () => {
    renderHelp();
    expect(screen.getByRole("heading", { name: /Continuous Strength Method is/ })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "The idea in four steps" })).toBeInTheDocument();
    expect(screen.getAllByRole("img").length).toBeGreaterThanOrEqual(2);
    expect(screen.getAllByText(/Concept, not to scale/).length).toBeGreaterThanOrEqual(2);
  });

  it("offers every topic", () => {
    renderHelp();
    const tabs = within(screen.getByRole("tablist", { name: "Topic" })).getAllByRole("tab").map((t) => t.textContent);
    expect(tabs).toEqual(["What the CSM is", "Using the workspace", "Buckling and bending", "Why not IS 800", "Modules", "Sign convention", "Symbols", "What is not built"]);
  });

  it("describes the workspace as it is: views, drawer, Explain, resizing, the slider", async () => {
    renderHelp();
    await openTopic("Using the workspace");
    for (const word of ["Inputs column", "Result header", "Canvas views", "Load slider", "Drawer", "Explain switch", "Resizing", "Decision path", "Full working", "double click"]) {
      expect(screen.getAllByText(new RegExp(word)).length).toBeGreaterThan(0);
    }
    expect(screen.queryByText(/Dock|Stage tab|Visualise/)).toBeNull();
  });

  it("says what is not built", async () => {
    renderHelp();
    await openTopic("What is not built");
    const body = screen.getByRole("tabpanel");
    expect(body).toHaveTextContent("Buckling mode split (G/D/L/O)");
    expect(body).not.toHaveTextContent("The finite strip value is not available"); // built: B.5.2(2) through pyCUFSM
    expect(body).not.toHaveTextContent("Neutral axis at an angle"); // built: the equilibrium axis of an angle (G2)
    expect(body).toHaveTextContent("Member buckling (8.3)");
    expect(body).toHaveTextContent("Shear");
  });

  it("explains why this code and not IS 800, with a table and a check-your-copy note", async () => {
    renderHelp();
    await openTopic("Why not IS 800");
    const table = screen.getByRole("table");
    expect(within(table).getByRole("columnheader", { name: /IS 800/ })).toBeInTheDocument();
    expect(within(table).getByText("Strain hardening")).toBeInTheDocument();
    expect(screen.getByText(/Compare with your own copies/)).toBeInTheDocument();
  });

  it("explains buckling and bending, with the neutral axis sketch", async () => {
    renderHelp();
    await openTopic("Buckling and bending");
    for (const name of ["Overall buckling", "Local buckling", "Plastic bending"]) expect(screen.getAllByText(name).length).toBeGreaterThan(0);
    expect(screen.getByRole("img", { name: /Moment against rotation/ })).toBeInTheDocument();
    expect(screen.getByRole("img", { name: /plastic neutral axis and the lower CSM neutral axis/ })).toBeInTheDocument();
  });

  it("describes all the modules without pointing at screens that are gone", async () => {
    renderHelp();
    await openTopic("Modules");
    for (const name of [/1 · Material/, /2 · Tension/, /3 · Deformation capacity/, /4 · Compression \(B\.6\.2\)/, /5 · Bending \(B\.6\.3\)/]) {
      expect(screen.getByRole("heading", { name })).toBeInTheDocument();
    }
    expect(screen.queryByText(/Reading the chart/)).toBeNull();
  });

  it("covers the sign convention", async () => {
    renderHelp();
    await openTopic("Sign convention");
    expect(screen.getByText(/How this tool uses it/)).toBeInTheDocument();
  });

  it("lists every symbol, filters by search and shows the detail and sketch when opened", async () => {
    renderHelp();
    const user = await openTopic("Symbols");
    expect(await screen.findByText(`${symbols.length} of ${symbols.length} symbols`)).toBeInTheDocument();
    await user.type(screen.getByLabelText("Search symbols"), "ductility cap");
    const shown = await screen.findByText(/^\d+ of \d+ symbols$/);
    expect(Number(shown.textContent?.split(" ")[0])).toBeLessThan(symbols.length);
    const card = screen.getByText("Ductility cap").closest("details")!;
    await user.click(within(card).getByText("Ductility cap"));
    expect(within(card).getByRole("img")).toBeInTheDocument();
  });

  it("has a sketch for every diagram name the glossary uses", () => {
    const names = new Set((symbols as { diagram: string | null }[]).map((entry) => entry.diagram));
    names.delete(null);
    for (const name of names) expect(DIAGRAMS).toHaveProperty(name as string);
  });
});
