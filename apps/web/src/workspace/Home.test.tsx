import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { formatKn, formatKnM, formatPercentOne } from "../lib/format";
import bending from "../test/fixtures/result_bending.json";
import compression from "../test/fixtures/result_compression.json";
import tension from "../test/fixtures/result_tension.json";
import deformation from "../test/fixtures/deformation_template.json";
import material from "../test/fixtures/material.json";
import { installMockApi, requests } from "../test/mockApi";
import { StoreProvider } from "./store";
import { WorkspaceApp } from "./WorkspaceApp";

const json = (data: unknown, status = 200) => new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json" } });

/** The recorded answers of the current API for the rolled I of the reference example, on top of the older mock. */
function installFixtures(failing?: string) {
  installMockApi();
  const base = globalThis.fetch;
  globalThis.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const path = String(input);
    requests.push({ path, body: init?.body ? JSON.parse(String(init.body)) : null });
    if (failing && path.endsWith(failing)) return json({ detail: "The engine is not reachable." }, 503);
    if (path.endsWith("/tension")) return json(tension);
    if (path.endsWith("/compression")) return json(compression);
    if (path.endsWith("/bending")) return json(bending);
    if (path.endsWith("/deformation-capacity")) return json(deformation);
    if (path.endsWith("/material-model")) return json(material);
    requests.pop();
    return base(input, init);
  }) as typeof fetch;
}

function mount() {
  return render(
    <QueryClientProvider client={new QueryClient()}>
      <StoreProvider>
        <WorkspaceApp />
      </StoreProvider>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  localStorage.clear();
  window.location.hash = "#/";
});
afterEach(cleanup);

describe("Home story", () => {
  it("has the two parts under their own headings, one h1, and keeps the lists", async () => {
    installFixtures();
    mount();
    expect(screen.getAllByRole("heading", { level: 1 })).toHaveLength(1);
    expect(screen.getByRole("heading", { level: 2, name: "Why stainless steel" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 2, name: "Why the continuous strength method" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 2, name: "Examples" })).toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: "Open a copy" }).length).toBeGreaterThan(0);
    expect(await screen.findByRole("img", { name: /rounded CSM curve/ })).toBeInTheDocument();
  });

  it("says it is calculating, then shows the engine's values and nothing else", async () => {
    installFixtures();
    mount();
    expect(screen.getByRole("status")).toHaveTextContent("Calculating the reference section");
    const table = await screen.findByRole("table", { name: /traditional design against the CSM/ });
    const row = (name: string) => within(table).getByRole("rowheader", { name }).closest("tr") as HTMLElement;
    await within(row("Tension")).findByText(new RegExp(`${formatKn(tension.resistance)} kN`));
    expect(row("Tension")).toHaveTextContent(`${formatKn(tension.yield_resistance)} kN`);
    expect(row("Tension")).toHaveTextContent(`+${formatPercentOne(tension.above_yield)}`);
    expect(row("Compression")).toHaveTextContent(`${formatKn(compression.resistance)} kN`);
    expect(row("Compression")).toHaveTextContent(`+${formatPercentOne(compression.above_yield)}`);
    expect(row("Bending")).toHaveTextContent(`${formatKnM(bending.design_resistance)} kN·m`);
    expect(row("Bending")).toHaveTextContent(`+${formatPercentOne(bending.above_plastic)}`);
    expect(screen.queryByRole("status")).toBeNull();
    // the limits quoted come from the engine's strain limit, f_y from the material answer
    expect(screen.getByText(new RegExp(`= ${deformation.strain_limit.switch.toFixed(2)} the allowed strain`))).toBeInTheDocument();
    expect(screen.getByText(new RegExp(`= ${material.material.fy} N/mm²`))).toBeInTheDocument();
    // the requests are those of the rolled I example, asked once each
    const paths = requests.map((r) => r.path.replace(/^.*\/api\/v1/, ""));
    for (const p of ["/material-model", "/tension", "/compression", "/bending", "/deformation-capacity"]) expect(paths.filter((x) => x === p)).toHaveLength(1);
    expect(requests.find((r) => r.path.endsWith("/material-model"))?.body).toMatchObject({ graph_view: "true_scale" });
  });

  it("gives a plain error line when the API is down and still shows the lists", async () => {
    installFixtures("/tension");
    mount();
    expect(await screen.findByRole("alert")).toHaveTextContent(/could not be calculated/);
    // what did arrive is still shown, and the row that failed says so instead of a number
    const table = await screen.findByRole("table");
    expect(within(table).getByRole("rowheader", { name: "Tension" }).closest("tr")).toHaveTextContent("no result");
    expect(screen.getByRole("heading", { level: 2, name: "Examples" })).toBeInTheDocument();
  });

  it("opens this section as a copy of the example, or starts an empty project", async () => {
    installFixtures();
    const user = userEvent.setup();
    mount();
    await user.click(screen.getByRole("button", { name: "Open this section as a project" }));
    expect(window.location.hash).toMatch(/^#\/p\//);
    expect(document.querySelector<HTMLInputElement>(`[data-field="E"] input`)).toHaveValue(200000);
    const saved = JSON.parse(localStorage.getItem("stainless-csm.projects.v1")!);
    expect(saved).toHaveLength(1);
    expect(saved[0].exampleId).toBe("rolled-i");
    cleanup();
    window.location.hash = "#/";
    mount();
    await user.click(screen.getByRole("button", { name: "Start an empty project" }));
    expect(screen.getByText("Nothing to calculate yet")).toBeInTheDocument();
    expect(JSON.parse(localStorage.getItem("stainless-csm.projects.v1")!)).toHaveLength(2);
  });
});
