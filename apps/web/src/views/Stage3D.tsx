import { useEffect, useMemo, useRef, useState } from "react";
import {
  AmbientLight,
  BufferGeometry,
  Color,
  ConeGeometry,
  CylinderGeometry,
  DirectionalLight,
  DoubleSide,
  EdgesGeometry,
  Float32BufferAttribute,
  Group,
  LineBasicMaterial,
  LineSegments,
  Material,
  Mesh,
  MeshBasicMaterial,
  MeshLambertMaterial,
  OrthographicCamera,
  Raycaster,
  Scene,
  Vector2,
  Vector3,
  WebGLRenderer,
} from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import type { StageFrameOut } from "../api/types";
import { formatFixed, kn } from "../lib/format";
import { type StageView } from "../lib/stage";
import {
  LENGTH_NOTE,
  MAGNIFICATION_RULE,
  STAGE_MAGNIFICATION,
  faceArrows,
  faceToWorld,
  lengthPerStress,
  memberPose,
  restPose,
  stageBody,
  stageCorners,
  stressAtHeight,
  stressBands,
  stressTone,
  type StageBody,
} from "../lib/stage3d";
import {
  clipSolidsToBand,
  fibreLines,
  partForce,
  partRange,
  resultantArrows,
  stageParts,
} from "../lib/stage3dForces";
import type { StageSection } from "../lib/stageSection";
import { VIEW_DIRECTION, VIEW_LABEL, boundingRadius, fitHalfHeight } from "../components/viewer3d/camera";
import { capGeometry, memberGeometry, oriented, resampled } from "../components/viewer3d/extrude";
import { ndcToPixels, placeLabels } from "../components/viewer3d/labels";
import type { Solid, Vec3, ViewName } from "../components/viewer3d/types";

export const STAGE_WEBGL_MISSING =
  "The 3D cut needs WebGL, which this browser does not offer. The drawing holds the same values.";

const VIEWS: ViewName[] = ["iso", "side", "front"];
const MARGIN = 1.15;

/** The neutral axis in mm from mid-depth towards the compression edge, as the engine has it (hogging un-turned). */
function neutralMm(frame: StageFrameOut, body: StageBody): number {
  const drawn = (frame.neutral_depth ?? 0) * body.halfDepth;
  return body.hogging ? -drawn : drawn;
}

type LabelSpec = { id: string; text: string; at: Vec3; plain?: boolean };

type Rig = {
  renderer: WebGLRenderer;
  camera: OrthographicCamera;
  controls: OrbitControls;
  scene: Scene;
  content: Group | null;
  face: Mesh | null;
  labels: LabelSpec[];
  fitted: string;
  frame: number | null;
  halfHeight: number;
  aspect: number;
  request: () => void;
  disposeContent: (() => void) | null;
};

/** A colour of the page, read where the scene is built so it follows light and dark mode. */
function token(name: string, fallback: string): Color {
  const value = typeof document === "undefined" ? "" : getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  return new Color(value || fallback);
}

type Palette = {
  steel: Color;
  steelEdge: Color;
  ink: Color;
  zero: Color;
  comp: { soft: Color; strong: Color; deep: Color };
  tens: { soft: Color; strong: Color; deep: Color };
};

function palette(): Palette {
  return {
    steel: token("--color-neutral-300", "#d6d3d1"),
    steelEdge: token("--color-neutral-700", "#4a4644"),
    ink: token("--color-text", "#201e1d"),
    zero: token("--color-neutral-400", "#b3afac"),
    comp: { soft: token("--color-compression-fill", "#e7c2a6"), strong: token("--color-compression", "#b5703f"), deep: token("--color-compression", "#b5703f") },
    tens: { soft: token("--color-tension-fill", "#bccde0"), strong: token("--color-tension", "#4f7aa6"), deep: token("--color-tension", "#4f7aa6") },
  };
}

/**
 * The volume of the stress block over `solids`: from `base(y)` up to `height(y)` along z, with walls.
 * The whole section for the faint envelope, or one band of it for a part of the block.
 */
