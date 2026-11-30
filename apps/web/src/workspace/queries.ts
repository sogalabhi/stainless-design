import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useEffect, useMemo, useRef } from "react";
import { api } from "../api/client";
import { useDebounced } from "../lib/hooks";
import type { CustomPropertiesRequest, GraphView, SectionPropertiesRequest, SectionPropertiesResponse } from "../api/types";
import {
  customPropertiesRequest,
  deformationRequest,
  missingCustomPropertyItems,
  missingPropertyItems,
  propertiesRequest,
  type DeformationFormState,
} from "../lib/geometry";
import type { MissingItem } from "../lib/inputs";
import { withBendingStress } from "../lib/bending";
import { materialInput } from "../lib/material";
import { LOAD_CASES, type Inputs, type LoadCase, type Project } from "./model";
import { buildRequest, buildSummary, noHints, type EngineHints } from "./requests";
import { emptyRun, loadStatus, type LoadStatus, type Result, type RunRecord } from "./status";
import { useStore } from "./store";

/** Table 5.1 grades. */
export function useGrades() {
  return useQuery({ queryKey: ["grades"], queryFn: () => api.grades(), staleTime: Infinity });
}

/** Table 8.3 member types, for the optional member step. */
export function useMemberTypes() {
  return useQuery({ queryKey: ["member-types"], queryFn: () => api.memberTypes(), staleTime: Infinity });
}

/** Fields the engine's last answer made necessary: B.6.3.3 inputs when it says the section is not symmetric about the axis. */
export function hintsFrom(bending: RunRecord | undefined): EngineHints {
  if (!bending) return noHints;
  const data = bending.data as { symmetry_used?: boolean | null } | null;
  const neutralAxis = data?.symmetry_used === false || (bending.error !== null && /B\.6\.3\.3/.test(bending.error.message));
  return { neutralAxis };
}

/**
 * The hint follows the last settled bending answer. While a request is in flight the record has neither data nor
 * error; reading that as "no hint" would flip the request and loop, so the last settled value is kept.
 */
export function useHints(projectId: string): EngineHints {
  const { runs } = useStore();
  const bending = runs[projectId]?.bending;
  const settled = bending !== undefined && (bending.data !== null || bending.error !== null);
  const last = useRef<{ id: string; hints: EngineHints }>({ id: projectId, hints: noHints });
  if (last.current.id !== projectId) last.current = { id: projectId, hints: noHints };
  const next = settled ? hintsFrom(bending) : last.current.hints;
  if (next.neutralAxis !== last.current.hints.neutralAxis) last.current = { id: projectId, hints: next };
  return last.current.hints;
}

function useRunQuery(projectId: string, inputs: Inputs, pending: boolean, loadCase: LoadCase, hints: EngineHints) {
  const { setRun } = useStore();
  const built = useMemo(() => buildRequest(inputs, loadCase, hints), [inputs, loadCase, hints]);
  const query = useQuery({
    queryKey: ["run", loadCase, built?.body ?? null],
    queryFn: ({ signal }): Promise<Result> => {
      const request = built!;
      switch (request.loadCase) {
        case "tension":
          return api.tension(request.body, signal);
        case "compression":
          return api.compression(request.body, signal);
        case "bending":
          return api.bending(request.body, signal);
        case "combined":
          return api.combined(request.body, signal);
      }
    },
    enabled: built !== null,
    placeholderData: keepPreviousData,
    retry: false,
  });
  const { data, error, isFetching } = query;
  const complete = built !== null;
  // an incomplete request leaves the last answer alone: the status reads "waiting" from the inputs, not from the old answer
  useEffect(() => {
    if (!complete) return;
    setRun(projectId, loadCase, { data: data ?? null, error: error ?? null, fetching: isFetching || pending });
  }, [projectId, loadCase, complete, data, error, isFetching, pending, setRun]);
}

/**
 * Runs the engine for every load case whose inputs are complete (debounced) and keeps the answers in the store,
 * and asks the summary for what the engine says is still missing.
 */
