# Website redesign: one professional workspace

Status: **plan only.** Agreed 2026-11-29. Building starts **after every CSM clause is in the backend**
(see `plan.md`, section 4, and `docs/clause-timing.md`). Section 4j of `plan.md` (tabs by load case) is
superseded by this file.

## 0. The purpose (user, 2026-11-29)

The project exists to **remove the entry barrier to stainless steel**: make the calculation simple, show
**why stainless steel performs better than traditional design credits**, and make it visible. Every page is
judged against that.

**The story, told by a "Why stainless" home page that ends in the user's own section:**

1. **The material is different.** The B.4 curve beside the flat elastic–perfectly plastic line that
   traditional design assumes; the gap is labelled as the strength traditional design leaves unused.
2. **Traditional design wastes it.** The gain over the yield-based reference for the user's section
   (already computed: `above_yield`, `above_plastic`; for the worked example +22 % tension, +3.8 %
   compression, +19 % bending over M_pl).
3. **The CSM gives it back, safely.** The strain limit from local buckling: stocky sections gain most,
   slender sections are protected. The Section Stage animation is the proof.
4. **Try your own section.** Every number comes from the engine with its clause, so it can be checked.

**"Same load, less steel":** for a required resistance, find the thinnest version of the section that carries
it with the CSM and with the yield-based reference, and report the material saved. Reuses the
thickness-scaling of Explore/Compare. This is the most persuasive single result; it needs a small engine
addition (a search over the thickness factor), planned after the clauses.

**Credibility rules:**
- Claims come from the engine's numbers or from cited sources, never from marketing text.
- A comparison with carbon steel (curves, cost, durability) uses data outside EN 1993-1-4: only as cited,
  typed inputs (for example a grade from EN 1993-1-1 or EN 10025), never implied. Without it the story is
  "stainless designed the new way against the old way", which the tool proves by itself.
- Corrosion resistance and life-cycle advantages are shown as cited text (Annex A corrosion classes are
  already in the grade list), not as computed results.

## 1. The problem

Two ways of dividing the site compete, and every visual has two or three homes:

| Visual or value | Where it appears today |
|---|---|
| Material curve (stress–strain, B.4) | Material tab, Tension tab, Compression tab, Stage step card |
| Base curve (ε_csm/ε_y against slenderness, B.5) | Deformation tab, Compression tab, Stage step card |
| Stress through the depth | Stage drawing (`StageDrawing`), Bending tab (engine `blocks_figure`), Explore (`BendingProfile`) |
| 3D section | Stage 3D cut (`Stage3D`), Explore (`SectionScene`): two separate 3D engines |
| Calculation working | Every clause tab, and again inside the Stage cards (`Working`) |
| Headline resistance | Stage headline and the top of each clause tab |

The same thing is drawn by different code in different places, so it can disagree, and the user does not
know where to look.

## 2. The design: a fixed workspace where each thing has one home

```
┌──────────────────────────────────────────────────────────────────────────────────┐
│ stainless-csm   Project ▾   [Tension][Compression][Bending][Combined]  Summary  Report │
├────────────────┬──────────────────────────────────────────────┬──────────────────┤
│ INPUTS         │ VIEW  [Section][Strain·Stress][3D]            │ RESULTS          │
│ ▸ Material  ✓  │       [Material][Slenderness][Compare]        │ key values, one  │
│ ▸ Section   ✓  │                                              │ table, clause    │
│ ▸ Load case    │   one large canvas for the selected view     │ badge on each;   │
│ ▸ Factors      │   and load case; one strain slider shared    │ click a value →  │
│                │   by every view                              │ highlight + open │
│                │                                              │ its working      │
├────────────────┴──────────────────────────────────────────────┴──────────────────┤
│ WORKING ▾  the calculation for this load case, step by step, with sources          │
└──────────────────────────────────────────────────────────────────────────────────┘
```

Rules:

1. **Inputs only on the left.** The dock becomes a structured panel: Material, Section, the inputs of the
   chosen load case, Factors (γ_M0, Ω). Each group shows done or waiting. Inputs appear nowhere else.
2. **Load case in the top bar**, with **Summary** and **Report** beside it. The clause tabs (Material,
   Deformation, Tension, Compression, Bending) are removed: material and slenderness are steps of every load
   case, not destinations.