function envelopeGeometry(
  solids: Solid[],
  maxSegment: number,
  height: (y: number) => number,
  base: (y: number) => number = () => 0,
): BufferGeometry {
  const top = capGeometry(solids, (x, y) => [x, y, height(y)], undefined, maxSegment);
  const positions = Array.from(top.getAttribute("position").array);
  const indices = Array.from(top.getIndex()?.array ?? []);
  for (const solid of solids) {
    const loops = [oriented(resampled(solid.outer, maxSegment), true), ...(solid.holes ?? []).map((h) => oriented(resampled(h, maxSegment), false))];
    for (const loop of loops) {
      for (let i = 0; i < loop.length; i += 1) {
        const [ax, ay] = loop[i];
        const [bx, by] = loop[(i + 1) % loop.length];
        const at = positions.length / 3;
        positions.push(ax, ay, base(ay), bx, by, base(by), bx, by, height(by), ax, ay, height(ay));
        indices.push(at, at + 1, at + 2, at, at + 2, at + 3);
      }
    }
  }
  const geometry = new BufferGeometry();
  geometry.setAttribute("position", new Float32BufferAttribute(positions, 3));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  return geometry;
}


type Colours = ReturnType<typeof palette>;

/** The resultant forces (Gere Fig. 10-4): C pressing and T pulling at their heights, and the lever arm. */
function addResultants(
  view: StageView,
  frame: StageFrameOut,
  body: StageBody,
  pose: ReturnType<typeof memberPose>,
  colours: Colours,
  forceTop: number,
  face: Group,
  labels: LabelSpec[],
  geometries: BufferGeometry[],
  materials: Material[],
  centroidMm: number,
) {
  if (!(forceTop > 0)) return;
  const ink = new MeshBasicMaterial({ color: colours.ink });
  materials.push(ink);
  const longest = Math.max(body.width, body.height);
  const head = longest * 0.1;
  const z0 = 0.4;
  if (view.uniform) {
    if (frame.axial_force == null || frame.axial_force === 0) return;
    const length = (0.55 * longest * Math.abs(frame.axial_force)) / forceTop;
    const press = frame.axial_force > 0;
    // at the centroid, which lies off mid-depth for a section that is not symmetric about its horizontal axis
    const y = centroidMm;
    face.add(...(press ? arrowMeshes(0, y, z0 + length, z0, head, ink, geometries) : arrowMeshes(0, y, z0, z0 + length, head, ink, geometries)));
    labels.push({ id: "force", text: `${press ? "F_c" : "F_t"} = σ A = ${formatFixed(kn(Math.abs(frame.axial_force)), 1)} kN, at the centroid`, at: faceToWorld(pose, [0, y + 14, z0 + length + 6]) });
    return;
  }
  const r = frame.resultants;
  const arrows = r ? resultantArrows(body, r, forceTop, Boolean(body.hogging), body.hogging ? -(frame.neutral_depth ?? 0) : (frame.neutral_depth ?? 0)) : null;
  if (!r || !arrows) return;
  const { compression, tension } = arrows;
  face.add(...arrowMeshes(0, compression.y, z0 + compression.length, z0, head, ink, geometries));
  face.add(...arrowMeshes(0, tension.y, z0, z0 + tension.length, head, ink, geometries));
  labels.push({ id: "Fc", text: `F_c = ${formatFixed(kn(compression.force), 1)} kN`, at: faceToWorld(pose, [0, compression.y + 12, z0 + compression.length + 6]) });
  labels.push({ id: "Ft", text: `F_t = ${formatFixed(kn(tension.force), 1)} kN`, at: faceToWorld(pose, [0, tension.y - 12, z0 + tension.length + 6]) });
  // the lever arm, as a dimension beside the section
  const x = body.width / 2 + 18;
  const yc = compression.y;
  const yt = tension.y;
  const line = [x, yc, z0, x, yt, z0, x - 6, yc, z0, x + 6, yc, z0, x - 6, yt, z0, x + 6, yt, z0];
  const dim = new BufferGeometry();
  dim.setAttribute("position", new Float32BufferAttribute(line, 3));
  const dimMaterial = new LineBasicMaterial({ color: colours.ink });
  geometries.push(dim);
  materials.push(dimMaterial);
  face.add(new LineSegments(dim, dimMaterial));
  labels.push({ id: "lever", text: `lever arm ${formatFixed(arrows.leverArm, 1)} mm`, at: faceToWorld(pose, [x + 10, (yc + yt) / 2, z0]) });
}

