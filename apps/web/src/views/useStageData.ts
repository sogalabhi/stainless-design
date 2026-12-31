import { useMemo } from "react";
import { flatWidths, litRole, stageSection, type StageSection } from "../lib/stageSection";
import type { StageView } from "../lib/stage";
import type { PlateRoleKey } from "../lib/sectionTemplates";
import type { StageFrameOut } from "../api/types";
import type { LoadCase, Project } from "../workspace/model";
import { useLoadStatus, useProperties } from "../workspace/queries";
import { emptyRun } from "../workspace/status";
import { useStore } from "../workspace/store";
import { drawnFrame, frameIndex, scalesOf, stageViewOf } from "./frames";

export type StageData = {
  view: StageView;
  frames: StageFrameOut[];
  index: number;
  /** the frame at the slider, as the engine returned it (sagging) */
  frame: StageFrameOut;
  /** the same, turned over for hogging: what the drawings show */
  shown: StageFrameOut;
  hogging: boolean;
  section: StageSection | null;
  cValues: Partial<Record<PlateRoleKey, number>> | null;
  lit: PlateRoleKey | "tube" | null;
  fy: number;
  stressTop: number;
  limitRatio: number;
  /** a newer answer is on its way: what is drawn still belongs to the previous inputs */
  busy: boolean;
};

/** What the strain views read: the engine's answer of the load case, arranged, and the frame the slider stands on. Null until computed. */
export function useStageData(project: Project, loadCase: LoadCase): StageData | null {
  const { runs, slider } = useStore();
  const status = useLoadStatus(project, loadCase);
  const run = runs[project.id]?.[loadCase] ?? emptyRun;
  const view = useMemo(() => (status.kind === "computed" ? stageViewOf(loadCase, run.data) : null), [status.kind, loadCase, run.data]);
  const { deformation, bending } = project.inputs;
  const hogging = loadCase === "bending" && bending.direction === "hogging";
  const axis = loadCase === "bending" ? bending.axis : null;
  // an angle bends about its principal axes: the Stage turns it by the engine's angle of u
  const { properties } = useProperties(deformation);
  const principalDeg = properties?.principal?.angle_deg ?? null;
  const section = useMemo(
    () => (view ? stageSection(deformation, view.key, axis, 1, hogging, principalDeg) : null),
    [view, deformation, axis, hogging, principalDeg],
  );
  const scales = useMemo(() => (view ? scalesOf(view.frames.frames) : null), [view]);
  if (!view || !scales) return null;
  const frames = view.frames.frames;
  const index = frameIndex(frames.length, slider);
  const frame = frames[index];
  const busy = run.fetching;
  const lit = busy ? null : view.governing ? litRole(view.governing) : view.governingLabel === "circular hollow section" ? "tube" : null;
  return {
    view,
    frames,
    index,
    frame,
    shown: drawnFrame(frame, hogging),
    hogging,
    section,
    cValues: busy ? null : flatWidths(view.plates),
    lit,
    fy: view.frames.yield_stress,
    stressTop: scales.stressTop,
    limitRatio: scales.limitRatio,
    busy,
  };
}
