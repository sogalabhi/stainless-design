# Website build plan: the single workspace (for Sonnet agents)

Written by Opus, 2026-11-29. **Sonnet agents build it, one milestone per agent, in order.** The design and
the reasons are in `docs/ui-redesign-plan.md`; this file is the how. Read both before starting a milestone.

## 0. Rules for every milestone

- **Branch:** `annex-b-complete`. One milestone = one agent = one commit (Claude reviews and commits).
- **Timing:** log start and end in `docs/clause-timing.md` (row "UI M<n> …"), like the backend clauses.
- **Checks before reporting:** `cd apps/web && npx tsc --noEmit`, `npx vitest run` (no new failures; M0
  brings the suite to green), `npm run build`; backend untouched except where a milestone says so.
- **No new runtime dependencies** without asking (React 19, react-query, Plotly, three.js, KaTeX and
  lucide-react are already there).
- **Standing rules hold in the UI:** no input is pre-filled; every number shown comes from the API with its
  clause or source; the browser never re-computes a formula.
- **Laptop first** (1366–1920 px wide). Phone layout is not a goal; nothing may break below 1280 px.
- **No "Classic view" (revised 2026-11-29).** M1 replaces `App.tsx` outright; this branch is not deployed,
  so the site may be incomplete between milestones. The old page files stay in the repo, unrouted, only as
  reference until their content is ported, and are deleted in the milestone that ports it.
- **Tests:** every new component gets vitest + testing-library tests in the style of the existing ones
  (fetch mocked as in `src/test/`). Tests that only cover deleted code are deleted with it. The legacy
  old-tab `App.*.test.tsx` suites excluded in M0 are deleted in M1 with the old App.

## 0a. Skills to use (user, 2026-11-29)

Agents read the user's design skills from the filmi-kadi project **by path** (never copy them into this
repo, which will be open source) and load the installed plugin skills with the Skill tool.

| Skill | When | Notes |
|---|---|---|
| `~/coding/filmi-kadi/.claude/skills/frontend-design/SKILL.md` | start of M1 | against templated defaults |
| `~/coding/filmi-kadi/.claude/skills/design-system/SKILL.md` | M1 (tokens.css) | token layers: primitive → semantic → component |
| `ui-design:type-system`, `ui-design:color-palette`, `ui-design:layout-grid` | M1 | type scale, palette with contrast checks and dark mode, the grid |
| `interaction-design:design-form`, `interaction-design:error-flow`, `interaction-design:map-states` | M2 | inputs, validation, 422 errors, detection banner and its edit dialog |
| `dataviz` | **before any chart** (M4) | Material, Slenderness, Interaction views and the chart template |
| `~/coding/filmi-kadi/.claude/skills/ui-ux-pro-max/SKILL.md` | M3–M5 | dashboard, chart and accessibility guidance (read; run none of its scripts) |
| `~/coding/filmi-kadi/.claude/skills/emil-design-eng/SKILL.md` | M5–M7 | interaction polish: hover/press, tooltips, the slider, dialogs |
| `interaction-design:design-onboarding` | M6, M8 | Explain layer, first visit, home page |
| `~/coding/filmi-kadi/.claude/skills/impeccable/SKILL.md` | every milestone review | critique and polish guidance only; **do not use its live mode** (it patches CSP and runs a server) |
| `visual-critique:critique-screen` | after each milestone, on screenshots | prioritised fix list, checked against section 8a |
| `design-systems:accessibility-audit` | before M8 closes | |

Not used: design-taste-frontend (marketing sites: hero entrances, photographs, shaders — against
section 8a), ui-styling (Tailwind/shadcn, not this stack), brand, banner-design, design, slides.

## 1. Architecture

### 1.1 State: one store instead of `App.tsx` state

`App.tsx` holds about twenty `useState`s and seven queries. Replace with:

