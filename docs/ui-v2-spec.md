# UI v2: the workspace as designed in Claude Design (Modernist)

Source: Claude Design project "Stainless steel CSM mockups", file `stainless-csm v2.dc.html` (project id
cad4e46e-9060-43df-a2ab-8044d70edd40), read on 2026-11-30 with the DesignSync tool (needs `/design-login`). The design
system is "Modernist" (`_ds/modernist-.../styles.css`, `readme.md` in the same project). The mockup is a layout
reference only. **Every value in the real site comes from the engine through the API; nothing in the mockup's numbers
is hard-coded in the site.** Where this file and `docs/ui-build-plan.md` disagree (colours, corner radius, layout),
this file wins (user chose the v2 design, 2026-11-30). All rules of `ui-build-plan.md` sections 0, 1 (state, data) and
8a (must not look AI-made) still apply.

## 1. Look (Modernist)

- Flat, square, ink on a light ground, one accent. Corner radius 0 everywhere. Strong 2 px rules
  (`--color-divider`) between the main regions only; inside a region use 1 px `--color-neutral-300` rules or none.
- Tokens (take them from `styles.css`, never hard-code): ground `--color-bg` #f3f2f2, text `--color-text` #201e1d,
  accent `--color-accent` #ec3013 (links and small emphasis use `--color-accent-700`), ramps `--color-neutral-100..900`,
  `--color-accent-100..900`. Font: Archivo for headings and body (`--font-heading`, `--font-body`), tabular numbers on.
  Formulas and symbols: italic serif (Times New Roman stack) like the paper; render with KaTeX as in the build plan.
- Focus ring `2px solid var(--color-accent)`, offset 2 px; hover tint from the accent ramp; disabled 45 % opacity.
- Status colours (not in the system, used for status dots and the gain text): green #2f7d4f, amber #b7791f, grey
  `--color-neutral-400`. Load colours in drawings: compression orange stroke #b5703f fill #e7c2a6; tension blue stroke
  #4f7aa6 fill #bccde0. Hatching (45 degrees, ink lines) marks the strength above f_y that strain hardening adds.
- Icons: Lucide, only where they carry meaning (chevron, arrow between decision steps). No icon decoration.
- Labels flush left, including inside buttons. No centred copy, no gradients, no shadows, no rounded chips.

## 2. Layout (1280 px wide minimum; laptop first)

Grid rows: top bar 48 px / main (fills the height) / bottom drawer (auto).

**Top bar.** `stainless-csm` (semibold) / project name. Load-case tabs (Tension, Compression, Bending, Combined), each
with a 7 px square status dot (green computed, amber not applicable or too slender, grey empty or waiting); active tab
has a 2 px accent underline. Right side: Explain switch (32x18 track, square thumb, accent when on), Overview, Help.
When Explain is on the tabs read Pull, Squeeze, Bending, Squeeze + bending; off: Tension, Compression, Bending, Combined.

**Left column, 300 px, scrolls.** Five collapsible steps with a numbered square (22 px; a check on solid ink when
complete, accent border when it is the next thing to fill, grey border for the optional step):
1. Material (grade, f_y, f_u, E), 2. Section (shape and dimensions), 3. the load case's own inputs (title in plain words
when Explain is on, for example "Squeeze: what the section needs"), 4. Factors (γ_M0, Ω, ν), 5. Member, optional (λ̄_y,
λ̄_z, for the scope check only). Each field is one row: name and symbol, a right-aligned input with a 1.5 px bottom
border (accent on focus, accent-400 while empty), the unit. Empty fields show an en dash placeholder. Nothing is
pre-filled; examples load only by the user's choice (rule 0 of the build plan). A note under the step appears where
extra fields can appear (for bending: B.18 M_c,Rd when 0.2 < λ̄_LT <= 0.4, B.6.3.3 inputs for non-symmetric shapes).
Footer line: where the values came from.

**Right column, three rows.**
1. *Result header* (min 92 px, 2 px rule below): the question (Explain on) or "Design resistance", the headline value
   (32 px semibold) with unit, symbol with subscript, and a clause badge (1 px outline box, 11 px); next to it the gain
   line ("+22 % more than traditional design (544 kN)" in green) and a **comparison bar**: grey part = traditional
   resistance, accent part = CSM extra, two tick labels (traditional value, CSM value); the one-sentence "why" and a
   link "How the rule was chosen" that opens the drawer (Explain on). While a run is in progress the header dims to
   45 % and says "calculating…". When no result: a status block (dot, bold title, body) for empty project, not applicable
   (λ̄_LT above 0.4), too slender (λ_cs above 1.60), combined waiting for inputs.