/** The stress volume pulled apart: the elastic core, the yielded zone at f_y and the hardening above it. */
function addParts(
  frame: StageFrameOut,
  body: StageBody,
  pose: ReturnType<typeof memberPose>,
  colours: Colours,
  fy: number,
  scale: number,
  face: Group,
  labels: LabelSpec[],
  geometries: BufferGeometry[],
  materials: Material[],
) {
  const r = frame.resultants;
  if (!r) return;
  const z0 = 0.4;
  const gap = Math.max(body.width, body.height) * 0.12;
  const ink = new LineBasicMaterial({ color: colours.ink, transparent: true, opacity: 0.6 });
  materials.push(ink);
  stageParts(body, frame).forEach((part, index) => {
    const solids = clipSolidsToBand(body.solids, part.band[0], part.band[1]);
    if (solids.length === 0) return;
    const range = (y: number) => partRange(part.layer, Math.abs(stressAtHeight(body, frame, y)), fy);
    const lift = part.layer === "hardening" ? gap : 0;
    const top = (y: number) => z0 + lift + range(y)[1] * scale;
    const base = (y: number) => z0 + lift + range(y)[0] * scale;
    const mid = (part.band[0] + part.band[1]) / 2;
    if (top(mid) - base(mid) < 0.5 && top(part.band[1]) - base(part.band[1]) < 0.5) return;
    const set = part.side === "compression" ? colours.comp : colours.tens;
    const tone = part.layer === "core" ? set.soft : part.layer === "yielded" ? set.strong : set.deep;
    const geometry = envelopeGeometry(solids, body.height / 40, top, base);
    const material = new MeshLambertMaterial({ color: tone, transparent: true, opacity: 0.72, side: DoubleSide, depthWrite: false });
    const edges = new EdgesGeometry(geometry, 28);
    geometries.push(geometry, edges);
    materials.push(material);
    face.add(new Mesh(geometry, material), new LineSegments(edges, ink));
    const force = partForce(r, part);
    if (force !== null) {
      labels.push({
        id: `part-${index}`,
        text: `${part.name}, ${part.side}: ${formatFixed(kn(force), 1)} kN`,
        at: faceToWorld(pose, [body.width / 2 + 8, mid, Math.max(top(mid), base(mid)) + 4]),
      });
    }
  });
}

/** One arrow along z, from the tail to the head, with a head sized from the section. */
function arrowMeshes(
  x: number,
  y: number,
  tailZ: number,
  headZ: number,
  head: number,
  material: MeshBasicMaterial,
  geometries: BufferGeometry[],
): Mesh[] {
  const direction = Math.sign(headZ - tailZ) || 1;
  const total = Math.abs(headZ - tailZ);
  const headLength = Math.min(head, total * 0.5);
  const shaftLength = total - headLength;
  const meshes: Mesh[] = [];
  if (shaftLength > 0) {
    const shaft = new CylinderGeometry(head * 0.12, head * 0.12, shaftLength, 8);
    geometries.push(shaft);
    const mesh = new Mesh(shaft, material);
    mesh.rotation.x = Math.PI / 2;
    mesh.position.set(x, y, tailZ + (direction * shaftLength) / 2);
    meshes.push(mesh);
  }
  const cone = new ConeGeometry(head * 0.36, headLength, 14);
  geometries.push(cone);
  const tip = new Mesh(cone, material);
  tip.rotation.x = (direction * Math.PI) / 2;
  tip.position.set(x, y, headZ - (direction * headLength) / 2);
  meshes.push(tip);
  return meshes;
}

type Content = { group: Group; face: Mesh; labels: LabelSpec[]; dispose: () => void };

/** What the Forces choice shows on the 3D face, when it is on. */
export type ForceView = "resultants" | "parts" | "field";