- `src/workspace/store.tsx`: a React context with `useReducer` (no new library).
  - `inputs`: material, section (template or custom), and per load case the inputs the API takes
    (tension, compression, bending y and z, combined actions, member slenderness). Shapes reuse the
    existing `lib/*` form states (`defaultMaterialForm`, `defaultDeformationForm`, `defaultBendingForm`, …)
    so the request builders (`bendingRequest`, `compressionRequest`, …) keep working.
  - `ui`: `loadCase` (tension | compression | bending | combined | summary | report | home), `view`
    (section | stress | 3d | material | slenderness | interaction | compare | rules), `explain` (boolean,
    **default true**), `selectedStep` (a trace step id or null), `workingOpen`, `theme`.
  - Actions are named (`setMaterial`, `setSection`, `setBending`, `selectStep`, …); no raw setters leak.
- **Projects (user, 2026-11-29).** The store holds a list of **projects**; each has an id, a name, the
  inputs above, its own `ui` (load case, view) and created/updated times. One project is open at a time.
  Saved to `localStorage` (try/catch, per the browser-storage rule; user approved saving), so a reload keeps
  every project. Nothing is ever pre-filled: a new project starts empty; an example fills only what its
  data file lists, with sources.
- **Examples** are read-only project templates in `src/projects/examples.ts`, each value with its source
  (as `lib/example.ts` does today). Opening an example creates the user's own copy, so the example stays
  clean. First set: rolled I 200×100×5.6×8.5 in 1.4301 (the paper's worked example); the unequal-flange
  custom I (detection, B.6.3.3); an RHS with combined loading (B.6.4.1); a CHS with combined loading
  (B.6.4.3); a slender welded I 300×150×4×6 (B.15); the SHS 80×80×4 of SCI Design Example 15 (validation).
- **URL:** `#/` is the home page; `#/p/<projectId>/<loadCase>/<view>` opens a project (hash only, no router
  library), so back/forward and links work.

### 1.2 Data

- Keep react-query. `src/workspace/queries.ts` holds one hook per endpoint, built from the store:
  `useTension`, `useCompression`, `useBending(axis)`, `useCombined`, `useSummary`, `useSectionProperties`,
  `useCustomProperties`, `useComparison`, `useMaterialModel`. Debounce 300 ms (existing `useDebounced`),
  `keepPreviousData`, abort on change.
- **What is missing comes from the backend.** `POST /api/v1/summary` (B.1–B.3 commit) reports, per load
  case, "computed / not applicable (reason) / waiting for inputs (which)". The inputs panel and the status
  dots use it, instead of the many `missing*Items` functions (keep those only until M2 replaces them).
- Every response carries `trace` (steps with symbol, clause, formula, substituted, value, unit, LaTeX,
  source) and `decision_path` (question, answer, clause, source). The UI renders these; it never builds
  them.

### 1.3 Folders

```
src/workspace/   Shell, TopBar, InputsPanel, Canvas, ResultsPanel, WorkingPanel, store, queries, tokens.css
src/views/       StressView, View3D, MaterialView, SlendernessView, InteractionView
                 (one component per view, used everywhere)
src/explain/     content.ts (plain-language names, why-lines), concept diagrams (SVG components)
src/overview/    OverviewPage (summary on screen, full report in print), print.css
src/home/        WhyStainless (the story page)
```

Existing pieces to **reuse, not rewrite**: `components/stage/StageDrawing.tsx` (inside StressView),
`components/stage/Stage3D.tsx` + `components/viewer3d/*` (inside View3D), `components/SectionSketch.tsx`
(inside SectionView), `components/PlotlyChart.tsx` + `ChartReadout` (all charts), `components/Working.tsx`
(inside WorkingPanel), `components/InputFields.tsx`, `DataTable.tsx`, `CustomSection.tsx`,
`GeometryModal.tsx`, `FieldHelp.tsx`, `Latex.tsx` (inside InputsPanel and dialogs).

## 2. Layout

```
┌ TopBar 48 px ───────────────────────────────────────────────────────────────────────────┐
│ stainless-csm  Project▾  [Tension●][Compression●][Bending●][Combined○]  Overview          │
│                                                       Explain ◉  Help  ☾  Log out       │
├ Inputs 320 px ──┬ Canvas (fills) ────────────────────────────────┬ Results 340 px ────────┤
│ Material   ✓    │ View tabs: Strain·Stress · 3D · Material ·       │ headline value         │
│ Section    ✓    │            Slenderness · (Interaction)           │ key values table       │
│ <load case> 2   │                                                  │ status / scope         │
│ Factors    ✓    │                                                  │ decision path + why    │
│ Member (opt.)   │ one view, full size; shared strain slider        │                        │
├─────────────────┴──────────────────────────────────────────────────┴────────────────────────┤
│ Working ▾ 40 px collapsed; drag to 25–60 % height                                          │
└───────────────────────────────────────────────────────────────────────────────────────────┘
```

- CSS grid: `grid-template-columns: 320px 1fr 340px; grid-template-rows: 48px 1fr auto`.
- Inputs and Results collapse to a 48 px rail (icon + count); state saved in the store.
- Overview and Home replace the three middle columns with a full-width page (the TopBar stays).
- Status dot per load case: green computed, grey waiting, amber not applicable, red error (from the summary
  endpoint).

## 3. Regions in detail

### 3.1 TopBar
- Brand (goes to the home page); **Project** menu: project name (rename), Duplicate, Export project
  (JSON file), Import project (JSON file), Delete, Back to projects.
- Load-case segmented control with status dots; **Overview** (summary on screen, report in print).
- **Explain** switch (off until switched on, remembered), Help, theme toggle.
- **Log out** only when `GET /api/auth/status` says auth is enabled (a form POST to `/logout`).

### 3.2 InputsPanel
Groups, each with a done/waiting badge and the count of fields still empty:
1. **Material:** grade (Table 5.1) or custom f_y, f_u, family; E; cold-formed f_ya/f_ua (B.3(3)).
2. **Section:** Template | Custom.
   - Template: the six shapes with the live sketch (existing).
   - Custom: nodes and links tables (Excel paste) with the live sketch (existing).
   - **The sketch is the only section drawing besides Strain·Stress** (no separate Section view): once a
     result exists it also shows the flat widths, the governing plate lit and the mirror line (symmetry).
   - **Detection banner** (custom only): "Detected: I-section, symmetric about z-z only → bending about
     y-y uses B.6.3.3" from `detected_section.description` and `symmetry_used`; a **Wrong? Edit** link opens
     a dialog to set the section type and "symmetric about the bending axis" (sends `section_type` and
     `symmetric_about_axis`); after an override the banner says "set by you" (`symmetry_source`).
   - Geometry window (existing GeometryModal) with the Use buttons for W_el, W_pl and the B.6.3.3 axis
     positions (reference values, copied only on click).
3. **The current load case's inputs** (only that case's fields are shown):
   - Tension: A, holes.
   - Compression: A, k_σ per plate (or slenderness route), Ω, ν.
   - Bending: axis; W_el, W_pl; k_σ in bending; λ_LT; **M_c,Rd only when 0.2 < λ_LT ≤ 0.4**; the B.6.3.3
     inputs (depth, elastic axis, plastic axis, method) **only when the axis is not one of symmetry**.
   - Combined: N_Ed, M_y,Ed, M_z,Ed (or M_Ed for a CHS); per loaded axis the bending inputs; `rhs_*` or
     `i_b`, `i_t_f` only when the template/detection cannot give them.