export function useRuns(project: Project) {
  const { setSummary } = useStore();
  const hints = useHints(project.id);
  const debounced = useDebounced({ id: project.id, inputs: project.inputs }, 300);
  const pending = debounced.inputs !== project.inputs || debounced.id !== project.id;
  const settled = debounced.id === project.id;
  useRunQuery(project.id, settled ? debounced.inputs : project.inputs, pending, "tension", hints);
  useRunQuery(project.id, settled ? debounced.inputs : project.inputs, pending, "compression", hints);
  useRunQuery(project.id, settled ? debounced.inputs : project.inputs, pending, "bending", hints);
  useRunQuery(project.id, settled ? debounced.inputs : project.inputs, pending, "combined", hints);
  const summaryBody = useMemo(() => buildSummary(settled ? debounced.inputs : project.inputs, hints), [debounced.inputs, project.inputs, hints, settled]);
  const summary = useQuery({
    queryKey: ["summary", summaryBody],
    queryFn: ({ signal }) => api.summary(summaryBody!, signal),
    enabled: summaryBody !== null,
    placeholderData: keepPreviousData,
    retry: false,
  });
  useEffect(() => {
    setSummary(project.id, summaryBody === null ? null : (summary.data ?? null));
  }, [project.id, summaryBody, summary.data, setSummary]);
}

export { LOAD_CASES };

/**
 * The section properties of the dimensions or tables now typed (reference values: geometry, not a rule of the standard).
 * `properties` is the engine's answer only while it is for exactly what is typed now.
 */
export function useProperties(form: DeformationFormState) {
  const debounced = useDebounced(form, 250);
  const typedStress = form.kind === "sigma_cr";
  const customRoute = form.custom && !typedStress;
  const requestOf = (f: DeformationFormState) => (customRoute ? customPropertiesRequest(f) : propertiesRequest(f));
  const body = requestOf(debounced);
  const query = useQuery({
    queryKey: ["section-properties", customRoute, body],
    queryFn: ({ signal }) =>
      customRoute
        ? api.customSectionProperties(body as CustomPropertiesRequest, signal)
        : api.sectionProperties(body as SectionPropertiesRequest, signal),
    enabled: body !== null,
    placeholderData: keepPreviousData,
    retry: false,
  });
  const fresh = query.data !== undefined && !query.isPlaceholderData && JSON.stringify(requestOf(form)) === JSON.stringify(body);
  const missing: MissingItem[] = customRoute ? missingCustomPropertyItems(form) : missingPropertyItems(form);
  const properties: SectionPropertiesResponse | null = fresh ? (query.data ?? null) : null;
  return { query, properties, stale: !fresh, missing, customRoute, typedStress };
}

/** The status of one load case of a project: what the dot and the status block say. */
export function useLoadStatus(project: Project, loadCase: LoadCase): LoadStatus {
  const { runs } = useStore();
  const hints = useHints(project.id);
  const run = runs[project.id]?.[loadCase] ?? emptyRun;
  const hasRequest = useMemo(() => buildRequest(project.inputs, loadCase, hints) !== null, [project.inputs, loadCase, hints]);
  return useMemo(() => loadStatus(project.inputs, run, hasRequest), [project.inputs, run, hasRequest]);
}

/** The B.4 stress-strain curve of the material (the engine's points), true scale or schematic. Debounced like the runs. */
export function useMaterialModel(inputs: Inputs, graphView: GraphView) {
  const debounced = useDebounced(inputs.material, 300);
  const material = useMemo(() => materialInput(debounced), [debounced]);
  return useQuery({
    queryKey: ["material-model", material, graphView],
    queryFn: ({ signal }) => api.materialModel({ material: material!, graph_view: graphView }, signal),
    enabled: material !== null,
    placeholderData: keepPreviousData,
    retry: false,
  });
}

/** The B.5 base curve of the section for compression, or for bending (its own k_sigma): the engine's curve and this section's point. */
export function useBaseCurve(inputs: Inputs, loadCase: "compression" | "bending") {
  const debounced = useDebounced(inputs, 300);
  const body = useMemo(() => {
    const material = materialInput(debounced.material);
    if (material === null) return null;
    const form = loadCase === "bending" ? withBendingStress(debounced.deformation, debounced.bending) : debounced.deformation;
    return deformationRequest(material, form);
  }, [debounced, loadCase]);
  return useQuery({
    queryKey: ["deformation", body],
    queryFn: ({ signal }) => api.deformationCapacity(body!, signal),
    enabled: body !== null,
    placeholderData: keepPreviousData,
    retry: false,
  });
}
