# UI requirements: stainless-csm

A self-contained brief for designing and building the user interface of **stainless-csm**, a web tool for the
design of stainless steel cross-sections by the **Continuous Strength Method (CSM)** of
**EN 1993-1-4:2025, Annex B**. Everything a designer or UI generator needs is in this file: purpose, screens,
every input and output field, states, visual rules and sample data.

---

## 1. Purpose and audience

**Why the product exists.** Stainless steel is under-used in structures because its design rules are
unfamiliar and the calculations are long. Traditional design also ignores stainless steel's strain
hardening (it keeps getting stronger after yield), so it under-rates the material. The CSM credits that
strength safely. This tool makes the CSM calculation quick, shows every step with the clause behind it, and
**shows visually why stainless steel performs better than traditional design credits**. It is open source.

**Users.** Structural engineers and engineering students. Many do not know the clause numbers, so the UI
must explain in plain language ("Explain" layer) while staying precise for experts.

**What the UI must achieve.**
1. Make the calculation easy: enter material and section, get resistances immediately.
2. Make it understandable: pictures of what happens in the section, the rule that applied and why.
3. Make it trustworthy: every number shows its clause or source; nothing is pre-filled or assumed.
4. Make it persuasive: show the extra strength the CSM recovers compared with traditional design.

---

## 2. Global rules (non-negotiable)

- **Nothing is pre-filled.** Every input starts empty. Values appear only when the user types them or opens
  an example project (whose values each show a source).
- **Every number shown has a label, a unit and its clause or source** (for example "B.20", "Table 5.1",
  "your input", "geometry").
- **Units:** N, mm and N/mm² internally; show forces in kN, moments in kN·m, stresses in N/mm², lengths in
  mm, section moduli in mm³, second moments in mm⁴. About three significant figures.
- **Symbols are typeset** with real subscripts and superscripts (M<sub>csm,c,Rd</sub>, ε<sub>csm</sub>/ε<sub>y</sub>,
  f<sub>y</sub>), never with underscores. Formulas in the working are rendered math (KaTeX-style).
- **Laptop first:** designed for 1366–1920 px wide screens. Must not break at 1280 px. Phones are not a target.
- **Light theme by default**, dark theme available.
- **Accessibility:** keyboard reachable, visible focus, WCAG AA contrast, labels on every input.

---

## 3. Look and feel: professional engineering software, not an AI-generated page

The yardstick is IDEA StatiCa, RFEM or a well-made calculation sheet, **not** a startup landing page.