4. **Factors:** γ_M0, Ω, ν (shared, typed once).
5. **Member (optional):** member type (Table 8.3) and λ̄ per axis for the B.2 member limits.
- Every field: label with symbol, unit, `?` help (existing input-help), empty by default, inline error from
  the API's 422 `detail` on the field it names.
- "Waiting for: …" items link to their fields (existing `goTo` behaviour).

### 3.3 Canvas views (one component each)

| View | Load cases | Content | Built from |
|---|---|---|---|
| Strain·Stress | tension, compression, bending | strain and stress through the depth, hardening hatched, forces and lever arm, neutral axis (moves for B.6.3.3) | StageDrawing + `frames` |
| 3D | tension, compression, bending | member deforming ×10, arrows press/pull, two forces / parts / field of arrows | Stage3D + `frames` |
| Material | all | B.4 curve true scale (schematic toggle), working point, ε_csm, f_csm, elastic–perfectly plastic line, gap shaded | material-model response |
| Slenderness | compression, bending, combined | base curve (B.6 or B.7) with the section's point, cap, branch | deformation part of the response |
| Interaction | combined | the interaction curve(s) from `curves` (B.21/B.22/B.25–B.29, the B.23 contour) with the design point green inside / red outside | combined response |

- **One strain slider** (frames index) under Strain·Stress and 3D, shared through the store.
- Views that do not apply to the load case are hidden, not disabled.
- Retired by these views: VisualisePage's `BendingProfile` and `SectionScene`, the engine-chart duplicates on
  the old pages (blocks, stress, base-curve figures there).