export function buildContent(
  view: StageView,
  frame: StageFrameOut,
  body: StageBody,
  fy: number,
  stressTop: number,
  forceView: ForceView | null,
  forceTop: number,
  /** tension and compression: the engine's centroid, mm from mid-depth (y up); 0 when not known */
  centroidMm = 0,
): Content {
  const colours = palette();
  const geometries: BufferGeometry[] = [];
  const materials: Material[] = [];
  const group = new Group();
  const pose = memberPose(view.key, frame.strain, body, undefined, neutralMm(frame, body));
  const rest = restPose(body.length);
  const face = new Group();
  face.position.set(...pose.face.position);
  face.rotation.x = pose.face.rotationX;

  // the member, deformed
  const bodyGeometry = memberGeometry(body.solids, body.length, { warp: pose.place, stations: 48 });
  const bodyMaterial = new MeshLambertMaterial({ color: colours.steel, flatShading: true, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 });
  const edgeMaterial = new LineBasicMaterial({ color: colours.steelEdge });
  const bodyEdges = new EdgesGeometry(bodyGeometry, 28);
  geometries.push(bodyGeometry, bodyEdges);
  materials.push(bodyMaterial, edgeMaterial);
  group.add(new Mesh(bodyGeometry, bodyMaterial), new LineSegments(bodyEdges, edgeMaterial));

  // the unloaded outline, faint
  if (frame.ratio > 0) {
    const restGeometry = memberGeometry(body.solids, body.length, { warp: rest.place, stations: 2 });
    const restEdges = new EdgesGeometry(restGeometry, 28);
    const restMaterial = new LineBasicMaterial({ color: colours.ink, transparent: true, opacity: 0.45 });
    geometries.push(restGeometry, restEdges);
    materials.push(restMaterial);
    group.add(new LineSegments(restEdges, restMaterial));
  }

  // the cut face, coloured by the stress at each fibre
  const side = (stress: number) => (stress >= 0 ? colours.comp : colours.tens);
  const colourAt = (_x: number, y: number): [number, number, number] => {
    const stress = stressAtHeight(body, frame, y);
    const tone = stressTone(stress, fy, stressTop);
    const set = side(stress);
    const colour = colours.zero.clone().lerp(set.soft, tone.soft);
    if (tone.deep > 0) colour.copy(set.soft).lerp(set.strong, tone.deep);
    return [colour.r, colour.g, colour.b];
  };
  const faceGeometry = capGeometry(body.solids, (x, y) => [x, y, 0.4], colourAt, body.height / 60);
  const faceMaterial = new MeshBasicMaterial({ vertexColors: true, side: DoubleSide, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  geometries.push(faceGeometry);
  materials.push(faceMaterial);
  const faceMesh = new Mesh(faceGeometry, faceMaterial);
  face.add(faceMesh);

  const labels: LabelSpec[] = [];
  const scale = lengthPerStress(body, stressTop);
  const heightAt = (y: number) => Math.abs(stressAtHeight(body, frame, y)) * scale;
  const showField = forceView === null || forceView === "field";
  if (frame.ratio > 0 && scale > 0) {
    if (forceView !== "parts") {
      // a faint envelope of the stress block, in the colour of its side: compression above the zero of the
      // engine's profile, tension below it (one side only in tension and compression)
      const envelopeInk = new LineBasicMaterial({ color: colours.ink, transparent: true, opacity: 0.55 });
      materials.push(envelopeInk);
      for (const { side: bandSide, band } of stressBands(body, frame)) {
        const solids = clipSolidsToBand(body.solids, band[0], band[1]);
        if (solids.length === 0) continue;
        const envelope = envelopeGeometry(solids, body.height / 40, heightAt);
        const envelopeMaterial = new MeshLambertMaterial({ color: bandSide === "comp" ? colours.comp.soft : colours.tens.soft, transparent: true, opacity: 0.32, side: DoubleSide, depthWrite: false });
        const envelopeEdges = new EdgesGeometry(envelope, 28);
        geometries.push(envelope, envelopeEdges);
        materials.push(envelopeMaterial);
        face.add(new Mesh(envelope, envelopeMaterial), new LineSegments(envelopeEdges, envelopeInk));
      }
    }

    if (showField) {
      // the arrows: their length is the stress at that fibre
      const press = new MeshBasicMaterial({ color: colours.comp.deep });
      const pull = new MeshBasicMaterial({ color: colours.tens.deep });
      materials.push(press, pull);
      const head = Math.max(body.width, body.height) * 0.07;
      for (const arrow of faceArrows(body, frame, scale)) {
        // compression presses: the head touches the face; tension pulls: the head is away from it
        const parts = arrow.press
          ? arrowMeshes(arrow.x, arrow.y, 0.4 + arrow.length, 0.4, head, press, geometries)
          : arrowMeshes(arrow.x, arrow.y, 0.4, 0.4 + arrow.length, head, pull, geometries);
        face.add(...parts);
      }
      const top = stressAtHeight(body, frame, body.halfDepth);
      const text = (stress: number) =>
        `${formatFixed(Math.abs(stress), 1)} N/mm² ${stress >= 0 ? "compression, pressing on the face" : "tension, pulling on the face"}`;
      labels.push({ id: "top", text: text(view.uniform ? (view.press ? 1 : -1) * Math.abs(top) : top), at: faceToWorld(pose, [0, body.halfDepth + 14, heightAt(body.halfDepth)]) });
      if (!view.uniform) {
        const bottom = stressAtHeight(body, frame, -body.halfDepth);
        labels.push({ id: "bottom", text: text(bottom), at: faceToWorld(pose, [0, -body.halfDepth - 14, heightAt(-body.halfDepth)]) });
      }
    }

    if (forceView === "resultants") {
      addResultants(view, frame, body, pose, colours, forceTop, face, labels, geometries, materials, centroidMm);
    } else if (forceView === "parts" && !view.uniform && frame.resultants) {
      addParts(frame, body, pose, colours, fy, scale, face, labels, geometries, materials);
    }
  }
  group.add(face);
  if (frame.ratio > 0) {
    labels.push({ id: "rest", text: "unloaded outline", at: [body.width / 2 + 24, -body.halfDepth - 16, 0], plain: true });
  }

  // a dimension from the unloaded face to the loaded one (tension and compression)
  if (view.key !== "bending" && Math.abs(pose.face.position[2]) > 4) {
    const x = body.width / 2 + 16;
    const y = body.halfDepth;
    const z = pose.face.position[2];
    const points = [x, y, 0, x, y, z, x - 6, y, 0, x + 6, y, 0, x - 6, y, z, x + 6, y, z, body.width / 2, y, 0, x, y, 0, body.width / 2, y, z, x, y, z];
    const dim = new BufferGeometry();
    dim.setAttribute("position", new Float32BufferAttribute(points, 3));
    const dimMaterial = new LineBasicMaterial({ color: colours.ink });
    geometries.push(dim);
    materials.push(dimMaterial);
    group.add(new LineSegments(dim, dimMaterial));
    labels.push({ id: "dim", text: view.press ? "shortens" : "lengthens", at: [x + 12, y + 12, z / 2] });
  }

  return {
    group,
    face: faceMesh,
    labels,
    dispose: () => {
      for (const g of geometries) g.dispose();
      for (const m of materials) m.dispose();
    },
  };
}

/**
 * The 3D cut: the member cut at the section, the stress at every fibre of the cut face as an arrow and
 * a faint envelope, and the member deforming by the engine's strain of the current frame under one stated
 * magnification, against a faint unloaded outline. Drag to turn; Iso, Side and Front put the camera back.
 * The scene is rebuilt from the frame on every step; the camera is fitted once per section and case.
 */
export default function Stage3D({
  view,
  frame,
  section,
  fy,
  stressTop,
  dark,
  forces = false,
  explain = true,
  centroid = null,
}: {
  view: StageView;
  frame: StageFrameOut;
  section: StageSection;
  fy: number;
  stressTop: number;
  dark: boolean;
  /** the Forces choice: the resultants and the parts of the stress block, as the engine returned them (textbook) */
  forces?: boolean;
  /** the explaining paragraph under the picture (Explain on) */
  explain?: boolean;
  /** tension and compression: the engine's centroid, mm from mid-depth (y up), where the one force acts; null if not known */
  centroid?: number | null;
}) {
  const host = useRef<HTMLDivElement>(null);
  const rig = useRef<Rig | null>(null);
  const spans = useRef(new Map<string, HTMLSpanElement>());
  const [failed, setFailed] = useState(false);
  const [preset, setPreset] = useState<ViewName | null>("iso");
  const [labels, setLabels] = useState<LabelSpec[]>([]);
  const [forceChoice, setForceChoice] = useState<ForceView>("resultants");
  const [hover, setHover] = useState<{ x: number; y: number; lines: string[] } | null>(null);
  // the zoom of the camera (1 = fitted) and a count that asks for the fit again (Reset)
  const [zoomed, setZoomed] = useState(false);
  const [refit, setRefit] = useState(0);
  const body = useMemo(() => stageBody(section), [section]);
  const frames = view.frames.frames;
  const hasForces = forces && (view.uniform ? frames.some((f) => f.axial_force != null) : frames.some((f) => f.resultants != null));
  const forceView: ForceView | null = hasForces ? (view.uniform && forceChoice === "parts" ? "resultants" : forceChoice) : null;
  // one scale for the arrows over the whole slider: the largest force it reaches
  const forceTop = useMemo(
    () => Math.max(0, ...frames.map((f) => (view.uniform ? Math.abs(f.axial_force ?? 0) : (f.resultants?.force_compression ?? 0)))),
    [frames, view.uniform],
  );
  const latest = useRef({ view, frame, body, fy, forceView });
  latest.current = { view, frame, body, fy, forceView };
  const limitStrain = frames[frames.length - 1].strain;
  const fitKey = `${view.key}|${section.shape}|${section.width}x${section.height}|${section.turned}|${limitStrain}|${hasForces}`;

  // the renderer, camera and controls, once
  useEffect(() => {
    const element = host.current;
    if (!element) return;
    let renderer: WebGLRenderer;
    try {
      renderer = new WebGLRenderer({ antialias: true, alpha: true });
    } catch {
      setFailed(true);
      return;
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setClearColor(0x000000, 0);
    element.appendChild(renderer.domElement);
    renderer.domElement.className = "stage3d-canvas";
    const camera = new OrthographicCamera(-1, 1, 1, -1, 1, 8000);
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = false;
    controls.enablePan = true; // right-drag moves the member; Reset brings it back
    controls.enableZoom = false; // the wheel scrolls the page; zoom is the + and − buttons
    const scene = new Scene();
    scene.add(new AmbientLight(0xffffff, 1.5));
    const key = new DirectionalLight(0xffffff, 1.6);
    key.position.set(-0.7, 1, 0.9);
    scene.add(key);
    const fill = new DirectionalLight(0xffffff, 0.5);
    fill.position.set(0.8, -0.5, -0.6);
    scene.add(fill);

    const state: Rig = {
      renderer,
      camera,
      controls,
      scene,
      content: null,
      face: null,
      labels: [],
      fitted: "",
      frame: null,
      halfHeight: 1,
      aspect: 1.6,
      request: () => undefined,
      disposeContent: null,
    };
    rig.current = state;

    const render = () => {
      const w = element.clientWidth;
      const h = element.clientHeight;
      if (w < 1 || h < 1) return;
      renderer.setSize(w, h, false);
      state.aspect = w / h;
      camera.left = -state.halfHeight * state.aspect;
      camera.right = state.halfHeight * state.aspect;
      camera.top = state.halfHeight;
      camera.bottom = -state.halfHeight;
      camera.updateProjectionMatrix();
      renderer.render(scene, camera);
      const projected = new Vector3();
      const boxes = state.labels.map((label) => {
        const span = spans.current.get(label.id);
        projected.set(...label.at).project(camera);
        return { id: label.id, ...ndcToPixels([projected.x, projected.y, projected.z], w, h), width: span?.offsetWidth ?? 0, height: span?.offsetHeight ?? 0 };
      });
      for (const place of placeLabels(boxes, w, h)) {
        const span = spans.current.get(place.id);
        if (!span) continue;
        span.style.transform = `translate(${Math.round(place.left)}px, ${Math.round(place.top)}px)`;
        span.style.visibility = place.visible ? "visible" : "hidden";
      }
    };
    const request = () => {
      if (state.frame !== null) return;
      state.frame = requestAnimationFrame(() => {
        state.frame = null;
        render();
      });
    };
    state.request = request;
    controls.addEventListener("change", request);
    controls.addEventListener("start", () => setPreset(null));
    const observer = new ResizeObserver(request);
    observer.observe(element);
    request();
    return () => {
      observer.disconnect();
      if (state.frame !== null) cancelAnimationFrame(state.frame);
      state.disposeContent?.();
      controls.dispose();
      renderer.dispose();
      renderer.domElement.remove();
      rig.current = null;
    };
  }, []);

  // the scene: rebuilt for every frame and for the theme
  useEffect(() => {
    const state = rig.current;
    if (!state) return;
    if (state.content) state.scene.remove(state.content);
    state.disposeContent?.();
    const built = buildContent(view, frame, body, fy, stressTop, forceView, forceTop, centroid ?? 0);
    state.disposeContent = built.dispose;
    state.content = built.group;
    state.face = built.face;
    state.scene.add(built.group);
    state.labels = built.labels;
    setLabels(built.labels);
    state.request();
  }, [view, frame, body, fy, stressTop, dark, forceView, forceTop, centroid]);

  // the camera: fitted once per section and case, and on a preset button; turning by hand is kept
  useEffect(() => {
    const state = rig.current;
    if (!state) return;
    const pose = memberPose(view.key, limitStrain, body, undefined, neutralMm(frames[frames.length - 1], body));
    const longest = (stressTop * lengthPerStress(body, stressTop)) || 0;
    const room = hasForces ? 0.15 * Math.max(body.width, body.height) : 0; // the parts are pulled apart
    const points = stageCorners(body, pose, longest + room);
    const centre = new Vector3(0, 0, 0);
    for (const p of points) centre.add(new Vector3(...p));
    centre.divideScalar(points.length);
    const relative = points.map((p): Vec3 => [p[0] - centre.x, p[1] - centre.y, p[2] - centre.z]);
    let direction: Vec3;
    if (preset !== null) direction = VIEW_DIRECTION[preset];
    else if (state.fitted === fitKey) return;
    else direction = state.camera.position.clone().sub(state.controls.target).normalize().toArray() as Vec3;
    state.fitted = fitKey;
    state.camera.zoom = 1;
    setZoomed(false);
    state.halfHeight = fitHalfHeight(relative, direction, state.aspect, MARGIN);
    const radius = boundingRadius(relative);
    state.controls.target.copy(centre);
    state.camera.position.copy(centre).add(new Vector3(...direction).multiplyScalar(radius * 4));
    state.camera.near = radius * 0.01;
    state.camera.far = radius * 10;
    state.camera.lookAt(centre);
    state.controls.update();
    state.request();
  }, [fitKey, preset, view.key, body, limitStrain, stressTop, hasForces, refit]);

  const zoomBy = (factor: number) => {
    const state = rig.current;
    if (!state) return;
    state.camera.zoom = Math.min(20, Math.max(1, state.camera.zoom * factor));
    state.camera.updateProjectionMatrix();
    setZoomed(state.camera.zoom > 1);
    state.request();
  };
  const resetCamera = () => {
    const state = rig.current;
    if (!state) return;
    state.fitted = "";
    setRefit((n) => n + 1);
  };

  // the labels exist in the page now: place them
  useEffect(() => {
    rig.current?.request();
  }, [labels]);

  // with Forces on, the fibre under the pointer: where it is, its stress and the force that reaches it
  const raycaster = useRef(new Raycaster());
  const onMove = (event: React.PointerEvent<HTMLDivElement>) => {
    const state = rig.current;
    const now = latest.current;
    if (!state || !state.face || now.forceView === null || now.view.uniform) return;
    const canvas = state.renderer.domElement;
    const box = canvas.getBoundingClientRect();
    if (box.width < 1 || box.height < 1) return;
    const ndc = new Vector2(((event.clientX - box.left) / box.width) * 2 - 1, -((event.clientY - box.top) / box.height) * 2 + 1);
    raycaster.current.setFromCamera(ndc, state.camera);
    const hit = raycaster.current.intersectObject(state.face)[0];
    if (!hit) return setHover(null);
    const local = state.face.parent ? state.face.parent.worldToLocal(hit.point.clone()) : hit.point;
    const lines = fibreLines(now.view.frames, now.frame, now.body.halfDepth, Boolean(now.body.hogging), local.y, now.fy, now.view.frames.ultimate_stress ?? 0);
    setHover(lines ? { x: event.clientX - box.left, y: event.clientY - box.top, lines } : null);
  };

  if (failed) {
    return (
      <p className="muted" role="status">
        {STAGE_WEBGL_MISSING}
      </p>
    );
  }
  return (
    <div className="stage3d">
      <div ref={host} className="stage3d-host" onPointerMove={onMove} onPointerLeave={() => setHover(null)} role="img" aria-label="3D view of the member cut at the section, with the stress at every fibre on the cut face. Drag to turn.">
        <div className="stage3d-tools" role="group" aria-label="Camera">
          {VIEWS.map((name) => (
            <button key={name} type="button" className="v3d-button" aria-pressed={preset === name} onClick={() => setPreset(name)}>
              {VIEW_LABEL[name]}
            </button>
          ))}
        </div>
        <div className="stage3d-tools stage3d-zoom" role="group" aria-label="Zoom the 3D view">
          <button type="button" className="v3d-button" onClick={() => zoomBy(1.5)} aria-label="Zoom in" title="Zoom in (right-drag to move)">+</button>
          <button type="button" className="v3d-button" onClick={() => zoomBy(1 / 1.5)} aria-label="Zoom out" disabled={!zoomed}>−</button>
          <button type="button" className="v3d-button" onClick={resetCamera} title="Fit the member in the view again">Reset</button>
        </div>
        {hasForces ? (
          <div className="stage3d-tools stage3d-forces" role="group" aria-label="What the Forces choice shows on the face">
            {(view.uniform ? (["resultants", "field"] as const) : (["resultants", "parts", "field"] as const)).map((name) => (
              <button key={name} type="button" className="v3d-button" aria-pressed={forceView === name} onClick={() => setForceChoice(name)}>
                {name === "resultants" ? (view.uniform ? "The force" : "Two forces") : name === "parts" ? "Parts" : "Field of arrows"}
              </button>
            ))}
          </div>
        ) : null}
        {hover ? (
          <div className="stage3d-hover" style={{ left: hover.x + 14, top: hover.y + 14 }} role="status">
            {hover.lines.map((line) => (
              <div key={line}>{line}</div>
            ))}
          </div>
        ) : null}
        <span className="v3d-badge v3d-badge-illustrative stage3d-badge" title={`${MAGNIFICATION_RULE} ${LENGTH_NOTE}`}>
          Illustrative: the drawn length and the ×{STAGE_MAGNIFICATION} scale
        </span>
        {labels.map((label) => (
          <span
            key={label.id}
            className={`v3d-label${label.plain ? " stage3d-plain" : ""}`}
            ref={(element) => {
              if (element) spans.current.set(label.id, element);
              else spans.current.delete(label.id);
            }}
          >
            {label.text}
          </span>
        ))}
      </div>
      {explain ? <p className="stage3d-note">
        <strong>The member deforms by its strain, drawn {STAGE_MAGNIFICATION} times larger so it shows (illustrative).</strong>{" "}
        {view.uniform
          ? view.press
            ? "Every fibre shortens by the same amount, so the cut face moves in from the unloaded outline."
            : "Every fibre lengthens by the same amount, so the cut face moves out past the unloaded outline."
          : "The top fibres shorten and the bottom fibres lengthen, so the cut face turns about the neutral axis and the member curves."}
      </p> : null}
    </div>
  );
}