| Don't | Do instead |
|---|---|
| Monospace fonts for numbers, labels or headings | One sans-serif UI font with tabular numerals |
| ALL-CAPS, letter-spaced small headings | Sentence case everywhere ("Section to scale, mm") |
| Huge hero numbers with tiny grey labels on every card | One headline value per load case; the rest in tables and small charts |
| Many font weights and sizes | A fixed type scale (12/13/14/16/20/24/32 px), two weights |
| Purple/indigo gradients, gradient text, glows, neon, glassmorphism, blur | Neutral greys + **one accent (steel blue #1f5fa8)** + green/amber/red only for status |
| Dark "techy" theme by default | Light by default |
| Rainbow pastel badges; coloured left-border callout boxes | Quiet clause badges; colour only for meaning |
| Shadows and rounded cards everywhere, cards inside cards | Flat panels on a tonal page (#f5f6f8 page, white panels), 1 px dividers, 6 px radius, shadow only on dialogs |
| Grids of stat tiles; three-column icon feature blocks | Tables with right-aligned numbers and a unit column; small purposeful charts |
| Big centred hero sections, oversized whitespace | Dense but calm; the work in the middle |
| An icon before every heading; sparkles; emojis | Simple line icons only where they aid recognition (view tabs, print, help) |
| Decorative blobs, dot/grid backgrounds, filler illustrations | Engineering drawings are the visuals |
| Marketing words ("Unlock", "Seamless", "Powerful", "Supercharge", "Insights"), exclamation marks, Title Case | Plain engineering language naming the quantity and the clause |
| Walls of helper text under fields | Short label + a "?" help popover; teaching lives in the Explain layer |
| Fake precision (546.38291 kN), mixed units | ~3 significant figures; consistent units |
| Default chart-library look (heavy grid, floating legend, rainbow) | One chart style: light grid, direct labels, the site's colours |
| Animation for show (fade-in on scroll, bouncing, shimmer) | Motion only for real state changes (the strain slider, opening a panel) |

**Drawing conventions:** thin dimension lines with arrowheads; compression in a muted orange, tension in a
muted blue; the stress above f<sub>y</sub> (gained by strain hardening) is hatched; neutral axis dashed.

---

## 4. Information architecture

```
Home (projects + examples + "Why stainless")
 └─ Project workspace
     ├─ Load case: Tension | Compression | Bending | Combined   (top bar)
     ├─ Views: Strain·Stress | 3D | Material | Slenderness | Interaction (combined only)
     └─ Overview (all resistances + scope; prints as the PDF report)
Help (concepts with diagrams, symbol glossary)
```

- **Projects** are saved in the browser. Each project = a name + all inputs + its last load case and view.
- **URL:** `#/` home; `#/p/<projectId>/<loadCase>/<view>` workspace (back/forward work).

---

## 5. Screens

### 5.1 Home

1. **Header:** product name "Stainless steel: Continuous Strength Method", "New project" button.
2. **Your projects:** cards. Each card: project name; a small section thumbnail (I, channel, T, angle, RHS,
   CHS outline); section in words ("RHS 100×50×4"); grade ("1.4401"); load cases computed with their
   resistances ("Bending 12.4 kN·m · Compression 210 kN"); a tiny gain bar (CSM vs traditional); "edited 2 h
   ago". Card menu: open, rename, duplicate, export (file), delete.
3. **Examples:** cards with thumbnail and a one-line "what it shows". Opening one creates the user's own
   copy.
   - Rolled I-section 200×100×5.6×8.5, grade 1.4301: all load cases; the worked example.
   - Unequal-flange I-section (custom, drawn from nodes): automatic shape detection; bending about an axis
     that is not a mirror line (B.6.3.3).
   - RHS with compression and bending (combined loading, B.6.4.1).
   - CHS with compression and bending (B.6.4.3).
   - Slender welded I-section 300×150×4×6: a section that buckles before yield (B.15).
   - SHS 80×80×4 from the SCI Design Manual, Design Example 15: validation against a published result.
4. **Why stainless steel** (a story in four short parts, each with a live figure):
   1. *The material is different:* the bilinear stress–strain curve (elastic, then a hardening line to
      f<sub>u</sub>) over the flat elastic–perfectly-plastic line of traditional design; the gap shaded and
      labelled "strength traditional design leaves unused".
   2. *Traditional design wastes it:* gains for the rolled I example: +22 % tension, +3.8 % compression,
      +19 % bending over M<sub>pl</sub> (small bars).
   3. *The CSM gives it back safely:* two small section outlines: a stocky one gaining strength, a slender
      one protected by a lower strain limit.
   4. *Try your own section* → New project.

### 5.2 Workspace (main screen)

```
┌ Top bar 48 px ─────────────────────────────────────────────────────────────────────────┐
│ brand · project name ▾ · [Tension●][Compression●][Bending●][Combined○] · Overview       │
│                                                   Explain (switch, on) · Help · theme · Log out │
├ Inputs 320 px ──┬ Canvas (fills) ─────────────────────────────┬ Results 340 px ────────┤
│ grouped forms   │ 2×2 views (or one view large) + one slider    │ headline, bars,        │
│                 │                                              │ table, rule path       │
├─────────────────┴──────────────────────────────────────────────┴────────────────────────┤
│ Working ▾ (collapsed 40 px; expands to show every calculation step)                     │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

- **Top bar:** load-case control with a status dot each (green computed, grey waiting for inputs, amber not
  applicable, red error). "Explain" switch, off until switched on. "Log out" only when login is enabled.
- **Inputs (left):** see section 6. Collapsible to a 48 px rail.
- **Canvas (centre):** default a **2×2 grid** of the views for the current load case; a toggle switches to
  one large view. One **strain slider** under the canvas drives every view (from zero strain to the strain
  limit; marks at "unloaded", "first yield", "limit").
- **Results (right):** see section 7. Collapsible.
- **Working (bottom):** the full calculation as a document; collapsed by default; clicking a result value
  opens it at that step.

### 5.3 Overview (on screen) / Report (in print)

- Title block: project name, date, tool version, "EN 1993-1-4:2025, Annex B", "Values outside Annex B are
  user inputs".
- **Resistances (B.3):** table with rows N<sub>t,Rd</sub> = N<sub>csm,t,Rd</sub>, N<sub>c,Rd</sub> = N<sub>csm,c,Rd</sub>,
  M<sub>c,Rd</sub> = M<sub>csm,c,Rd</sub> (per axis; plus M<sub>csm,int,Rd</sub> when the B.18 interpolation applies),
  combined loading; columns: status chip, value, unit, clause, link to the load case.
- **Scope (B.2):** checks with status chips (satisfied / not satisfied / not checked) and the reason.
- Per load case: a collapsible block with key values, the decision path, the main figure and the working.
- **"Download PDF"** opens the browser's print dialog with a print layout (A4, every block expanded, page
  break per load case, no app chrome).

### 5.4 Help
Concept pages with small diagrams: uniaxial vs biaxial bending; axis of symmetry (mirror line); lateral–
torsional buckling (a beam twisting sideways); local buckling (a plate rippling); the interaction curve;
the CSM material model; a symbol glossary (symbol, meaning, unit, clause).

---

## 6. Inputs (left panel)

Groups, each with a done/waiting mark and the number of fields still empty. A "Waiting for: …" list links to
each empty required field. Errors from the server appear inline on the field they name. Every field has a
"?" help popover (what it is, why it is needed, where it comes from, its source).

### 6.1 Material
| Field | Symbol | Unit | Notes |
|---|---|---|---|
| Grade | – | – | Dropdown of the 15 EN 1993-1-4 Table 5.1 grades in the tool (1.4003, 1.4301, 1.4307, 1.4401, 1.4404, 1.4435, 1.4571, 1.4482, 1.4162, 1.4362, 1.4062, 1.4462, 1.4662, 1.4410, 1.4501), with the corrosion class; picking one fills f<sub>y</sub>, f<sub>u</sub> and family, which stay editable; otherwise "Custom" |
| Family | – | – | austenitic / duplex / ferritic |
| Yield strength | f<sub>y</sub> | N/mm² | |
| Ultimate strength | f<sub>u</sub> | N/mm² | must exceed f<sub>y</sub> |
| Modulus of elasticity | E | N/mm² | typed |
| Enhanced by cold forming | f<sub>ya</sub>, f<sub>ua</sub> | – | checkbox; marks f<sub>y</sub>, f<sub>u</sub> as average enhanced values (B.3(3)) |

### 6.2 Section
A choice: **Template** or **Custom**.

**Template** (with a live sketch to scale, dimension lines, and after a result the flat widths, the governing
plate highlighted and the mirror line drawn):

| Shape | Fields (mm) |
|---|---|
| I-section | fabrication (rolled / welded), h, b, t<sub>w</sub>, t<sub>f</sub>, r (rolled) or s weld leg (welded) |
| Channel | fabrication, h, b, t<sub>w</sub>, t<sub>f</sub>, r or s |
| T-section | fabrication, h, b, t<sub>w</sub>, t<sub>f</sub>, r or s, c<sub>stem</sub> (stem flat width) |
| Angle | h (longer leg), b, t, r (root radius) |
| Rectangular hollow section (RHS) | h, b, t, r<sub>o</sub> (outer corner radius, 0 for sharp) |
| Circular hollow section (CHS) | d, t |

**Custom** (any section of flat plates): two editable tables, pasteable from Excel:
- Nodes: id, x (mm), y (mm).
- Links (plates): from node, to node, thickness t (mm), plate buckling factor k<sub>σ</sub>.
- **Detection banner** under the sketch: "Detected: I-section, symmetric about z-z only, so bending about
  y-y uses B.6.3.3" (or "Not one of the Annex B shapes: …" with the reason). A **"Wrong? Edit"** link opens a
  dialog to set the section type and "symmetric about the bending axis: yes/no"; after an override the
  banner says "set by you".

**Section properties** (a "Geometry" window): area A, centroid, I<sub>y</sub>, I<sub>z</sub>, W<sub>el,y</sub>,
W<sub>el,z</sub>, W<sub>pl,y</sub>, W<sub>pl,z</sub>, plastic and elastic neutral axes, shear centre. Labelled
"geometry, not a rule of EN 1993-1-4". Each value has a **Use** button that copies it into a design input;
nothing is copied automatically.

### 6.3 Load-case inputs (only the current load case's fields are shown)

**Tension:** area A (mm²); "section has holes" (checkbox; if checked the CSM does not apply and the tool says
so).

**Compression:** area A (mm²); how the local buckling stress is found ("Slenderness from"): plates of the
template with k<sub>σ</sub> per plate role (web, flange, stem, leg), or plates typed one by one (flat width b̄,
thickness t, k<sub>σ</sub>), or a typed σ<sub>cr,cs</sub> (N/mm²) with the section family; for a CHS no k<sub>σ</sub>.

**Bending:**
| Field | Symbol | Unit | When shown |
|---|---|---|---|
| Axis of bending | y-y major / z-z minor | – | not for CHS |
| Sagging / hogging | – | – | for sections not symmetric about the axis |
| Elastic section modulus | W<sub>el</sub> | mm³ | always ("Use" from geometry) |
| Plastic section modulus | W<sub>pl</sub> | mm³ | always |
| Plate buckling factors in bending | k<sub>σ</sub> | – | per plate role (the bending values differ from compression) |
| Lateral–torsional slenderness | λ̄<sub>LT</sub> | – | always; above 0.4 the CSM does not apply |
| Bending resistance of 8.2.4 | M<sub>c,Rd</sub> | kN·m | **only when 0.2 < λ̄<sub>LT</sub> ≤ 0.4** (B.18) |
| Section depth along the bending direction | h<sub>b</sub> | mm | **only when the axis is not one of symmetry** (B.6.3.3) |
| Elastic neutral axis from the tension fibre | z<sub>el</sub> | mm | same |
| Plastic neutral axis from the tension fibre | z<sub>pl</sub> | mm | same, only for the "midway" method |
| Design-axis method | – | – | same: "midway" (printed approximation) or "equilibrium" |

**Combined (compression + bending):**
| Field | Symbol | Unit | When shown |
|---|---|---|---|
| Axial compression | N<sub>Ed</sub> | kN | always |
| Moment about y-y | M<sub>y,Ed</sub> | kN·m | RHS, I-section |
| Moment about z-z | M<sub>z,Ed</sub> | kN·m | RHS, I-section |
| Moment (CHS) | M<sub>Ed</sub> | kN·m | CHS (or M<sub>y,Ed</sub> + M<sub>z,Ed</sub>, combined as the resultant) |
| Bending inputs per loaded axis | W<sub>el</sub>, W<sub>pl</sub>, λ̄<sub>LT</sub>, M<sub>c,Rd</sub> | | for each axis with a moment |
| RHS dimensions b, h, t | | mm | only if the section does not provide them |
| I-section flange width and thickness | b, t<sub>f</sub> | mm | only if not provided (e.g. unequal flanges) |
Channels, T-sections and angles: "Combined loading in Annex B covers RHS, I-sections and CHS only."

### 6.4 Factors (typed once, shared)
Partial factor γ<sub>M0</sub>; plastic deformation parameter Ω (the standard recommends 15 unless a National
Annex differs; still typed); Poisson's ratio ν.

### 6.5 Member (optional)
Member type (from Table 8.3: hot rolled and welded I-sections; cold-formed RHS; cold-formed CHS; hot finished
RHS; hot finished CHS; welded box; cold-formed lipped channels and hat sections; other open sections) and the
member slenderness λ̄ per axis. Used only for the B.2 scope check; without them that check says "not checked".

---

## 7. Outputs (results panel, canvas, working)

### 7.1 Per load case (results panel)
1. **Headline:** the design resistance with unit and clause badge, and the gain over traditional design.
   - Tension: N<sub>csm,t,Rd</sub> (B.12), gain over A f<sub>y</sub>/γ<sub>M0</sub>.
   - Compression: N<sub>csm,Rd</sub> (B.15 or B.16), gain over A f<sub>y</sub>/γ<sub>M0</sub> (negative for slender sections).
   - Bending: M<sub>csm,c,Rd</sub> (B.19 or B.20), or M<sub>csm,int,Rd</sub> (B.18) when 0.2 < λ̄<sub>LT</sub> ≤ 0.4; gain over M<sub>pl</sub>.
   - Combined: the criterion value and **"satisfied" / "not satisfied"** labelled "Annex B criterion only".
2. **Gain bars ("CSM vs traditional"):** e.g. bending: M<sub>el</sub>, M<sub>pl</sub>, M<sub>csm,c,Rd</sub>.
3. **Load cases at a glance:** the four load cases with their resistance or status.
4. **Key values table** (name in words, symbol, value, unit, clause badge; numbers right-aligned):
   - Tension: ε<sub>csm,t</sub>/ε<sub>y</sub> and which limit governs (15 or C<sub>1</sub>ε<sub>u</sub>/ε<sub>y</sub>), f<sub>csm,t</sub>, N<sub>csm,t,Rd</sub>.
   - Compression: λ<sub>cs</sub> and the governing plate, ε<sub>csm</sub>/ε<sub>y</sub>, branch (B.15 slender / B.16 stocky), f<sub>csm</sub>, N<sub>csm,Rd</sub>.
   - Bending: symmetric axis or not (B.6.3.2 / B.6.3.3), λ<sub>cs</sub>, ε<sub>csm</sub>/ε<sub>y</sub> (ε<sub>csm,max</sub> for B.6.3.3), α (Table B.2), M<sub>el</sub>, M<sub>pl</sub>, M<sub>csm,c,Rd</sub>, M<sub>csm,int,Rd</sub>.
   - Combined: n<sub>csm</sub>, a<sub>w</sub>/a<sub>f</sub> (RHS) or a (I-section), reduced moments M<sub>N,csm,y,Rd</sub>, M<sub>N,csm,z,Rd</sub>, exponents α<sub>csm,y</sub>, α<sub>csm,z</sub>, the formula used (B.21–B.29), the criterion.
5. **"Which rule applies?"** (the decision path): a short vertical flow of steps; each step = a plain-language
   **question**, the **answer** for this section, and the **clause** that follows. With Explain on, a grey
   one-line "why" under each step. Example (rolled I in bending):
   - "Is the bending axis a mirror line of the section?" → "Yes" → B.6.3.2
   - "Is the beam braced against twisting? λ̄<sub>LT</sub> = 0.15" → "Yes, ≤ 0.2" → B.19/B.20
   - "Stocky or slender? ε<sub>csm</sub>/ε<sub>y</sub> = 15.0" → "Stocky: strain hardening counts" → B.20
6. **Status:** computed / not applicable (reason) / waiting for inputs (list) / error (message).

Clicking any value highlights it in the views and opens its step in the Working panel.

### 7.2 Canvas views
| View | Shown for | Content |
|---|---|---|
| Strain·Stress | tension, compression, bending | four aligned panels: the section to scale; strain through the depth (to ±ε<sub>csm</sub>); stress through the depth (the part above f<sub>y</sub> hatched); the forces F<sub>c</sub>, F<sub>t</sub>, the lever arm and the moment of the stress block; the neutral axis (it moves for an unsymmetric section); hover a fibre to read its strain, stress, width and force |
| 3D | tension, compression, bending | the member deforming by its strain (×10, stated), arrows pressing in compression and pulling in tension; modes "two forces", "parts", "field of arrows"; views iso, side, front |
| Material | all | the bilinear stress–strain curve (true scale, schematic toggle), ε<sub>y</sub>, the working point (ε<sub>csm</sub>, f<sub>csm</sub>), C<sub>1</sub>ε<sub>u</sub>, C<sub>2</sub>ε<sub>u</sub>, the flat traditional line, the shaded gain |
| Slenderness | compression, bending, combined | the base curve ε<sub>csm</sub>/ε<sub>y</sub> against λ<sub>cs</sub> (plates: switch at 0.68, limit 1.60; tubes: 0.30, 0.60), the cap min(Ω, C<sub>1</sub>ε<sub>u</sub>/ε<sub>y</sub>), the section's point |
| Interaction | combined | the interaction curve(s) (reduced moment against n<sub>csm</sub>; the biaxial contour) with the design point, green inside, red outside |

The strain slider steps through "frames" from zero strain to the limit; each frame gives the extreme-fibre
strain, the stress at each fibre, the neutral-axis position, the forces and the resistance at that strain.

### 7.3 Working panel
Every calculation step, in order, grouped by clause. Each step: symbol, description, formula, the formula
with numbers substituted, result with unit, rendered math, and its **source** (e.g. "EN 1993-1-4:2025,
B.6.3.2(1), Formula (B.20)", "your input", "geometry, not a rule of EN 1993-1-4", "textbook: Gere &
Timoshenko"). Search box; "copy LaTeX" per step.

### 7.4 Explain layer (switch, off until switched on)
- Load cases and result rows show plain-language names with the clause as a small badge: "Can it carry this
  squeeze?" (compression), "Can it carry this bending?", "Bending about one axis plus a squeeze" (uniaxial),
  "Bending about two axes at once plus a squeeze" (biaxial), "The beam may twist sideways, so the gain is
  reduced" (B.18).
- Views show short annotations (e.g. "strength the old method ignores" on the hatched area).
- Each result row and decision step has a one-line "why".
- Explain off: symbols and clause numbers only, a clean dashboard.

---

## 8. States

| State | Where | Look |
|---|---|---|
| Empty project | workspace | inputs empty, canvas shows a short hint "Enter the material and section to start", results show the waiting list |
| Waiting for inputs | per load case | grey dot; results list the missing fields as links |
| Calculating | results, canvas | small inline "calculating…" (300 ms debounce); previous result stays visible, dimmed |
| Computed | per load case | green dot; results and views filled |
| Not applicable | per load case | amber dot; one sentence why (e.g. "λ̄<sub>LT</sub> = 0.5 is above 0.4: Annex B does not apply; use 8.2.4"), and what to do |
| Invalid input | field | inline message on the field (e.g. "f<sub>u</sub> must exceed f<sub>y</sub>") |
| Too slender | compression/bending | "The section is too slender for the CSM: λ<sub>cs</sub> = 1.65 > 1.60. Use the effective-width method of 8.2." |

---

## 9. Sample data (rolled I-section example; real values from the engine)

```json
{
  "project": "Rolled I 200×100 · 1.4301",
  "material": { "grade": "1.4301", "family": "austenitic", "fy": 210, "fu": 500, "E": 200000 },
  "section": { "template": "I-section", "fabrication": "rolled", "h": 200, "b": 100, "t_w": 5.6, "t_f": 8.5, "r": 12,
               "A_mm2": 2848, "W_el_y_mm3": 194318, "W_pl_y_mm3": 220640, "flat_width_web_mm": 159.0, "flat_width_flange_mm": 35.2 },
  "factors": { "gamma_M0": 1.1, "Omega": 15, "nu": 0.3 },
  "material_model": { "eps_y": 0.00105, "eps_u": 0.58, "E_sh": 3161, "C1_eps_u_over_eps_y": 55.2 },
  "tension": { "eps_csm_t_over_eps_y": 15, "governs": "15 (fixed cap)", "f_csm_t": 256.5, "N_csm_t_Rd_kN": 664.0,
               "yield_reference_kN": 543.7, "gain": "+22 %", "clause": "B.12" },
  "compression": { "k_sigma": { "web": 4.0, "flange": 0.43 }, "sigma_cr_web": 896.9, "sigma_cr_flange": 4532,
                   "lambda_cs": 0.484, "governs": "web", "eps_csm_over_eps_y": 3.41, "branch": "B.16 (stocky)",
                   "f_csm": 218.0, "N_csm_Rd_kN": 564.4, "gain": "+3.8 %" },
  "bending_major": { "k_sigma": { "web": 23.9, "flange": 0.43 }, "lambda_LT": 0.15, "lambda_cs": 0.215, "governs": "flange",
                     "eps_csm_over_eps_y": 15.0, "cap": "Ω", "alpha": 2.0, "M_el_kNm": 37.09, "M_pl_kNm": 42.11,
                     "M_csm_c_Rd_kNm": 50.30, "formula": "B.20", "gain_over_M_pl": "+19 %",
                     "stress_block": { "F_c_kN": 345.4, "F_t_kN": 345.4, "lever_arm_mm": 160.0 } },
  "decision_path_bending": [
    { "question": "Is the bending axis a mirror line of the section?", "answer": "Yes", "clause": "B.6.3.2" },
    { "question": "Is the beam braced against twisting? λ_LT = 0.15", "answer": "Yes, ≤ 0.2", "clause": "B.6.3.1(1)" },
    { "question": "Stocky or slender? ε_csm/ε_y = 15.0", "answer": "Stocky: strain hardening counts", "clause": "B.20" }
  ],
  "scope": [
    { "check": "Section type", "status": "satisfied", "note": "I-section" },
    { "check": "Slenderness within B.5", "status": "satisfied", "note": "λ_cs 0.484 ≤ 1.60" },
    { "check": "Member limits (8.3.2.1(3), 8.3.3(3))", "status": "not checked", "note": "give the member slenderness λ̄" }
  ]
}
```

**Second example (slender, for contrast):** welded I 300×150×4×6, weld leg 4 mm, same grade: compression
λ<sub>cs</sub> = 1.193 (web), ε<sub>csm</sub>/ε<sub>y</sub> = 0.678, B.15, N<sub>csm,Rd</sub> = 386.0 kN (−32 % against
A f<sub>y</sub>/γ<sub>M0</sub> = 569.7 kN); bending B.20 with ε<sub>csm</sub>/ε<sub>y</sub> = 1.59, M<sub>csm,c,Rd</sub> = 65.1 kN·m.

**Validation example:** SHS 80×80×4 (SCI Design Manual, Design Example 15): f<sub>y</sub> 326 (enhanced),
f<sub>u</sub> 540: σ<sub>cr,p</sub> 2530 N/mm², λ<sub>p</sub> 0.36, M<sub>csm,c,Rd</sub> = 10.33 kN·m (manual: 10.31).

---

## 10. Backend (for wiring later; the design can use the sample data)

A JSON API (`/api/v1/...`): `grades`, `symbols`, `input-help`, `member-types`, `material-model`, `tension`,
`compression`, `bending`, `combined`, `summary`, `section-properties`, `section-properties/custom`,
`deformation-capacity`. Every result response includes `trace` (the working steps) and `decision_path`
(question, answer, clause, source). `summary` reports each load case as computed / not applicable / waiting
(with the missing fields) / invalid, plus the scope checks. Errors return HTTP 422 with `detail` (a plain
sentence) and `error_type`. The browser never computes engineering values itself.

---

## 11. Acceptance checklist

- [ ] Home shows projects and examples; opening an example creates a copy; projects survive a reload.
- [ ] Every input in section 6 exists, starts empty, has units and a "?" help.
- [ ] Contextual fields appear only when relevant (M<sub>c,Rd</sub>, the B.6.3.3 axis inputs, combined dimensions).
- [ ] The canvas shows the 2×2 views with one shared strain slider; single-view toggle works.
- [ ] Results show the headline, gain bars, load cases at a glance, key values with clause badges and the
      decision path; clicking a value opens its working step.
- [ ] Explain is off until switched on and then adds plain-language names, annotations and why-lines.
- [ ] Overview prints a clean A4 report.
- [ ] Every state in section 8 is designed.
- [ ] Nothing in section 3's "Don't" column appears anywhere.