- **Not here (revised 2026-11-29):** a separate Section view (the inputs sketch does it), a Rules view (the
  decision path lives in the Results panel), and Compare (today's Explore moves to the mild-steel
  comparison phase, where "same load, less steel" redesigns it).

### 3.4 ResultsPanel
- **Headline:** the design resistance of the load case (`design_resistance`, `resistance`,
  `criterion` + verdict for combined) with unit and clause badge; for combined "satisfied / not satisfied
  (Annex B criterion only)".
- **Key values table** per load case (each row: name in words, symbol, value, unit, clause badge):
  - Tension: ε_csm,t/ε_y and which limit governs, f_csm,t, N_csm,t,Rd, gain over A f_y/γ_M0.
  - Compression: λ_cs and governing plate, ε_csm/ε_y, branch (B.15/B.16), f_csm, N_csm,Rd, gain.
  - Bending: symmetry (B.6.3.2/B.6.3.3), λ_cs, ε_csm/ε_y (ε_csm,max for B.6.3.3), α, M_el, M_pl,
    M_csm,c,Rd, M_csm,int,Rd when B.18, gain over M_pl.
  - Combined: n_csm, a_w/a_f or a, M_N values, α_csm, criterion, formula used.
- **Click a row** → `selectStep(trace step id)`: the view highlights the matching quantity where it can (e.g.
  ε_csm on the material curve) and the Working panel opens at that step.
- **Status & scope:** "Applies", or the not-applicable reason, or the waiting list; the B.2 scope checks
  from the summary (section type, slenderness, member limits: satisfied / not / not checked).
- **Decision path ("which rule applies?"):** every step of `decision_path` as a short vertical list
  (question → answer → clause), with the Explain why-line under each step when Explain is on. This is the
  rule map; there is no separate view for it.

### 3.5 WorkingPanel
- The full trace of the load case as one continuous document (existing `Working` rendering), grouped by
  clause, each step anchored (`id` = step index) for selection; a search box; "copy LaTeX" per step.

## 4. Explain layer (off until switched on)

- `src/explain/content.ts`: per concept a plain-language **question name** and a one-line **why**
  (ui-redesign-plan section 2a), keyed by clause; e.g. B.6.3.3: name "Bending about an axis that is not a
  mirror line", why "One side reaches its limit first, so this rule checks both sides."
- When Explain is on: the load-case control and result rows show the question names (clause as a badge);
  views show short annotations (callouts placed by the view, e.g. "strength the old method ignores" on the
  hatched area); each Results row has its why-line.
- **Concept diagrams** (small SVG components, used in Help and as Explain popovers): uniaxial vs biaxial
  (moment arrows about one axis, then two), axis of symmetry (mirror line over the section, unequal part
  highlighted), lateral–torsional buckling (beam twisting sideways, CSS animation), local buckling (plate
  ripple), interaction (curve with a point inside/outside).
- Explain off: clean dashboard, symbols and clause numbers only.
- **Built with each region, not as a separate pass (revised 2026-11-29):** M1 adds the switch and
  `content.ts`; every later milestone adds the names, why-lines and annotations for what it builds. The
  concept diagrams reuse `help/diagrams.tsx` where one exists; only the missing ones are drawn (uniaxial vs
  biaxial, mirror line, interaction).

## 5. Overview page: the summary on screen, the report in print (revised 2026-11-29)