3. **One canvas, several views.** Each view is drawn by one component, used everywhere:
   - Section: the drawing to scale, plates, governing plate, flat widths
   - Strain·Stress: strain and stress through the depth with the forces (today's Stage drawing)
   - 3D: the 3D cut (one 3D engine; `SectionScene` retired)
   - Material: the B.4 curve with the working point
   - Slenderness: the base curve with the section's point (and the finite-strip signature curve when that
     route is chosen)
   - Compare: stocky against slender (today's Explore), later grades and sweeps
   The strain slider is shared: moving it updates whichever view is open.
4. **Results on the right.** One compact table of the key values of the load case, each with its clause
   badge. Every value appears once. Clicking a value highlights it in the view and opens its step in the
   working.
5. **Working at the bottom.** The full calculation of the load case as one continuous document (formula,
   substitution, result, source), collapsible. It replaces the scattered `Working` panels.
6. **Explain layer, off until switched on (changed 2026-12).** Annotations on the canvas and short "what this means" notes in the
   results (today's step cards and help text). An engineer turns it off and keeps a clean dashboard; the
   setting is remembered.
7. **One design system.** Type scale, colour tokens (light and dark), unit formatting, status chips, empty,
   waiting and error states, laptop-first dense layout (see the `laptop-first` note). No stacked prototype
   cards down a long page.

### Load cases and the other pages

- **Tension, Compression, Bending:** as above. Bending covers B.6.3.2, B.6.3.3 and B.18 in one page: the
  results table shows which applied and why (axis of symmetry or not, λ_LT range).
- **Combined (B.6.4):** main view is the interaction curve (or surface for biaxial) with the design point;
  inputs add N_Ed, M_y,Ed, M_z,Ed; results show the criterion value and "satisfied / not satisfied"
  (the one decided exception).
- **Summary (B.1–B.3):** every CSM resistance of the section in one table, the applicability checks, and the
  flow from inputs to resistances.
- **Report:** see section 3.
- **Help:** stays, reached from the top bar and from the `?` beside each input.

## 2a. Explaining the clauses to people who don't know them (user, 2026-11-29)

Most users do not know what B.6.3.3, "uniaxial" or "biaxial" mean. The site leads with the **question each
rule answers and a picture**; the clause number is a small badge for experts.

1. **Names are questions.** "Can it carry this squeeze?" (B.6.2); "Can it carry this bending?" with the
   reason the rule changes ("is the bending axis a mirror line of the section?", B.6.3.2 or B.6.3.3);
   "The beam may twist sideways, so the gain is reduced" (B.18); "Bending about one axis plus a squeeze"
   (uniaxial, B.21/B.22/B.25–B.27); "Bending about two axes at once plus a squeeze" (biaxial, B.23).
2. **"Which rule applies?" map.** A small flowchart per load case with the user's path lit: mirror line or
   not; braced against twisting (λ_LT ≤ 0.2, 0.2–0.4, > 0.4); one axis or two; stocky (λ ≤ 0.6) or
   slender. It shows why this clause and not another.
3. **A picture per concept** (Explain layer): moment arrows about one axis then two (uniaxial, biaxial);
   a mirror line over the section with the unequal part highlighted (symmetry); a beam twisting sideways
   (λ_LT); a compressed plate rippling (strain limit); the interaction curve with the load point inside
   (green) or outside (red) (combined loading).
4. **A one-line "why" on every rule**, e.g. B.6.3.3: "Not mirror-symmetric, so one side reaches its limit
   first; this rule checks both sides."
5. **Help pages per concept:** picture, plain explanation, when it applies, the formula, the user's own
   numbers. Beginners see questions and pictures; experts expand the formulas.

**Backend support:** the engine returns a structured **decision path** (question, answer, clause) for each
result, so the map is drawn from the engine, not re-derived in the browser. Built with B.1–B.3.

## 3. Report: a tab and a PDF

- **Report tab:** a print-style page that assembles the whole calculation: project and inputs (with their
  sources), section drawing, then each load case's working and key figures, then the summary. Same content
  as the Working panels, laid out as a document.
- **PDF export:** a "Download PDF" button on the Report tab. Recommended: generate it on the server from the
  engine's trace (the trace already holds formula, substitution, value, unit, LaTeX and source for every
  step), so the PDF does not depend on the browser and matches the engine exactly. The route and the
  renderer are decided when the report work starts (options: an HTML report rendered to PDF by a headless
  browser, or LaTeX). The report states the tool version, the standard (EN 1993-1-4:2025, Annex B) and that
  values outside Annex B are user inputs.

## 4. Sections: templates and custom

- **Section group:** one choice, Template or Custom.
  - Template: the six Annex B shapes from dimensions, with the live sketch (as today).
  - Custom: the nodes and links tables (Excel paste) with the live sketch.
- **Detection for custom sections** (backend step queued before B.6.4): the engine reads the shape (I,
  channel, T, angle, RHS, or "not an Annex B shape"), the symmetry (doubly, mono about y-y or z-z,
  asymmetric), the plate roles (internal, outstand) and the dimensions h, b, t, t_f. The panel shows
  for example "Detected: I-section, symmetric about z-z only, so bending about y-y uses B.6.3.3".
  **Decided 2026-11-29: automatic.** The detected type and symmetry are used at once and shown in the
  Section group with a "Wrong? Edit" link that opens a dialog where the user corrects the type, the
  symmetry or the dimensions. A correction is kept and marked "set by you" in the working.
- Mismatch between a chosen type and the detected one is a visible warning, not a silent choice.

## 5. How it gets built (after the clauses)

1. **Map** every item the old tabs show and where it moves (extend the table in section 1). Nothing is
   deleted until its new home exists.
2. **Prototype:** one clickable single-file mock with the example's real data, as for the Section Stage
   (`docs/prototypes/`). Visual and UX design goes to Fable (the `model-use` note); the user approves or
   corrects it.
3. **Port by Sonnet**, one area at a time: shell and panels; views (one component each, retiring the
   duplicates); results table; working panel; Explain layer; Combined and Summary; Report tab; PDF route.
4. **Tests:** the `App.*.test.tsx` suites that name tabs are rewritten with each step; fix the known failing
   web tests first so regressions are visible.
5. **Paper and README screenshots** are recaptured from the new workspace.

## 6. Decisions

| Decision | Answer |
|---|---|
| Explain layer default | Off (changed from On, 2026-12) |
| Report | A Report tab and a PDF export (2026-11-29) |
| When to build | After all CSM clauses are in the backend (2026-11-29) |
| Custom-section detection | Automatic, with a "Wrong? Edit" dialog to correct it (2026-11-29) |
| PDF renderer (headless browser HTML or LaTeX) | Open, decided when the report work starts |
| Tab names, order of Summary and Report | Open, settled with the prototype |