2. *Canvas*: view tabs (text with 2 px underline) and, right-aligned, a one-line hint (Explain on). One view fills the
   area (see 3). Below it the load slider "Load it": range input, marks "unloaded", "first yield" (at 1/limit of the
   track; "unloaded" hidden when the two are close), "limit", and a read-out "3.4 x first yield, M = 41.2 kN·m" at the
   right.
3. *Bottom drawer* (collapsed to a 40 px tab row by default, 2 px rule above): tabs **Decision path** ("How the rule was
   chosen" when Explain is on), **Key values**, **Full working**; clicking a tab opens it, clicking again closes it.
   Decision path: horizontal chain of step boxes (270 px, neutral-200 fill: "Step n", the question, the answer in
   bold with a clause badge, the why-line when Explain is on) joined by arrows, ending in a Result box with a 2 px ink
   border. Key values: four-column grid of rows (symbol, name, value, unit, clause) with 1 px rules, max height 240 px.
   Full working: rows of number, symbol, description, formula with numbers substituted, result, source; max height
   260 px. These come from the engine trace (`CalcTrace`), including printed substitutions and sources.

## 3. Canvas views (one at a time, switched by the view tabs)

- **Strain · stress** ("What happens inside" with Explain on): four aligned panels, labels Section / Strain / Stress /
  Forces. Section outline to scale with dimension lines; strain diagram (triangle or rectangle), stress diagram clipped
  by dashed lines at ±f_y with the hatched part beyond; neutral axis dashed line (bending); resultant forces as arrows
  with labels (F_c "pushes", F_t "pulls") and the lever arm dimension; hover line across the panels. Values come from
  the engine's stage frames (returned inside the bending, compression and tension responses; check `apps/web/openapi.json`), not computed in the browser. Annotation "hatched: extra
  strength from strain hardening, ignored by traditional design" when Explain is on and strain is above 1.5 x first
  yield.
- **Material** ("Why stainless is stronger"): stress against strain as a multiple of first yield, the B.4 curve in ink,
  the traditional flat line at f_y dashed grey, the area between them hatched, a dashed vertical at the strain limit,
  and an accent dot at the current slider strain with its label. Real curve from the material model endpoint.
- **Slenderness** ("How far it may strain"): allowed strain ε_csm/ε_y against λ_cs (base curve B.6/B.7), dashed lines at
  0.68 (stocky | slender) and 1.60 (CSM limit), the cap min(Ω, C_1 ε_u/ε_y), and the accent dot for this section with
  its label. Compression and bending only.
- **Interaction** (Combined load case): not in the mockup; design from the same language (N-M curve, load point, normal
  method envelope in grey). Show it only when forces are entered.
- Tension has Strain·stress and Material; Compression and Bending have all three; Combined has Interaction.

## 4. Behaviour

- One store (build plan section 1.1). Typing recomputes (debounced); the slider drives every view.
- Explain switch swaps terminology and adds why-lines and hints; off until the user switches it on.
- States per load case: computed, calculating, not applicable, too slender, empty project, waiting (combined). Each
  has its own status block text (see section 2) taken from the API's scope and error messages, not invented.
- Overview: resistances and scope tables with a print button (A4 print layout still to design).
- Not designed yet: Help pages, dark theme, the custom section editor (nodes and plates tables), A4 print, Home
  (projects and the "Why stainless steel" story; the first mockup `stainless-csm.dc.html` in the same project has a
  Home and an Overview). Build these from the same language.

## 5. What the engine already provides for this (since the mockup)

Deflection (9.2), B.18 with M_c,Rd computed from 8.2.4 when not typed (section templates), cold-formed f_ya and f_ua
(5.1.2.3) as a material option, finite strip sigma_cr,cs (engine and report only, **not wired to the API or the
site**), 7.4.3.5. The site must say plainly where something is not available (finite strip: "σ_cr,cs from the plate
formula B.9; the finite strip value is in the report only"; angles: "mid-distance approximation of B.6.3.3(3) used").