One page instead of a Summary page and a Report page (same content, two densities).
- **On screen:** a title block (project name, date, tool version, EN 1993-1-4:2025 Annex B, "values
  outside Annex B are user inputs"); the B.3 table N_t,Rd = N_csm,t,Rd, N_c,Rd = N_csm,c,Rd,
  M_c,Rd = M_csm,c,Rd (y and z) and the combined criterion, each with status, value, clause and a link into
  its load case; the B.2 scope checks (satisfied / not satisfied / not checked, with the reason);
  "f_ya/f_ua used (B.3(3))" when it applies; per computed load case a collapsible block with its key values,
  decision path, main figure and full working.
- **In print ("Download PDF" → `window.print()`, `overview/print.css`):** every block expanded, A4, margins,
  a page break before each load case, no app chrome, figures as SVG/PNG. PDF v2 (server-side) only if v1
  is not good enough.

## 7. Home page: projects and the story

**Projects (top of the page):** "New project", the user's projects as cards (name, section in words,
grade, last edited, the load cases computed), and an **Examples** row (section 1.1). Opening a card opens
the workspace on that project.

**"Why stainless" (below, or a first-visit banner that scrolls to it):** four sections from
`ui-redesign-plan.md` section 0, each with a live figure from the API for the rolled I example:
1. the material is different (B.4 curve vs flat line, gap shaded);
2. traditional design wastes it (gain numbers: tension, compression, bending over M_pl);
3. the CSM gives it back safely (strain-limit picture, stocky vs slender);
4. "Try your own section" → the workspace.
Claims are only engine numbers or cited text.

## 8. Design system (`src/workspace/tokens.css`)
- Colours (CSS variables, light and dark): neutral greys for surfaces and text; one accent `#1f5fa8`
  (also in the architecture diagram); semantic `--ok` green, `--warn` amber, `--bad` red; compression
  orange and tension blue as the Stage uses now; hardening hatch.
- Type: system UI sans for chrome, tabular numbers for values (`font-variant-numeric: tabular-nums`);
  scale 12 / 13 / 14 / 16 / 20 / 24 / 32 px.
- Spacing 4 px base; radius 6 px; one shadow level for dialogs.
- Shared components in `components/ui.tsx` (extend, don't fork): Button, Segmented, Field, Badge (clause),
  Chip (status), Panel, Tooltip, Dialog, Switch.
- `styles.css` (2.8k lines) is replaced region by region; delete rules as their old markup goes (M8).

## 8a. Look and feel: it must not look AI-generated (user, 2026-11-29)

The yardstick is a serious engineering tool (IDEA StatiCa, RFEM, a well-made calculation sheet), not a
startup landing page. Every milestone is reviewed against this list.

| Don't | Do instead |
|---|---|
| Monospace for numbers, labels or headings (today's values use it) | One sans-serif UI font with `font-variant-numeric: tabular-nums` |
| ALL-CAPS letter-spaced small headings (today's "SECTION, TO SCALE (MM)") | Sentence case: "Section to scale, mm" |
| Huge hero numbers with tiny grey labels on every card | One headline value per load case; the rest in a table |
| Many font weights and sizes | The type scale of section 8, two weights (regular, semibold) |
| Purple/indigo gradients, gradient text, glows, neon, glassmorphism, blur | Neutral greys, one accent (steel blue), green/amber/red only for meaning |
| Dark "techy" theme by default | Light by default; dark as a choice |
| Rainbow pastel badges; coloured left-border callout boxes | Quiet clause badges; colour only for status |
| Shadows and rounded cards everywhere; cards inside cards | Flat panels, 1 px dividers; a shadow only on dialogs |
| Grids of stat tiles; three-column icon feature blocks | Tables and aligned columns; numbers right-aligned, units in their own column |
| Big centred hero sections, oversized whitespace | Dense but calm, laptop-first, the work in the middle |
| An icon before every heading or label; sparkles; emojis | Icons only where they aid recognition (3D, print, help) |
| Decorative blobs, dot/grid backgrounds, filler illustrations | The engineering drawings are the visuals |
| Marketing words ("Unlock", "Seamless", "Powerful", "Supercharge", "Insights"), exclamation marks, Title Case Everywhere, "Let's…" | Plain engineering language naming the quantity and the clause; sentence case |
| Walls of helper text under fields | Short label + `?` help; teaching lives in the Explain layer |
| Fake precision (546.38291 kN); mixed units | About three significant figures; kN, kN·m, N/mm² consistently |
| Default Plotly look (heavy grid, floating legend, rainbow) | One chart template matching the site: light grid, direct labels |
| 3D or animation for show | Drafting conventions (line weights, dimension lines, hatching); 3D only where it explains |
| Fade-in on scroll, bouncing, shimmer skeletons, toasts for everything | Motion only for real state changes; a small inline "calculating…" |

## 9. Retirement map

| Old | New home | Deleted in |
|---|---|---|
| `App.tsx` state, the tab bar, Dock, legacy `App.*` tests | store, TopBar, InputsPanel | M1 (App, tab bar, legacy tests), M2 (Dock) |
| Stage tab (`StagePage`, `CaseSwitch`, `Headline`, `StageControls`, `StepCards`, `WhatIf`) | load-case control, Strain·Stress/3D views, Results, Explain | M3 |
| Tension / Compression / Bending tabs | load cases in the workspace | M3 |
| Material tab, Deformation tab | Material and Slenderness views, the inputs sketch, Results, Working | M4 |
| Explore tab (`VisualisePage`, `BendingProfile`, `SectionScene`) | 3D view (one engine); Compare comes back in the comparison phase | M4 |
| Help tab | Help (TopBar) with the concept diagrams | M5 |
| Dead CSS in `styles.css` | `tokens.css` and region styles | with each milestone; last sweep in M6 |

## 10. Milestones (revised 2026-11-29: 7 instead of 9; one Sonnet agent each, in order)

| M | Scope | Done when |
|---|---|---|
| **M0** | Web tests green for code that survives (src/lib, shared components, api); the legacy old-tab `App.*` tests are excluded with a labelled comment | vitest green with the exclusion; tsc and build pass |
| **M1** | Store with projects (create, open, rename, duplicate, delete, export/import, localStorage) and the examples data file (with sources); home page with project cards and examples; URL; queries; Shell: TopBar, three columns, Working strip; `tokens.css`; Explain switch + `content.ts`; delete the old App, tab bar and legacy tests | projects persist across reloads; opening an example makes a copy; the shell renders every load case with placeholders |
| **M2** | InputsPanel: all groups, contextual fields (B.18 M_c,Rd, the B.6.3.3 axis inputs, combined actions and dimensions), the section sketch with flat widths/governing plate/mirror line, detection banner + Wrong? Edit dialog, waiting lists from the summary endpoint, inline 422 errors; Explain names for inputs; delete Dock | every input of every endpoint can be entered; nothing pre-filled |
| **M3** | Strain·Stress view (+ slider, forces) and 3D view; ResultsPanel (headline, key values, status/scope, decision path with why-lines); WorkingPanel with click-to-step; Explain annotations for these; delete the Stage and the three load tabs | tension, compression and bending are usable end to end |
| **★ Review** | **Stop for the user's review** (screenshots of each load case, Explain on and off; checked against section 8a with `visual-critique:critique-screen`) | the user approves or lists changes |
| **M4** | Material, Slenderness and Interaction views (`dataviz` skill first) with the chart template; combined fully usable; delete the Material, Deformation and Explore tabs | every chart comes from the API; one 3D engine left |
| **M5** | Overview page (summary on screen, report in print) with print PDF; the missing concept diagrams and the Help update | a report prints to a clean A4 PDF |
| **M6** | The Why-stainless story on the home page with live figures; last CSS sweep; accessibility audit; README screenshots | nothing of the old UI left; bundle size and test count reported |

Rough size: about 20–35 agent-minutes per milestone; M0 is smaller.

## 11. Decisions

| Decision | Answer |
|---|---|
| Workspace of projects; home lists projects and examples; opening loads its inputs | Yes (user, 2026-11-29) |
| PDF v1 by browser print | Yes (user, 2026-11-29) |
| Save inputs in the browser | Yes (user, 2026-11-29) |
| Fewer milestones, no Classic view, no separate Section/Rules/Compare views, Summary + Report merged into Overview, Explain built per milestone | Yes (user asked to cut redundancy, 2026-11-29) |
| Tab names | Open: settle at the review after M3 |
