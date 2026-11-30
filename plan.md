**STANDING RULE, DO NOT FORGET: every value that is not in the PDF (EN 1993-1-4:2025) must be an input field that the user fills in. For now, nothing is taken automatically from an external source: no value from another clause or another standard, no library or lookup, no assumed or pre-filled default, no suggested constant, and no quantity computed with a rule that is not in the PDF (for example section properties such as A, W_el and W_pl, neutral-axis positions, or k_σ). Such inputs start empty, the calculation waits until they are given, and the working labels them "input", never a clause. Nothing is pre-filled; a complete worked example is loaded only when the user clicks Load example, and every example value shows its source.**

**Amendment 2026-11-05 (user decision): "it's fine if we are doing outside the code, but properly mention the source of the calculation, and no AI-generated math magic." A calculation from outside EN 1993-1-4:2025 is now allowed, but only with a cited source (a textbook equation with its page, or a paper) that the working shows, as set out in section 4h. Inputs still start empty and nothing is pre-filled: an outside rule is a route the user chooses, never a value that enters a calculation unasked. The rule above stays in force for everything else.**

# Plan: complete Annex B, with every visualisation

**What is left, in order and by model, is listed in `remaining.md` (written 2026-11-10). Start there.**

Source: EN 1993-1-4:2025, Annex B (normative), printed pages 59 to 66, which are PDF pages 63 to 70 of
`EN-1993-1-4-2025.pdf`. Every formula below was read from the rendered pages, not only from the text
extraction, because the extraction garbles exponents and brackets (B.20, B.23, B.25 to B.28).
Re-extract with `pdftotext -f 63 -l 70 -layout EN-1993-1-4-2025.pdf out.txt`.

Rules that stay in force (from the README and the project notes):

- N, mm, N/mm² inside the engine; kN only at the screen edge.
- Anything Annex B uses but does not define is a visible, empty input. The engine has no defaults.
- Every derived value is a `CalcStep` (clause, formula, numbers, result, LaTeX).
- The engine never imports a UI. The website talks to the API only. No emoji anywhere.
- Website first; the PySide6 app stays paused.

## 1. Coverage: every clause of Annex B

| Clause | Formulas | What it gives | Status |
|---|---|---|---|
| B.1, B.2 | none | Scope: I-sections, channels, T-sections, angles, RHS, CHS that meet the B.5 slenderness limits and the member limits of 8.3.2.1(3) and 8.3.3.1(3) | DONE 2026-11-29 (backend: `csm/scope.py`, `POST /api/v1/summary`; no UI yet; section 9, "Decided 2026-11-29 (B.1 to B.3)"). Every check is satisfied / not satisfied / not checked with reason and clause; the member limits use Table 8.3 (`data/member_slenderness.json`) and typed λ̄ and member type |
| B.3 | B.1, B.2, B.3 | CSM resistances replace N_t,Rd, N_c,Rd, M_c,Rd of 8.2; f_ya and f_ua may replace f_y and f_u | DONE 2026-11-29 (backend: `services.run_summary`, `POST /api/v1/summary`): each result named as B.3(1) replaces it; B.6.4 criterion as B.3(2); f_ya and f_ua typed (B.3(3) noted when the enhanced option is ticked) or computed from 5.1.2.3, Tables 5.3 and 5.4 (`materials/cold_formed.py`, `MaterialForm.cold_formed`, parameters in `data/cold_formed_strength.json`; the working heads every trace and the note says "computed"). Every result also carries a `decision_path` (the "which rule applies?" map of docs/ui-redesign-plan.md, 2a) |
| B.4 | B.4, B.5, Table B.1, Figure B.1 | Bilinear material model | done |
| B.5.1 | B.6, B.7 | Base curve ε_csm/ε_y for plates and CHS, with the Ω cap | done |
| B.5.2 | B.8 to B.11 | λ_p,cs, λ_c,cs, σ_cr,p, σ_cr,c | done (conservative most-slender-plate route, or a typed σ_cr,cs); a numerical σ_cr,cs by finite strip (B.5.2(2)) is phase 2b, section 4g |
| B.6.1 | B.12 to B.14 | Tension resistance | done |
| B.6.2 | B.15 to B.17 | Compression resistance | done (phase 1, 2026-10-09); the extra charts of section 5 remain |
| B.6.3.1 | B.18 | Gate on λ_LT, and interpolation for 0.2 < λ_LT <= 0.4 | gate done (phase 2: B.19 or B.20 up to 0.2, refusal above 0.4); B.18 DONE 2026-11-28 (engine, API, M_c,Rd typed input; no UI field yet); M_c,Rd computed from 8.2.4 for the six templates DONE 2026-11-30 (gap G5: `src/stainless_csm/normal_method/`, shared with the comparison study; a typed M_c,Rd wins; Class 4 uses the SCI k_σ tables, flagged; a plates, sigma_cr or custom section keeps the typed input) |
| B.6.3.2 | B.19, B.20, Table B.2 | Bending about an axis of symmetry, and the parameter α | done (phase 2, 2026-10-09); the extra charts of section 5 remain |
| B.6.3.3 | none printed (procedure in words) | Bending about an axis that is not one of symmetry: ε_csm,max, ε_csm,t, design neutral axis | DONE 2026-11-29 (engine, API, typed neutral-axis inputs; midway and equilibrium methods; no UI fields yet; section 9, "Decided 2026-11-29") |
| B.6.4.1 | B.21 to B.24 | Combined loading, rectangular hollow sections | DONE 2026-11-29 (engine, service, `POST /api/v1/combined`; no UI fields yet; section 9, "Decided 2026-11-29 (B.6.4.1)") |
| B.6.4.2 | B.25 to B.27, plus B.23 and B.24 with I-section values | Combined loading, I-sections | DONE 2026-11-29 (engine, service, `POST /api/v1/combined`; no UI fields yet; section 9, "Decided 2026-11-29 (B.6.4.2)") |
| B.6.4.3 | B.28, B.29 | Combined loading, circular hollow sections | DONE 2026-11-29 (engine, service, `POST /api/v1/combined`; no UI fields yet; section 9, "Decided 2026-11-29 (B.6.4.3)") |
| 7.4.3.5 | 7.7 to 7.12, Table 9.1 | CSM strain limits for plastic zone analysis | DONE 2026-11-29 (backend: `services.run_plastic_zone`, `POST /api/v1/plastic-zone-strain-limits`; no UI fields yet) |
| 9.1, 9.2 | 9.1, 9.2, Table 9.1 | Serviceability: secant modulus and deflection, visual distortion limit | DONE 2026-11-30 (backend: `csm/deflection.py`, `services.run_deflection`, `POST /api/v1/deflection`; no UI fields yet) |

## 2. Formula sheet (verified against the page images)

```
B.4   E_sh = (f_u - f_y) / (C2 ε_u - ε_y)            ε_y = f_y / E
B.5   ε_u  = C3 (1 - f_y / f_u)                       Table B.1: austenitic, duplex C1 0.10 C2 0.16 C3 1.00
                                                               ferritic          C1 0.40 C2 0.45 C3 0.60
B.6   plates, λ_p,cs <= 0.68 : ε_csm/ε_y = 0.25 / λ^3.6   but not above min(Ω, C1 ε_u / ε_y)
      plates, 0.68 < λ <= 1.60: ε_csm/ε_y = (1 - 0.222 / λ^1.05) / λ^1.05
B.7   CHS,    λ_c,cs <= 0.30 : ε_csm/ε_y = 4.44e-3 / λ^4.5   but not above min(Ω, C1 ε_u / ε_y)
      CHS,    0.30 < λ <= 0.60: ε_csm/ε_y = (1 - 0.224 / λ^0.342) / λ^0.342
B.8   λ_p,cs = sqrt(f_y / σ_cr,cs)       B.10  λ_c,cs = sqrt(f_y / σ_cr,c)
B.9   σ_cr,p = k_σ π² E t² / (12 (1 - ν²) b̄²)          B.11  σ_cr,c = E / sqrt(3 (1 - ν²)) * 2t / d
B.12  N_csm,t,Rd = A f_csm,t / γ_M0
B.13  f_csm,t = f_y + E_sh ε_y (ε_csm,t / ε_y - 1)
B.14  ε_csm,t / ε_y = min(15 ; C1 ε_u / ε_y)
B.15  N_csm,Rd = (ε_csm / ε_y) A f_y / γ_M0           for ε_csm / ε_y <  1.0
B.16  N_csm,Rd = A f_csm / γ_M0                       for ε_csm / ε_y >= 1.0
B.17  f_csm = f_y + E_sh ε_y (ε_csm / ε_y - 1)
B.18  M_csm,int,Rd = M_c,Rd + (M_csm,c,Rd - M_c,Rd) (0.4 - λ_LT) / 0.2        for 0.2 < λ_LT <= 0.4
B.19  M_csm,c,Rd = (ε_csm / ε_y) W_el f_y / γ_M0       for ε_csm / ε_y <  1.0
B.20  M_csm,c,Rd = (W_pl f_y / γ_M0) [ 1 + (E_sh / E)(W_el / W_pl)(ε_csm/ε_y - 1)
                                         - (1 - W_el / W_pl) / (ε_csm/ε_y)^α ]  for ε_csm / ε_y >= 1.0
B.21  M_y,Ed <= M_N,csm,y,Rd = M_csm,y,Rd (1 - n_csm) / (1 - 0.5 a_w)   but not above M_csm,y,Rd
B.22  M_z,Ed <= M_N,csm,z,Rd = M_csm,z,Rd (1 - n_csm) / (1 - 0.5 a_f)   but not above M_csm,z,Rd
      a_w = (A - 2 b t) / A  (<= 0.5)     a_f = (A - 2 h t) / A  (<= 0.5)     n_csm = N_Ed / N_csm,Rd
B.23  [M_y,Ed / M_N,csm,y,Rd]^α_csm,y + [M_z,Ed / M_N,csm,z,Rd]^α_csm,z <= 1
      RHS: α_csm,y = α_csm,z = 1.66 / (1 - 1.13 n_csm²)  for n_csm <= 0.8;  = 6  for n_csm > 0.8
      I-section: α_csm,y = 2 and α_csm,z = 5 n_csm but not below 1
B.24  N_Ed / N_csm,c,Rd + M_y,Ed / M_csm,y,Rd + M_z,Ed / M_csm,z,Rd <= 1     (RHS and I-section, λ_p,cs > 0.60)
B.25  M_y,Ed <= M_N,csm,y,Rd = M_csm,y,Rd (1 - n_csm) / (1 - 0.5 a)   but below M_csm,y,Rd     a = (A - 2 b t_f) / A (<= 0.5)
B.26  n_csm <= a : M_N,csm,z,Rd = M_csm,z,Rd
B.27  n_csm >  a : M_N,csm,z,Rd = M_csm,z,Rd [1 - ((n_csm - a) / (1 - a))²]
B.28  CHS, λ_c,cs <= 0.27 : M_Ed <= M_N,csm,Rd = M_csm,c,Rd (1 - n_csm^1.7)
B.29  CHS, λ_c,cs >  0.27 : N_Ed / N_csm,c,Rd + M_Ed / M_csm,c,Rd <= 1
```

Limits of the combined-loading clauses: RHS and I-sections use B.21 to B.23 or B.25 to B.27 only when
λ_p,cs <= 0.60, otherwise B.24. CHS uses B.28 when λ_c,cs <= 0.27, otherwise B.29.

Table B.2, the bending parameter α:

| Cross-section | Axis | Aspect ratio | α |
|---|---|---|---|
| Rectangular hollow section | any | any | 2.0 |
| Circular hollow section | any | none | 2.0 |
| I-section | major | any | 2.0 |
| I-section | minor | any | 1.2 |
| Channel | major | any | 2.0 |
| Channel | minor | h/b < 2 | 1.5 |
| Channel | minor | h/b >= 2 | 1.0 |
| T-section | major | h/b < 1 | 1.0 |
| T-section | major | h/b >= 1 | 1.5 |
| T-section | minor | any | 1.2 |
| Equal angle | any | none | 1.0 |
| Unequal angle | major | any | 1.5 |
| Unequal angle | minor | any | 1.0 |

Table B.2 lies inside Annex B, so it is a lookup like Table B.1 (JSON in `data/`), not an assumption.
The user picks the section type and axis; the aspect ratio comes from their h and b.

## 3. New inputs from outside Annex B (visible, empty, never defaulted)

| Input | Used in | Where it comes from |
|---|---|---|
| A (area) | B.12, B.15 to B.17, a, a_w, a_f | already an input for tension |
| W_el, W_pl | B.19, B.20 | section properties, typed by the user (no section presets). For B.6.3.3 (phase 3), B.6.3.3(1) takes W_el relative to the fibre that yields first. The user types that value. From the wording it is the smaller of the two elastic moduli about the axis (to confirm) |
| Section type, axis of bending | Table B.2 (inside Annex B) | user's choice |
| h, b, t, t_w, t_f, r, s, d (phase 1b templates) | 3D and SVG drawing, c of the B.5 plates (8.2.2(5)), later Table B.2 and a, a_w, a_f | typed in the Section group, beside the live sketch. r is the root radius of a rolled section, s the weld leg of a welded one. |
| h, b, t, t_f (overall height, width, wall or flange thickness) | a_w, a_f, a, Table B.2 aspect ratio | the usual EN 1993-1-1 section symbols; the Annex does not define them, so a labelled sketch goes next to the fields |
| λ_LT | B.6.3.1 gate, B.18 | Typed input for every bending check. It selects the route: λ_LT ≤ 0.2 gives B.19 or B.20; 0.2 < λ_LT ≤ 0.4 gives B.18; above 0.4 CSM does not apply (section 8, item 6). From member design, outside Annex B |
| M_c,Rd | B.18 | Needed only for 0.2 < λ_LT ≤ 0.4, from 8.2.4: outside Annex B. Typed, it wins; left out, it is computed from the section template (7.5, 8.2.2(5), Formula 8.8) and the working says so |
| N_Ed, M_Ed, M_y,Ed, M_z,Ed | B.21 to B.29 | design actions, typed by the user |
| Member type (Table 8.3), λ̄ about each buckling axis | B.2 (8.3.2.1(3)) | the member type is the user's choice among the rows of Table 8.3 (in the standard, so a lookup, no default); λ̄ is member design (N_cr), outside Annex B, typed. Both optional: without them the member check is "not checked" |
| Elastic and plastic neutral axis positions, distances to the extreme fibres, first-yield fibre | B.6.3.3 | section properties, typed by the user. The design axis is then the midway position printed in B.6.3.3(3), or a cross-section equilibrium solve (B.6.3.3(3) allows it; the method is cited, section 9); the user chooses |
| γ_M0, Ω, ν, k_σ, E | as today | already inputs |

## 4. Build order

Each phase ends the same way: engine and tests, API route and schema, regenerated types, website
page with the working, symbol glossary entries, Help text, the phase's visualisations, and the
README row marked done. A contract test (service against API) covers every new endpoint.

| Phase | Clause | Engine work | New website content |
|---|---|---|---|
| 0 | website layout (no new clause), DONE 2026-10-09 | none; the API stays as it is | the input dock and result tabs of section 4b; move the inputs out of the Material, Tension and Deformation tabs into the dock; one section-type picker; status icon on each tab; "Waiting for" links |
| 1 | B.6.2 compression, DONE 2026-10-09 | `csm/compression.py`: B.15 to B.17, takes the `DeformationResult` of B.5.1 and refuses when the section is outside the slenderness limit | step "Compression (B.6.2)"; live capacity curve; compression point on the material curve |
| 1b | section templates (8.2.2(5), Tables 7.2 to 7.4), DONE 2026-10-09 | `sections/templates.py`: the six shapes from typed dimensions, the B.5 plates with c derived per 8.2.2(5); a `template` geometry kind for B.5, B.6.2 and the comparison | live SVG sketch in the dock's Section group; generated plates with a k_σ field each; the assembled section in the Explore 3D. Spec in section 4c |

**Hand-off, 2026-10-09 (stopped for the weekly limit):**
- Phases 0 and 1 are built, reviewed and green (388 Python tests passed before 1b started; web: 86 passing plus the 20 deferred failures). Not yet looked at in a browser, not committed.
- Phase 1b was stopped part-way by its agent: `src/stainless_csm/sections/templates.py` exists and the template kind is partly wired into `services.py` and `api/schemas.py`; no tests, no web work (no SectionSketch, no sectionTemplates.ts). Python is green again (388 passed, 2026-10-09: the two failures were a stale kinds list in test_api.py and a symbol line one character too long). Next session: review the partial 1b engine work against section 4c, then finish 1b (engine tests, API, all web work).
- Added after 1b, before phase 2 (user request 2026-10-09):
  - "Load example" button in the dock: fills every field with one worked example only when clicked; banner "Example values: replace them with your own"; each value shows its source (E, ν: 5.1.5; γM0 1.10: 8.1 NOTE; grade 1.4301: Table 5.1; Ω 15: 7.4.3.5(3) NOTE, which gives 15 unless the National Annex gives another value (`example.ts` cites this since 2026-11-06); k_σ 4.0 / 0.43: example only, outside the PDF; rolled I 200 x 100 x 5.6 x 8.5, r 12, A 2848 mm²). Reword the standing rule to "nothing is pre-filled; an example is loaded only on request" once the user confirms the wording.
  - Done 2026-10-09: the Load example button is built (`apps/web/src/lib/example.ts`, banner with Clear all and the source list in the dock, `App.example.test.tsx`), and the standing rule above carries the new sentence.
  - A "?" button on every input: what it is, why (the clauses that use it), where to get it, and whether it is in the PDF. Text in `data/symbols.json` (one source for Help, symbols panels and the "?"), opens on click, no suggested values.
- Phase 1d done 2026-10-09: `data/input_help.json` (28 entries; the dock key `rO` is the outer corner radius; plate width, thickness and k_σ are `plateWidth`, `plateThickness`, `kSigma`, matched by suffix in `helpKeyOf`), `input_help.py`, `GET /api/v1/input-help`, `components/FieldHelp.tsx` (provider, "?" button, panel; Esc closes the panel before a drawer or the geometry window), tests `tests/test_input_help.py` and `App.help.test.tsx`. The "Used in" line is gone from under the fields (it is the Why part of the panel); `usedIn` was removed from `DimField`. Not yet seen in a browser.
- Commit phases 0, 1 and 1b only after the user's browser check.

| 1c | section properties and the geometry modal, DONE 2026-10-09 | `sections/properties.py`: A, centroid, I, W_el, W_pl, plastic neutral axis, principal axes, shear centre from the template dimensions; `POST /api/v1/section-properties` | the Section geometry modal with layer checkboxes, editable dimensions and a properties table with Use buttons. Spec in section 4d |
| 1d | "?" help on every input, DONE 2026-10-09 | `data/input_help.json` keyed by field key, served at `GET /api/v1/input-help`; a test that every dock field has an entry | a "?" button beside every input label opening a short panel. Spec in section 4e |
| 2 | B.6.3.2 bending, Table B.2, DONE 2026-10-09 | `data/bending_parameters.json`, a lookup by type, axis and h/b; `csm/bending.py`: B.19, B.20, with the λ_LT gate of B.6.3.1(1). Channel minor axis, T-section major axis and all angles, and 0.2 < λ_LT <= 0.4, answer "arrives in phase 3" (`NotBuiltYetError`, not a refusal); λ_LT > 0.4 is refused | step "Bending (B.6.3)"; the Bending group and tab; moment against ε_csm/ε_y; strain and stress blocks across the depth |
| 2b | B.5.2(2) numerical σ_cr,cs by finite strip | starts with a spike. `buckling/`: pyCUFSM (pinned 0.2.0) behind one module; the strip model of the five plate templates; the signature curve, the cFSM mode shares and the mode shapes; σ_cr,cs from the first local minimum; a `finite_strip` route for B.5, B.6.2 and B.6.3; `POST /api/v1/buckling` | "Finite strip analysis" under Slenderness from; the signature curve coloured by mode; pick a point to see the cross-section mode in 2D, the G, D, L, O shares and the member in 3D; Help topic "Buckling modes". Spec in section 4g |
| 2c | resultant forces of the stress block (textbook, not a clause), DONE 2026-11-24 for templates symmetric about the bending axis | the compression and tension forces, their lines of action, the lever arm and the moment of the drawn stress block at every Stage frame, by exact integration of the frame's stress over the section outline (Gere eqs. 10-3 and 10-4); never used for a resistance | a "Forces" choice on the Stage for bending: the two resultants and the lever arm in the 2D drawing and the 3D cut, the block split into its parts, the block's moment beside M_csm,c,Rd. Spec in section 4i |
| 3 | B.6.3.1 and B.6.3.3 | B.6.3.3(1) for channel minor axis, T-section major axis and angles (B.19 or B.20 with ε_csm,max, the first-yield fibre); B.18 (needs λ_LT and M_c,Rd as inputs); ε_csm,max and ε_csm,t from the linear strain assumption. ε_csm,t first uses the elastic neutral axis; if ε_csm,max > ε_y, it is recalculated at the midway point between the elastic and plastic axes (the approximation printed in B.6.3.3(3)), with both axis positions typed in. B.6.3.3(3) also allows the design axis from cross-section equilibrium; the code gives no procedure for it, so it uses the cited method of section 9 and is the user's choice beside the midway approximation | interpolation chart; neutral-axis shift diagram for angles, channels, T-sections |
| 3b | detection of the type and symmetry of a custom section (for B.6.3.3, B.6.4, Table B.2, B.2 scope), DONE 2026-11-29 (backend) | `sections/detect.py`: `detect_custom_section(nodes, links)` merges straight chains, reads the pattern of the plates (RHS, I-section, T-section, channel, angle, else none with the reason), mirrors every plate in y-y and z-z for the symmetry, gives h, b, thicknesses, equal legs and a role per link (internal, outstand, free); `services.run_bending` uses it when `symmetric_about_axis` is not typed (and for h/b and legs of Table B.2); typed choices win and are noted; `POST /api/v1/section-properties/custom` returns `detected`, bending and compression return `detected_section` | the UI shows "Detected: ..." with a "Wrong? Edit" dialog (not built) |
| 4 | B.6.4.1 RHS, DONE 2026-11-29 (backend) | `csm/combined.py`: B.21 to B.24 for RHS. Refuses bending with tension, and channels, T-sections and angles (outside B.6.4, B.3(2)). I-sections and CHS show "not built yet (phase 5)", which is not a refusal | interaction curve; biaxial surface |
| 5 | B.6.4.2 and B.6.4.3 DONE 2026-11-29 (backend) | B.25 to B.27, I-section values for B.23, B.28 and B.29. Refuses channels, T-sections and angles, which fall under EN 1993-1-1 8.2.9 (outside the Annex) | I-section and CHS interaction curves |
| 6 | B.1 to B.3 wrapper, DONE 2026-11-29 (backend) | an applicability gate (section type, slenderness limits, a reminder of the member limits), and a summary that places N_csm,t,Rd, N_csm,Rd, M_csm,c,Rd where 8.2 uses N_t,Rd, N_c,Rd, M_c,Rd | "Summary" page: all resistances in one place, with the flow diagram |
| 7 | polish | generic input sweep, report export, remaining 3D surfaces | see section 5 |
| 8 | tests | bring the out-of-date front-end tests up to date and fix `make_fixtures.py` (deferred on purpose until the site is feature-complete) | |

Reasoning for the order: phase 0 comes first because compression is the first page that needs inputs another tab already owns (A and γ_M0 from tension); building the dock later means moving every new page over afterwards. Compression gives f_csm and N_csm,Rd, which the bending interaction needs
(n_csm = N_Ed / N_csm,Rd). Bending gives M_csm,Rd, which every combined-loading formula needs.

**Effort estimate (2026-11-17).** A rough guide read from the pace of the earlier phases, not a promise.
The coding is not what limits it: the open decisions of section 9, the weekly usage limit and the user's
browser checks are.

| Work | Rough effort | Built by | Reviewed by |
|---|---|---|---|
| B.18 interpolation (phase 3, first part), DONE 2026-11-28 | a few hours | Sonnet | Opus |
| B.6.3.3 unsymmetric sections (phase 3), DONE 2026-11-29 (backend) | 1 to 2 days | Sonnet, from a spec by Opus | Opus |
| B.6.4.1 combined loading, rectangular hollow sections (phase 4), DONE 2026-11-29 (backend) | about 1 day | Sonnet | Opus |
| B.6.4.2 and B.6.4.3, I-sections and circular hollow sections (phase 5); both DONE 2026-11-29 (backend) | about 1 day | Sonnet | Opus |
| B.1 to B.3 checks and the summary page (phase 6); backend DONE 2026-11-29, page to do | half a day to 1 day | Sonnet | Opus |
| Finite strip, B.5.2(2) (phase 2b) | 2 to 3 days; the spike can fail | Sonnet | Opus |

About one to two weeks of focused sessions without the finite strip, two to three with it. The charts of
section 5, the resultant forces (4i) and the new layout (4j) are extra. Fable is not needed for any clause.

## 4b. Website layout (phase 0)

**The tabs of this section are to be replaced by section 4j (tabs by load case), once the user approves
its prototype. The dock stays as described here.**

One input dock on the left holding every input; results on the right, one tab per clause. Every input
lives in one place, so no two tabs can hold different values of A or γ_M0, and the inputs stay
visible while any result is read.

```
+------------------------------+------------------------------------------------+
| INPUTS                       | Material | Deformation | Tension | Compression |
|                              | Bending | Combined | Summary | Explore | Help  |
| v Material          [check]  |------------------------------------------------|
|   Grade, family, E           |  Compression (B.6.2)                           |
|   f_y, f_u                   |                                                |
| v Section          [!] 1     |  +----------------+                            |
|   Type  [RHS        v]       |  | N_csm,Rd       |  result card               |
|   Axis  [major      v]       |  +----------------+                            |
|   h, b, t     [sketch]       |                                                |
|   A, W_el, W_pl              |  Working:  B.17 ... B.16 ...                   |
|   γ_M0  [ empty ]  <-- !     |                                                |
| > Deformation (B.5)          |  [ main chart ]                                |
| > Bending                    |                                                |
| > Design actions             |  More charts in Explore ->                     |
+------------------------------+------------------------------------------------+
```

Input dock:
- Groups: Material, Section, Deformation (B.5), Bending, Design actions. Collapsible, one open at a time.
- Shows only what applies: the section type hides fields it does not use (CHS hides h, b, t_f);
  λ_LT appears when bending is used, M_c,Rd only for 0.2 < λ_LT <= 0.4, the neutral-axis inputs only
  for the B.6.3.3 cases, the design actions only for combined loading.
- Each group header counts its empty required fields. Fields start empty (standing rule).
- Each field can say where it is used, for example "used in B.12, B.15, B.19".
- One section-type picker; it also sets the deformation route (CHS or plates).

Result tabs:
- Material, Deformation, Tension, Compression, Bending, Combined, Summary, Explore, Help.
- Each tab label carries a status icon (lucide, never emoji): done, waiting for inputs, not applicable.
- Every clause tab has the same order: result card, working (CalcSteps), one or two must-have charts,
  then a link to Explore for the rest.
- Waiting: "Waiting for: γ_M0, W_pl", each a link that opens that field in the dock.
- Not applicable: the reason and the clause, for example "λ_LT > 0.4: B.6.3.1 does not apply".
- Combined shows each criterion as a bar against 1, labelled "Annex B criterion", never "safe".
- Explore replaces Visualise: pick a clause, then a chart; 3D surfaces toggle to their 2D contour.
  The live stocky-against-slender comparison moves here.
- Summary: one card per resistance with its clause, and the flow diagram with the path taken lit.
  A card opens its tab.

Phone width: the dock becomes an "Inputs" button that slides out a drawer; the tabs scroll sideways.

**Phase 0 hand-off (done).** The input dock (`components/Dock.tsx`, fields in `components/InputFields.tsx`) now
holds every input; Material, Deformation, Tension and Explore (the renamed Visualise) are results only.
The section type lives in `App.tsx` and drives the B.5 route through `withSectionType` in `lib/geometry.ts`;
`DeformationFormState.kind` is `null` until it is chosen (no hidden default). Missing inputs are structured
(`MissingItem` in `lib/inputs.ts`), which feeds the group counts, the "Waiting for" links and the tab status
icons. Tension's form moved to `lib/tension.ts` (the section type left it). Not done on purpose: the Bending
and Design actions groups, and the section sketch, arrive with their phases; Explore is still the single
live comparison (no clause or chart picker yet); Summary and the other new tabs wait for their phases.
Tests: `lib/inputs.test.ts` and `App.dock.test.tsx` are new and pass. `App.test.tsx` is still the
out-of-date file (phase 8), now also written for the old per-tab inputs, so rewrite it for the dock then.
Not checked in a browser (none available in that session): look at the layout at desktop and phone width.

**Phase 1 hand-off (B.6.2 compression, done 2026-10-09).** Engine: `csm/compression.py` (B.15, B.16, B.17)
takes the `CSMBilinearModel`, the B.5 `DeformationResult`, A and γ_M0, and refuses with the B.5 message
(`NotApplicableError`) beyond λ_p,cs 1.60 or λ_c,cs 0.60. There is no holes clause in B.6.2, so none is checked.
`services.run_compression` runs B.5 and then B.6.2; its trace is B.4, the B.5.2 and B.5.1 steps, then the three
B.6.2 steps (branch test `ε_csm/ε_y vs 1`, `f_csm` only with B.16, `N_csm,Rd`). API: `POST /api/v1/compression`
(request = the deformation fields + `area`, `gamma_m0`, `graph_view`; response = B.5 slenderness and strain limit,
`strain_ratio`, `formula`, `design_stress` (null for B.15), `resistance` in N, notes, trace, `capacity_figure`,
`point_figure`). Charts built by the engine in `viz/plotly_figures.py`: the capacity curve
N_csm,Rd / (A f_y / γ_M0) against λ (`compression_capacity_figure`, with one ring where ε_csm/ε_y = 1, found by
bisection on the engine's own base curve, so it lands near but not exactly on 0.68 or 0.30), and the compression
point on the B.4 curve (`compression_point_figure`, schematic or true scale; no shaded band when the ratio is below
1.0, since B.17 is not used there). Website: tab "Compression (B.6.2)" after Tension, no new inputs (A and γ_M0
are the dock's, their "used in" now reads B.12, B.15, B.16), `lib/compression.ts`, `pages/CompressionPage.tsx`,
a Help module "4 · Compression (B.6.2)" with a sketch, new symbols (`N_csm,Rd`, `f_csm`, `ε_csm/ε_y vs 1`; the
group of A and γ_M0 renamed "Area and partial factor (B.6)"), README symbols table regenerated. The compression
query runs in parallel with B.5; beyond the B.5 limit the tab is "not applicable" from the B.5 result and the
engine's 422 is hidden. Tests: `tests/test_compression.py`, compression tests in `tests/test_api.py` (including the
contract tests), `CompressionPage.test.tsx` and `App.compression.test.tsx` with fixtures recorded from the API
(`compression.json`, `compression_b15.json`, `compression_beyond_error.json`). Not checked in a browser (none
available): look at the label placement of the two charts.

**Phase 1b hand-off (section templates, done 2026-10-09).** Engine: `sections/templates.py` has one frozen
dataclass per shape (`ISection`, `Channel`, `TSection`, `Angle`, `RHS`, `CHS`) with the typed dimensions and
fabrication (`Fabrication.ROLLED` with r, `WELDED` with s), validation (`InvalidSectionError` for 2t_f >= h, t_w >= b,
any c <= 0, 2t >= min(h, b), t >= d/2, an angle with b > h, c_stem >= h) and `plates()`, which returns
`TemplatePlate`s (role, internal or outstand, c, thickness, source text, CalcStep). The c steps have clause
"8.2.2(5)" (the T-section stem: clause "input"), symbols `c_w`, `c_f`, `c_stem`, `b̄ [leg]`, all in `symbols.json`
(README table regenerated). `services.GeometryKind.TEMPLATE` and the new `GeometryForm` fields (shape, fabrication,
h, b, tw, tf, r, s, c_stem, k_sigma by `PlateRole`) feed the existing B.8/B.9 route (a CHS template feeds B.10/B.11);
the c steps come first in the B.5 trace and `DeformationOutcome.template_plates` carries the plates. The comparison
sweep scales t_w, t_f and t (h, b, r, s, d, c_stem stay) and bisects the largest factor at which the template still
exists; `ComparisonPoint.governing_label` is new. API: `GeometryInput` has `kind "template"`, `shape`, `fabrication`,
`h`, `b`, `t_w`, `t_f`, `r`, `s`, `c_stem`, `k_sigma {web, flange, stem, leg}`; `PlateOut` gained `role`,
`plate_type`, `c_source`; `ComparisonPointOut` gained `governing_label`. B.5, B.6.2 and the comparison accept it.
Website: `lib/sectionTemplates.ts` (static field and plate lists, drawing-feasibility check, no maths),
`components/SectionSketch.tsx` (the live SVG), `lib/templateScene.ts` (3D layout), the Section group of the dock
(type, fabrication, sketch, dimensions, then A, γM0, holes), the Deformation group routes and one k_σ per plate
role, the Deformation tab plate table (c, type, source), the Explore 3D assembled section with wrinkles on the
governing plate only, and the Load example button now fills the rolled I-section template (h 200, b 100, t_w 5.6,
t_f 8.5, r 12, k_σ 4.0 and 0.43). The sketch gets c only from a B.5 response asked for exactly the dimensions now
typed. Tests: `tests/test_section_templates.py` (the six hand values with working, refusals, B.5 and B.6.2 runs,
sweep), template tests in `tests/test_api.py` (200, 422, contract for B.5, B.6.2 and the comparison),
`SectionSketch.test.tsx`, `sectionTemplates.test.ts`, `App.template.test.tsx`, template tests in `inputs.test.ts`
and `VisualisePage.test.tsx`, fixtures recorded from TestClient (`deformation_template`, `compression_template`,
`comparison_template`, `deformation_template_error`; `comparison` re-recorded for `governing_label`).
Changed for the new Section group: `App.dock.test.tsx`, `App.compression.test.tsx` (uses the manual route),
`App.example.test.tsx`, `inputs.test.ts`, `test_api.py::test_there_are_no_section_presets` (now lists `template`).
Not done on purpose: the sketch draws the y-y and z-z axes only where symmetry fixes them (the centroid is not
computed); angle root radii and RHS corner radii have no input and are drawn sharp; `make_fixtures.py` was not
updated (phase 8). Not checked in a browser (none available): look at the sketch label placement at the dock
width and in the phone drawer, and the 3D assembled section.

**Phase 1c hand-off (section properties and the geometry modal, done 2026-10-09).** Engine:
`sections/properties.py` builds each template's outline as polygon loops (fillets, root and corner radii as
arcs of 128 segments per quarter, welds as triangles of leg s, a circle as 1024 sides; the RHS inner radius is
`max(r_o - t, 0)`), and Green's theorem gives A, the centroid, I_y, I_z, I_yz. W_el per side (the smaller one is
reported and marked), the plastic neutral axis by bisection on the polygon clipped by a half-plane (W_pl is the sum
of the first moments of the two halves), the extreme-fibre distances, the principal axes of an angle (angle of the
major axis u from the y axis, counter-clockwise with z up, and I_u, I_v), and the shear centre (thin-walled
approximation: centroid for I, RHS, CHS; leg centrelines for T and angle; channel by the e formula from the web
centreline). Orientation matches the drawing (I, T, RHS h high and b wide, T flange on top, channel web on the left,
angle with its longer leg h on the left and b at the bottom); origin at the lower left corner of the bounding box,
y right, z up. New inputs: `RHS.r_o` and `Angle.r` (None = not given, 0 = sharp), `GeometryForm.r_o`,
`GeometryInput.r_o` (the angle's root radius reuses `r`); `TSection.c_stem` is now optional (the properties do not
use it; `plates()` still demands it) and every template has `validate()`. The radii never change c (tests pass
unchanged). Services: `run_section_properties(GeometryForm)`. API: `POST /api/v1/section-properties` (flat request:
shape, fabrication, h, b, t_w, t_f, t, d, r, s, r_o; response: structured values for drawing plus `rows`, the table
with key, symbol, name, value to 6 significant figures, unit, group, note), labelled "computed from your dimensions:
geometry, not a rule of EN 1993-1-4". Glossary: 21 new symbols (group "Section properties (from geometry)", plus r_o
in "Section dimensions"), README table regenerated. Website: the sketch left the dock; the Section group has the type,
fabrication, a **Section geometry** button with a thumbnail (`SectionThumbnail`), the dimension fields (shared
`DimensionFields`, plus r_o for an RHS and r for an angle, hint "0 for sharp", never counted as missing for B.5) and
the A field with `AreaNote` ("copied from geometry"; mismatch note above 0.5 %). `components/GeometryModal.tsx`
(role="dialog", aria-modal, focus in and back, Esc closes via a capture listener so a drawer behind it stays,
Tab trap, full screen under 900 px): `SectionSketch` extended with `layers` (`lib/layers.ts`, localStorage in
try/catch) and `properties` (centroid, PNA, shear centre, principal axes, axes through the centroid, legend; only on
the to-scale sketch and only for exactly the dimensions typed), RHS and angle radii drawn, the same dimension fields
as the dock with the phase 1b linking, and `PropertiesTable` (engine rows only, a Use button for A, today the only
`USABLE` entry). The properties query is separate and waits for nothing else (no material, no k_sigma); App holds
`areaFromGeometry`. Tests: `tests/test_section_properties.py` (44: published I-section table within 0.5 %, RHS and
CHS hand values with working, symmetry, T, angle and channel by independent rectangle decomposition, channel shear
centre formula, principal axes, impossible geometry, B.5 unchanged by r_o), API tests in `tests/test_api.py` (200, 422 and contracts)
for the service against the API; web `App.geometry.test.tsx` (24), `SectionSketch.test.tsx` additions, `lib/properties.test.ts`,
fixtures `section_properties*.json` recorded from TestClient; `App.template.test.tsx` and `App.example.test.tsx`
now look for the thumbnail in the dock and the sketch in the dialog.
Judgement calls and what is left:
- r_o and the angle's r are required by the properties only: B.5, B.6.2, the dock group counts and the tab statuses do
  not wait for them (they do not use them). The properties table says "Waiting for: the outer corner radius r_o".
- Use exists for A only; W_el, W_pl and the neutral-axis inputs get a Use button when phases 2 and 3 add the fields
  (add the key to `USABLE` in `PropertiesTable.tsx`). W_el,u, W_pl,u (about the principal axes) are not computed.
- Load example is unchanged (the I-section needs neither radius); there is no RHS or angle example.
- New glossary symbols use the topic "deformation" (the test fixes the topics to the four pages).
- The fillets-and-welds layer off draws sharp corners and drops the r and s labels (a view choice, not a geometry).
- Not checked in a browser (none available): the SVG was rendered with rsvg to check the radii and the overlay
  positions; look at the modal layout at desktop and phone width, the legend and the label placement.
- `make_fixtures.py` not updated (phase 8). The 20 failures in `src/App.test.tsx` and `src/lib/material.test.ts` remain.

**Phase 2 hand-off (bending about an axis of symmetry, B.6.3.1(1), B.6.3.2, Table B.2, done 2026-10-09).** Engine:
`data/bending_parameters.json` holds the whole of Table B.2 (13 printed rows; `data/repository.py:bending_parameter_rows`).
`csm/bending.py` has the gate and scope (`check_scope`: λ_LT above 0.4 raises `NotApplicableError` "B.6.3.1 does not apply; use
8.2.4"; a shape or axis that is not about an axis of symmetry raises the new `NotBuiltYetError` "B.6.3.3: arrives in phase 3";
0.2 < λ_LT <= 0.4 raises `NotBuiltYetError` "B.18 interpolation: arrives in phase 3"; the refusal is checked first), the Table B.2
lookup (`table_b2_row`, by type, axis, h/b and, for angles, equal or unequal legs), the pure formulas `moment_b19`, `moment_b20`
and `moment_at`, and `CSMBending` with a CalcStep and LaTeX for each step: `λ_LT` (B.6.3.1), `α` (Table B.2), `M_el` and `M_pl`
(W f_y / γM0, the reference lines; not Annex B results), `ε_csm/ε_y vs 1`, `M_csm,c,Rd`. `W_pl < W_el` is rejected as an input
error. `services.run_bending` runs the gate, then B.5 for the section in bending, then B.19 or B.20; its trace is B.4, B.5, then
B.6.3.1 and B.6.3.2 steps. API: `POST /api/v1/bending` (request = the B.5 inputs, with `geometry.k_sigma`, `plates[].k_sigma`
and `sigma_cr_cs` being the **bending** values, plus `section_type`, `axis` (omitted only for a circular hollow section),
`w_el`, `w_pl`, `gamma_m0`, `lambda_lt`; response = B.5 slenderness and strain limit, `strain_ratio`, `formula`, `alpha`,
`table_b2` (all rows, the used one `selected`), `elastic_moment`, `plastic_moment`, `resistance` in N mm, notes, trace,
`moment_figure`, `blocks_figure`). Charts in `viz/plotly_figures.py`: `bending_moment_figure` (M in kN m against ε_csm/ε_y: the
B.19 and B.20 branches from `moment_at`, M_el and M_pl as dotted lines, the cap, your section) and `bending_blocks_figure`
(strain and stress across the depth of a symmetric section at ε_csm, stress read from the B.4 curve; an illustration, the moment
is from B.19 or B.20). Website: the Bending group of the dock (`BendingInputs`: axis, W_el, W_pl, λ_LT, then one bending k_σ per
plate role, per manual plate, or a typed bending σ_cr,cs; a tube is asked no axis and no k_σ), `lib/bending.ts` (own
`BendingFormState`, so the compression k_σ stay untouched; `withBendingStress` swaps the stress pattern into the B.5 form;
`missingBendingItems` does not ask for the compression k_σ or the area A), `pages/BendingPage.tsx` (cards, the formula note,
Table B.2 with the used row lit, both charts, working, symbols), tab "Bending (B.6.3)" after Compression, new tab status "later"
(clock icon, "arrives in a later phase") for `NotBuiltYetError`, "not applicable" for `NotApplicableError`, Use buttons for
W_el and W_pl of the chosen axis in the geometry window (`useTarget` in `PropertiesTable.tsx`; major is y-y, minor is z-z, a tube
uses y-y), `ModulusNote` ("copied from geometry", mismatch note above 0.5 %), Load example now fills major axis, W_el,y 194 300,
W_pl,y 220 600, λ_LT 0.15, k_σ 23.9 (web) and 0.43 (flange) with three new source lines, a Help module "5 · Bending (B.6.3)" with
the `bending` diagram, glossary topic `bending`. New symbols: W_el, W_pl, λ_LT, α, M_el, M_pl, M_csm,c,Rd (group "Bending
(B.6.3)"); `ε_csm/ε_y vs 1`, `k_σ`, γ_M0 and the B.5 symbols also carry the topic `bending`; README table regenerated. Six new
`input_help.json` entries (axis, wEl, wPl, lambdaLT, kSigmaBending, sigmaCrBending). Tests: `tests/test_bending.py` (97: the four
hand values with working, the continuity at 1, the E_sh = 0 limit, all 13 Table B.2 rows and the h/b boundaries, the gate and scope,
inputs, service runs with the bending k_σ, charts), bending tests in `tests/test_api.py` (200, 422 by error type, required inputs,
contracts), `lib/bending.test.ts`, `pages/BendingPage.test.tsx`, `App.bending.test.tsx`; `App.example.test.tsx`, `App.help.test.tsx`,
`HelpPage.test.tsx` updated; fixtures `bending_*.json` and refreshed `symbols.json` and `input_help.json` recorded from TestClient.
Left: B.6.3.1(2) B.18 (needs M_c,Rd as an input) and B.6.3.3 for the channel minor axis, T-section major axis and angles (phase 3);
the extra bending charts of section 5 (effect of α, shape-factor surface, M/M_pl against λ, 3D beam); the Explore tab has no
bending view; `make_fixtures.py` not updated (phase 8). Not checked in a browser (none available): look at the Bending group
at the dock width, Table B.2 with the lit row, both charts (label placement of the cap annotation, the two-panel stress block),
the clock status icon and the Use buttons in the geometry window. Judgement calls: an RHS is asked its axis (W_el and W_pl differ
by axis even though α is 2.0 for both); "major" and "minor" mean y-y and z-z of the drawing, so for an RHS with b > h the label
"major" is the drawing's y-y, not necessarily the stronger axis; the h/b of Table B.2 is taken from the typed h and b of the
section template (only the phase 3 shapes use it); the angle equal/unequal test is h == b of the template.

**Section Stage hand-off (2026-11-11, user-approved prototype `docs/prototypes/section-stage.html`).** Built: a new first tab,
"Stage", selected at the start, beside the unchanged clause tabs; the dock stays the only place inputs are typed.
Engine: `csm/stage.py` (`tension_frames`, `compression_frames`, `bending_frames`) returns, inside the tension,
compression and bending results, 120 equal steps from zero strain to the limit plus exact frames at ε/ε_y = 1, at the
limit and, in bending, where `moment_at` reaches M_pl (bisection on the engine's own function); each frame has the
strain ratio, strain, stress read from the B.4 curve, the strain and stress polylines over the normalised depth
(compression positive, uniform for tension and compression), `stress_over_yield`, marks and, in bending, the B.19 or
B.20 resistance if the limit were there. The source travels with the frames (`StageFramesOut.source`: code for tension and
compression, derived for bending, citing Gere and Timoshenko eq. (10-1), B.4, B.19 and B.20). The results also gained
`yield_resistance` and `above_yield` (tension, compression) and `above_elastic`, `above_plastic` (bending), so the headline
percentages are engine fractions. Tests: `tests/test_stage.py` (hand-checked: frame at ratio 1 is f_y and M_el, last frame
equals the reported result, tension and compression blocks uniform, M_pl frame, B.15 branch), frame contract tests in
`tests/test_api.py`; OpenAPI and `schema.d.ts` regenerated; the recorded fixtures of tension, compression and bending were
extended with the new fields from the real API (`apps/web/src/test/fixtures`, frames pretty-printed so the diff is large).
Web: `pages/StagePage.tsx` (case switch with statuses, headline and bar, notes folded, Drawing and 3D cut, slider, readout,
legend, source badge), `components/stage/` (`StageDrawing`, `Stage3D`, `StepCards`, `WhatIf`, `StageControls`, `Headline`,
`CaseSwitch`), `lib/stage.ts` (views from the responses, slider marks, animation, what-if frames, profile splitting),
`lib/stageLayout.ts`, `lib/stageSection.ts`, `lib/stage3d.ts` (pose, arrows, tones), `StageSectionDrawing` added to
`SectionSketch.tsx` (the lit governing plate for every template, and a quarter turn for minor-axis bending), `capGeometry`
and an optional `warp` added to `viewer3d/extrude.ts`, `outlineSolids` extracted in `lib/exploreScene.ts`, `symbols` filter
added to `Working`, `TableB2` exported from `BendingPage`. Tokens added in `styles.css` (steel, soft and deep orange and blue,
a soft border) with light and dark values. Judgement calls: the case in view is the user's pick, else the first one that is
done; the thickness sweep is asked only while the Stage shows compression; what-if frames are the section's engine frames
below the sweep point's limit plus the sweep point itself (the point has no percentage, so none is shown, and no flat width c);
one magnification (x10) and a drawn length of 2 x the larger side; arrows are as long as the stress, scaled so the longest
slider arrow is 0.55 of the larger side; Tension card 1 and card 3 are two-bar drawings because the engine has no figure
for them, card 2 of bending uses `blocks_figure`; the bending base curve comes from one extra `/deformation-capacity` query
with the bending k_σ, asked for only while the Stage shows bending; middle slider ticks that would crowd are dropped.
Tests: `lib/stage*.test.ts`, `pages/StagePage.test.tsx`, `App.stage.test.tsx`, `components/stage/Stage.test.tsx`. Left: the
card charts are the engine's figures at 340 px and their own annotations crowd a little; there is no live ring on the card
charts while the slider moves (only the what-if ring on the base curve); the clause tabs are not retired; the 3D cut was
checked in a software WebGL browser only; no phone layout.

## 4c. Phase 1b spec: section templates

Decided 2026-10-09: all six shapes of B.2 get a template; c is derived from the dimensions where
Tables 7.2 to 7.4 or 8.2.2(5) print or draw it (the working says which), and typed where nothing
in the PDF defines it. A, W_el and W_pl stay typed (standing rule). The manual "plates one by one"
route and the typed σ_cr,cs route stay as alternatives.

### Dimensions and plates per shape

All dimensions are typed, start empty, in mm. "Plates" are what B.5 (B.8, B.9) receives; each
plate gets its own typed k_σ (EN 1993-1-5, outside the PDF), labelled internal or outstand so the
user knows which k_σ case to look up.

| Shape | Fabrication | Dimensions | Plates for B.5 and their c | Source |
|---|---|---|---|---|
| I-section | rolled (r) or welded (s) | h, b, t_w, t_f, r or s | web: c_w = h − 2t_f − 2r (welded: − 2s), internal; flange outstand: c_f = (b − t_w − 2r) / 2 (welded: − 2s), outstand | Table 7.2 and 7.3 sketches (c between fillet or weld toes) |
| Channel | rolled (r) or welded (s) | h, b, t_w, t_f, r or s | web: c_w = h − 2t_f − 2r, internal; flange outstand: c_f = b − t_w − r (welded: − s), outstand | flange: Table 7.3 draws the rolled channel (welded: by analogy); web: the I-section web sketch, by analogy, with n_w = 1 for channels in the Table 7.2 α_c note (section 8, item 11) |
| T-section | rolled (r) or welded (s) | h, b, t_w, t_f, r or s, and c_stem | flange outstand: c_f = (b − t_w − 2r) / 2, outstand; stem: c_stem typed, outstand | flange: the I-section flange sketch, by analogy; stem: drawn nowhere, so typed (section 8, item 11) |
| Angle | none | h, b, t (h the longer leg) | one plate: b̄ = h, outstand | 8.2.2(5) printed: "h for equal-leg and unequal-leg angles" |
| RHS | none | h, b, t | web: c = h − 3t, internal; flange: c = b − 3t, internal | 8.2.2(5) and Table 7.2, printed |
| CHS | none | d, t | none: B.10 and B.11 use d and t | B.5.2(4), (5) |

Each derived c is a CalcStep (clause "8.2.2(5)", the formula, the numbers, LaTeX) and the working
labels the source ("c as drawn in Table 7.2" or "c = h − 3t, 8.2.2(5)"). The engine refuses
geometry that cannot exist (any c <= 0, 2t_f >= h, t_w >= b, t >= b/2 for an RHS, t >= d/2).

Hand-calculated values for the tests:
- Rolled I, h 200, b 100, t_w 5.6, t_f 8.5, r 12: c_w = 200 − 17 − 24 = 159.0; c_f = (100 − 5.6 − 24) / 2 = 35.2
- Welded I, h 300, b 150, t_w 6, t_f 10, s 5: c_w = 300 − 20 − 10 = 270.0; c_f = (150 − 6 − 10) / 2 = 67.0
- Rolled channel, h 200, b 75, t_w 8.5, t_f 11.5, r 11.5: c_w = 200 − 23 − 23 = 154.0; c_f = 75 − 8.5 − 11.5 = 55.0
- Rolled T, h 100, b 100, t_w 6, t_f 8, r 10: c_f = (100 − 6 − 20) / 2 = 37.0; c_stem as typed
- RHS 100 x 50 x 4: c_web = 88.0, c_flange = 38.0
- Angle 100 x 75 x 8: b̄ = 100.0

### Live SVG sketch (dock, Section group)

- Order in the group: section type, fabrication (I, channel, T), the sketch, the dimension fields,
  then A, γM0 and holes.
- The sketch redraws on every keystroke from the typed dimensions only. It never shows a number the
  user did not type, except the engine's c values (see below).
- Before every dimension is given, or while the shape cannot exist, the sketch is a schematic:
  dashed outline in fixed proportions, symbol labels only, captioned "Schematic: not to scale until
  every dimension is given". The proportions are a drawing choice, not values, and never fill a field.
- Once complete and valid, it is drawn to scale (one scale for both directions), solid, with
  dimension lines labelled "h = 200" and so on, the y-y (major) and z-z (minor) axes, fillets of
  radius r or weld triangles of leg s.
- Field and sketch are linked: focusing a field highlights its dimension line; hovering a dimension
  line highlights its field; clicking a dimension line focuses the field.
- The flat widths c are drawn as a tinted band on each plate with its symbol (c_w, c_f). Their
  values come from the engine (the latest B.5 response) and appear when available; the browser
  never computes c.
- Geometry that cannot exist (for example 2t_f >= h) shows a plain message under the sketch naming
  the dimensions involved; the sketch stays schematic. These are drawing-feasibility checks; the
  engine repeats them and is the authority.
- Accessible: the SVG has role="img" and an aria-label listing the shape and the typed dimensions.
  Colours from the CSS tokens, so it works in dark mode. Fits the dock width and the phone drawer.

### Deformation group and the rest of the site

- "Slenderness from": "Section dimensions (8.2.2(5))" for a template shape (the default route once
  a type is picked: a UI mode, not a value), "Flat plates entered one by one", or "A typed σ_cr,cs".
  For CHS: "Diameter and thickness" or "A typed σ_cr,cs". d and t move to the Section group.
- With the template route, the Deformation group lists the shape's plates (static per shape: name,
  internal or outstand, the c formula as text) with one empty k_σ field each; ν and Ω as today.
- Deformation tab: the plate table shows each c with its source, from the engine.
- Compression and Tension: unchanged, they take the same geometry.
- Explore: the comparison accepts the template geometry; the slider multiplies t_w, t_f and t (h, b,
  r, s, d stay); the engine re-derives c at each point. The 3D scene draws the assembled section
  (web and flanges in place, extruded) from the typed dimensions, with the wrinkles on the plate the
  engine reports as governing. Fillets may be omitted in 3D (say so in a caption).

## 4d. Phase 1c spec: section properties and the geometry modal

Decided 2026-10-09 (option 2): section properties are computed from the typed template dimensions
as reference values only. They enter a calculation only when the user clicks Use, which copies the
value into its input field (the same idea as Load example). Label everywhere: "computed from your
dimensions: geometry, not a rule of EN 1993-1-4".

### Engine (`sections/properties.py`, `POST /api/v1/section-properties`)
- Method: build each template's outline as a polygon (fillets and corner radii as arcs of enough
  segments that A is within 0.01 % of the exact value; welds as triangles of leg s) and integrate
  (Green's theorem) for A, centroid, I_y, I_z, I_yz. One routine for all six shapes.
- Outputs: A; centroid (y_c, z_c) from a stated origin; I_y, I_z; for angles also the principal
  axes (angle and I_u, I_v); W_el,y and W_el,z (to the extreme fibre on each side, both reported
  when they differ, the smaller one marked); plastic neutral axis positions and W_pl,y, W_pl,z
  (equal-area axis, by bisection where symmetry does not give it); extreme-fibre distances; shear
  centre (thin-walled approximation, labelled: I, RHS, CHS at the centroid; T and angle at the
  meeting point of the leg centrelines; channel e = 3 b'² t_f / (6 b' t_f + h' t_w) from the web
  centreline, b' = b − t_w/2, h' = h − t_f). No I_t or I_w (Annex B does not use them).
- New typed inputs needed for honest geometry (empty, 0 allowed for sharp): RHS outer corner
  radius r_o (inner radius taken as max(r_o − t, 0), stated); angle root radius r. These affect the
  properties and the drawing only, not c (8.2.2(5) fixes c = h − 3t and b̄ = h).
- Tests against published tables and hand values:
  - Rolled I h 200, b 100, t_w 5.6, t_f 8.5, r 12: A 2848 mm², I_y 1943 × 10⁴ mm⁴, I_z 142.4 × 10⁴,
    W_el,y 194.3 × 10³ mm³, W_pl,y 220.6 × 10³, W_el,z 28.47 × 10³, W_pl,z 44.61 × 10³ (within 0.5 %).
  - RHS 100 × 50 × 4, r_o 0 (sharp): A = 100·50 − 92·42 = 1136; I_y = (50·100³ − 42·92³)/12 =
    1 441 259; W_el,y 28 825; W_pl,y = 50·100²/4 − 42·92²/4 = 36 128; I_z 473 659; W_el,z 18 946;
    W_pl,z 21 928.
  - CHS 100 × 5: A 1492.26; I 1 688 115; W_el 33 762; W_pl = (d³ − (d − 2t)³)/6 = 45 167.
  - Symmetry checks (centroid of I and RHS at mid-height), a T and an angle by an independent
    hand decomposition into rectangles, and the channel shear centre formula.

### Website
- The sketch leaves the dock. The Section group keeps the type, fabrication and dimension fields,
  plus a "Section geometry" button with a small thumbnail of the shape that opens the modal.
- Modal (role="dialog", focus kept inside, Esc closes, full screen at phone width):
  - Left: the large to-scale SVG (the phase 1b sketch, extended).
  - Right, "Show" checkboxes: dimensions, flat widths c, y-y and z-z axes, centroid, plastic
    neutral axis, shear centre, principal axes (angles), fillets and welds. Defaults: dimensions,
    c, axes, fillets on; the rest off. Choices remembered in localStorage (try/catch).
  - Right, the dimension fields: the same state as the dock (not a copy), with the field and
    dimension-line linking of phase 1b.
  - Right, "Properties (from geometry)": each value with unit and source label; a Use button where
    an input field exists (A today; W_el, W_pl and the neutral-axis inputs get theirs when phases
    2 and 3 add the fields). Values only from the engine.
- After Use, the field shows "copied from geometry"; if a typed A differs from the geometry A by
  more than 0.5 %, a note under the field says so with the geometry value. Nothing is copied
  without a click.
- The sketch can mark the centroid (circle with cross), the plastic neutral axis (dashed line) and
  the shear centre (small square), each with a legend entry, only when their checkbox is on.
- Load example: also fills r_o or r when the example shape needs it (the I-section example does not).

## 4e. Phase 1d spec: "?" help on every input

Every input in the dock and the geometry modal gets a "?" button beside its label. Click (not
hover) opens a small panel under the field; Esc or a second click closes it; one open at a time;
screen readers get a button named "What is <label>?" and the panel as its described content.

Panel, four short parts, plain language for beginners:
- What it is (one or two sentences).
- Why it is needed: the clauses and formulas that use it (this replaces the "Used in ..." line
  under each field, which moves into the panel).
- Where to get it: the source. It names a clause, a table, a standard or a document; it never
  suggests a number of its own. Quoting a value printed in EN 1993-1-4 with its clause is fine
  (E = 200 000 N/mm², 5.1.5).
- Source tag: "In EN 1993-1-4 (clause)" or "Outside EN 1993-1-4: you provide it".

Content (one source of truth): `src/stainless_csm/data/input_help.json`, keyed by the dock field
key (fy, fu, family, grade, E, enhanced, sectionType, fabrication, h, b, tw, tf, t, r, s, ro, d,
cStem, area, gammaM0, hasHoles, route, nu, omega, sigmaCr, and the plate width, thickness and k_σ
fields as one entry each), served at `GET /api/v1/input-help`. A Python test checks the JSON is
complete and short (each part at most about 200 characters); a web test checks every rendered
field has an entry.

Facts the text must use (checked against the PDF):
- f_y, f_u: Table 5.1 by grade and product form, or the specified values; for cold-formed
  sections the averages f_ya, f_ua of 5.1.2.3 may be used (B.3(3)).
- E and ν: 5.1.5 gives E = 200 000 N/mm² and ν = 0.3.
- γM0: 8.1 NOTE gives 1.10 unless the National Annex gives another value.
- Ω: defined in 7.4.3.5(3) as a project-specific parameter that sets the maximum permissible plastic strain; the NOTE there gives 15 unless the National Annex gives a different value. It is a nationally determined parameter with a code value. The field stays empty until the user decides (section 9).
- k_σ: EN 1993-1-5:2024, 6.4.1, by plate support (internal or outstand) and stress ratio ψ;
  outside EN 1993-1-4.
- σ_cr,cs: numerical methods (for example a finite strip program) or the analytical expressions
  of reference [9] (B.5.2(2)); outside EN 1993-1-4.
- Dimensions h, b, t_w, t_f, t, r, s, r_o, d: the manufacturer's section table or the drawings.
  r and s change c (Tables 7.2, 7.3); r_o and the angle r change only the section properties.
- c_stem: typed because the PDF draws no flat width for a T-section stem.
- A: the section table, or Use from the Section geometry window.
- Holes: B.6.1(2) sends sections with holes to EN 1993-1-3:2024, 8.1.2 or EN 1993-1-1:2022, 8.2.3.
- Section type: B.2 lists the six shapes Annex B covers.

## 4f. Phase 2 spec: bending about an axis of symmetry (B.6.3.1(1), B.6.3.2, Table B.2)

- Scope: bending about an axis of symmetry only: I-section (major, minor), RHS (major, minor),
  CHS (any), channel (major), T-section (minor). Channel minor, T-section major and all angles show
  "B.6.3.3: arrives in phase 3" (not a refusal of the standard, a not-built-yet message).
- λ_LT gate (B.6.3.1): λ_LT <= 0.2 gives B.19 or B.20; 0.2 < λ_LT <= 0.4 shows "B.18 interpolation:
  arrives in phase 3"; λ_LT > 0.4 is refused: "B.6.3.1 does not apply, use 8.2.4".
- The strain limit ε_csm/ε_y comes from B.5.1 run for the section **in bending**: the plates carry a
  bending stress pattern, so their k_σ differ from compression (for example a web in pure bending
  against one in uniform compression). New typed inputs, empty: one k_σ per plate for bending about
  the chosen axis (and a typed σ_cr,cs for bending on that route). The compression k_σ stay as they
  are. See section 8, item 13.
- New inputs (Bending group of the dock, each with "?" help): axis of bending (major, minor; any
  for CHS), W_el and W_pl about that axis (Use buttons from the geometry window for the chosen axis),
  λ_LT, and the bending k_σ per plate. γM0 and the material are shared.
- Table B.2 as `data/bending_parameters.json`, looked up by type, axis and h/b (the h/b rows matter
  only for phase 3 shapes, but the whole table goes in now).
- Engine `csm/bending.py`: B.19 for ε_csm/ε_y < 1, B.20 from 1, with α from Table B.2; every step a
  CalcStep with LaTeX, clause B.6.3.2 (and B.6.3.1 for the gate). Service `run_bending`, endpoint
  `POST /api/v1/bending`, contract test.
- Hand values (austenitic f_y 230, f_u 540, E 200 000, so E_sh 3417.79; W_el 194 318 mm³,
  W_pl 220 640 mm³, γM0 1.1, α 2.0):
  - ε_csm/ε_y = 0.8: B.19, M = 0.8 × 194 318 × 230 / 1.1 = 32 504 102 N mm
  - 1.0: B.20, M = W_el f_y / γM0 = 40 630 127 N mm (continuity with B.19)
  - 3.0: B.20, M = (W_pl f_y / γM0)[1 + (E_sh/E)(W_el/W_pl)(2) − (1 − W_el/W_pl)/3²] = 46 910 950 N mm
  - 6.0: B.20, M = 49 452 570 N mm
  - Limit: on the pure B.20 function with E_sh = 0, M tends to W_pl f_y / γM0 = 46 133 818 N mm.
- Bending tab: result card M_csm,c,Rd in kN m, the formula used and why, α with the Table B.2 row
  lit; charts: M_csm,c,Rd against ε_csm/ε_y with M_el and M_pl as reference lines and the section
  as a dot; the strain and stress blocks across the depth at ε_csm (2D). Help topic, symbols.
- Load example: adds major axis, W_el,y 194 300 and W_pl,y 220 600 (published table values for the
  example I-section, labelled example), λ_LT 0.15 (example only), bending k_σ 23.9 for the web
  (EN 1993-1-5, pure bending) and 0.43 for the flange outstand (example only).

## 4g. Phase 2b spec: finite strip buckling (B.5.2(2))

Decided 2026-10-21. B.5.2(2) lets σ_cr,cs come from a numerical method. This phase adds a finite strip
analysis of the section template, as CUFSM does it:
- the signature curve: the critical stress against the half-wavelength;
- the mode at every point of the curve, split into global, distortional, local and other (constrained
  finite strip, cFSM);
- the buckled shape in 2D and 3D.

Its local buckling stress becomes a third source of σ_cr,cs, beside the most slender plate (B.9) and a
typed value. Nothing changes for a user who does not choose it.

The solver is pyCUFSM, a Python port of CUFSM by ClearCalcs (not affiliated with Prof. Schafer or Johns
Hopkins). A numpy-only prototype was written and checked on 2026-10-21. Its results are the test values
below, and it is the fallback if the spike fails.

Why pyCUFSM and not our own solver: its cFSM (the G, D, L, O split) is complete and tested, and that split
is the hardest part to get right. "pyCUFSM, a port of CUFSM" is also a source engineers already trust.
Equation constraints, springs and general boundary conditions are untested upstream; this phase does not
use them.

### Step 1: spike (before any other work)

- **Dependency.** Add `pycufsm==0.2.0` (pinned, because the version is 0.x) to `dependencies` in
  `pyproject.toml`. It brings numpy and SciPy. Add a mypy override for `pycufsm.*`, as for plotly.
  - Wheels exist for CPython 3.10 to 3.14 on Linux (x86_64, aarch64, musl), macOS and Windows.
  - Vercel is only the demo host; production moves elsewhere. Its 500 MB Python limit and the slower cold
    start (SciPy) decide nothing.
- **Licence.** Read its LICENSE file (AFL-3.0 according to PyPI). Add a "Third-party software" line to the
  README that keeps its notice.
- **Results.** Run the sections of the test list below through pyCUFSM. They must match the prototype
  values within 1 %.
- **Classification of outstands.** Find out how its cFSM classifies the local minimum of the I-section.
  - In the Ádány and Schafer definition, the free edge of an outstand is a main node. Flange outstand
    buckling may therefore come out partly distortional.
  - Record the shares. They decide the Help text, and whether the σ_cr,cs rule below must change.
- **Speed.** Time 80 half-wavelengths for a five-plate section. The prototype found that BLAS threads made
  small eigen solves slow (85 ms against 6 ms per solve). If pyCUFSM shows the same, set
  `OPENBLAS_NUM_THREADS=1` and `OMP_NUM_THREADS=1` in the API process before numpy loads.
- **Record the calls.** Write into the hand-off the pyCUFSM calls used: functions, arguments, and the
  classification normalisation chosen.
- **If pyCUFSM fails any of this, stop and report.** The fallback is the numpy-only prototype: the signature
  curve, a local-only curve with the fold lines held, and an approximate G, D, L split from the junction
  translations. It would then have to be added to the repository.

### Engine (`src/stainless_csm/buckling/`)

- `solver.py` is the only file that imports pycufsm. Everything else uses the engine's own dataclasses, so
  the solver can be swapped.
- `strip_model.py` builds the strip model of a template from the typed dimensions: plate centrelines with
  sharp corners.

  | Shape | Centreline model |
  |---|---|
  | I-section | flanges at ±(h − t_f)/2, width b; the web between the flange centrelines |
  | Channel | web at t_w/2 from the back; flanges b − t_w/2 long |
  | T-section | flange at t_f/2 below the top; the stem from the flange centreline to the stem tip |
  | Angle | legs h − t/2 and b − t/2 long, meeting at (t/2, t/2) |
  | RHS | the (b − t) × (h − t) centreline rectangle |

  - Root radii, weld legs, the corner radius r_o and the flat widths c of 8.2.2(5) do not enter the model
    (section 9). The working says so.
  - CHS is not modelled: B.11 already gives σ_cr,c.
  - Six strips per plate. In the prototype that was converged to 0.03 %: the I-section below gives
    209.17 N/mm² with six strips and 209.11 with twelve.
- **Stress cases.** Stress is positive in compression.
  - Compression: 1 N/mm² on every node, so the load factor is the critical stress itself.
  - Bending about an axis of symmetry (the phase 2 scope: I-section major and minor, RHS major and minor,
    channel major, T-section minor):
    - the stress is linear about the centroidal axis, with 1 N/mm² at the extreme compression fibre of
      the real section (h/2 for major-axis bending of an I-section, not the flange centreline);
    - σ_cr,cs is then compared with f_y at the fibre where W_el f_y is (section 9);
    - other axes answer "B.6.3.3: arrives in phase 3", as the Bending tab does.
- **Half-wavelengths.** 80 values, log-spaced from 0.2 × the narrowest plate to 50 × the larger of h and b.
  Each minimum is refined by a golden-section search. These are fixed numerical settings, shown in the
  working, not inputs (section 9).
- **Outputs** (`BucklingResult`):
  - the section nodes;
  - for each half-wavelength ℓ: the critical stress σ_cr(ℓ), the shares p_G, p_D, p_L, p_O (summing to
    1), and the mode shape (nodal displacements, scaled so the largest is 1);
  - the minima, each with ℓ, σ_cr and the dominant mode;
  - σ_cr,cs and the rule that gave it, or none with the reason;
  - notes and the trace.
- **The σ_cr,cs rule** (section 9):
  - Take the first minimum of the unconstrained curve, when its dominant mode is local. This is what the
    CSM literature does with CUFSM.
  - If the curve has no such minimum, give no value and say why. Examples: a stocky section where local
    buckling runs into global; an angle, where leg buckling and torsion are one mode. The message points
    to the plate route or a typed value. No rule is invented.
- **Source and trace.** A new source, `SigmaCrSource.FINITE_STRIP = "finite strip analysis of the section
  (B.5.2(2))"`. Its trace step has clause "B.5.2(2)" and names the solver and its version, ℓ and the
  dominant mode. λ_p,cs then follows by B.8, as today.
- **Service.** `run_buckling(geometry, E, ν, case)`.
  - A new geometry route, `GeometryKind.FINITE_STRIP`, for B.5, B.6.2 and B.6.3. B.5 and B.6.2 use the
    compression case and B.6.3 the bending case.
  - Cache results keyed by the inputs (a frozen key), because one run takes about 0.3 s.

### API

- **New endpoint.** `POST /api/v1/buckling` takes the template dimensions, E, ν and the case (compression,
  or bending about an axis). It returns:
  - the whole curve with every mode shape (about 80 × nodes × 4 numbers, so the browser can move along the
    curve without another request);
  - the minima;
  - σ_cr,cs, or the reason there is none;
  - the trace.
- **Existing endpoints.** The deformation, compression and bending requests accept the new route
  (`geometry.kind = "finite_strip"`), with the same template fields as `template` and no k_σ.
- **Errors.** Domain errors are a 422, as today: a missing dimension, an impossible shape, a CHS on this
  route, or a bending axis that is not one of symmetry ("arrives in phase 3").
- **Tests.** Contract tests for the new endpoint and the route.

### Website

- **The route.** "Slenderness from" (Deformation group, and the same in the Bending group) gets a new
  choice: "Finite strip analysis of the section (B.5.2(2))".
  - It is offered for the five plate shapes once every dimension is in.
  - Choosing it is the user's click. It asks for E and ν and no k_σ.
- **Buckling view.** In the Deformation tab (and in the Bending tab for the bending case), when the route
  is chosen:
  - **Signature curve** (Plotly):
    - x is the half-wavelength ℓ in mm on a log axis; y is σ_cr in N/mm²;
    - the line is coloured by the dominant mode, with the shares as a thin stacked band under it;
    - f_y is a horizontal line;
    - the minima are marked and labelled, and the point that gives σ_cr,cs is highlighted.
  - **Picking a point.** Click on the curve, or use a slider along it (keyboard-operable). Without another
    request, this shows:
    - the cross-section mode in 2D (SVG): the undeformed centreline dashed and the buckled shape solid,
      scaled to a fixed share of the section size and labelled "shape only, not a displacement";
    - the shares G, D, L, O as a bar;
    - the member in 3D (the existing three.js scene): the mode times sin(π y / ℓ) over three half-waves.
  - **Label.** The tab says once: "computed from your dimensions by the finite strip method (pyCUFSM): a
    numerical method B.5.2(2) allows, not a formula of EN 1993-1-4".
- **Debounce.** Requests wait 300 ms after the last change and show a "calculating" state, because each run
  takes a few tenths of a second.
- **Explore.** With this route, the thickness sweep shows a message, as the typed σ_cr,cs route does today:
  a sweep would need one analysis per point. The sweep with the finite strip is phase 7. The README
  sentence "the CSM does not calculate a buckled shape" gets a pointer to the new view.
- **Help.** A "Buckling modes" topic:
  - what the signature curve is;
  - local, distortional and global buckling, with the three test sections below as pictures;
  - why the finite strip σ_cr,cs is higher than the most slender plate (the plates restrain each other);
  - the limits of the model: centrelines, sharp corners, simply supported ends.
- **Symbols.** ℓ for the half-wavelength (not a, which B.25 uses), σ_cr(ℓ), and p_G, p_D, p_L, p_O. The
  "route" entry of the input help gets the new choice.
- **Load example.** Unchanged: the example keeps the plate route.

### Test values

From the prototype: E 200 000 N/mm², ν 0.3, centreline model, six strips per plate. k is σ_cr b² 12(1 − ν²)
/ (π² E t²).

- **Internal plate** (a square tube, centreline 100 × 100, t 1): k = 4.00 at ℓ = b (theory 4.000), within
  0.5 %.
- **Outstand** (b 100, t 1, one long edge held, through `solver.py` with explicit nodes): k = 0.425 + (b/ℓ)²
  within 1 % at ℓ = 500, 2000 and 10 000 mm. The prototype gives 0.4642, 0.4280 and 0.4256.
- **I-section** h 300, b 200, t_w 4, t_f 6:
  - Compression: the first minimum is σ_cr = 209.2 N/mm² at ℓ ≈ 231 mm, local.
    - B.9 gives 139.5 for the web (k_σ 4, c 288) and 291.4 for the flange (k_σ 0.43, c 98). The plate
      route takes 139.5.
    - With f_y 230: λ_p,cs is 1.049 against 1.284, and ε_csm/ε_y is 0.750 against 0.638 (B.15 gives
      18 % more).
  - Long half-wavelengths: the minor-axis Euler stress, π² E I_z / (A ℓ²), with I_z and A of the
    centreline model, within 1 % at ℓ = 10 000 mm.
  - Major-axis bending, with 1 N/mm² at the extreme fibre: σ_cr = 388.3 N/mm² at ℓ ≈ 367 mm, local.
- **Stocky I-section** h 200, b 200, t_w 9, t_f 15, compression: σ_cr = 2087 N/mm² at ℓ ≈ 405 mm, local.
- **Lipped channel** 200 × 75 × 20 × 1.5 (not a template; through `solver.py` with explicit nodes, as
  CUFSM's classic check): minima at ℓ ≈ 155 mm, σ_cr 56.9 (local), and at ℓ ≈ 810 mm, σ_cr 141.4
  (distortional), then global.
- **Mesh.** Six against twelve strips per plate agree within 0.5 %.
- **Shares.** Every set sums to 1. The I-section local minimum comes out local (wording to be fixed after the
  spike shows how pyCUFSM classifies outstands).
- **Front end.** The route; the chart; picking a point updates the 2D shape and the bar without a request.
  WebGL is mocked, as in the Visualise test.

### Who does what (section 4a)

- **Opus:** the spike, the σ_cr,cs rule and the review of the engine.
- **Sonnet:** the engine, the route, the buckling view and the 3D member.
- **Haiku:** the API boilerplate, the types, the symbols, the input help and the Help draft.

## 4h. Source rule: every number names its source

Decided 2026-11-05 (see the amendment at the top). Calculations from outside EN 1993-1-4:2025 are allowed
when their source is cited. No AI-generated formula or "math magic": a rule enters the tool only from a
source a reader can open.

Every derived value (each `CalcStep`) and every chart or 3D view carries exactly one source kind, shown in
the UI as a badge:

- **Code:** an EN clause or formula, for example "EN 1993-1-4:2025, B.6.3.3(3)" or "EN 1993-1-4:2025,
  Formula (9.1)".
- **Textbook:** author, edition, equation and page, for example "Gere & Timoshenko, Mechanics of Materials,
  2nd ed., eq. (10-28), p. 538".
- **Paper:** a numbered reference from the standard's Bibliography, or a full citation, for example "ref. [10]
  Fieber, Gardner and Macorini (2019)".
- **Input:** a value the user typed, or copied with a Use click.
- **Derived:** allowed only when every step shown cites one of the kinds above; the steps are shown in the
  working.

A value or picture with no source is not shown. Illustrative drawings say "illustrative" and give no numbers.

Still true: inputs start empty and nothing is pre-filled. A cited outside rule is a route the user chooses
(for example the equilibrium neutral axis of section 9, or the 9.2 deflection), never a hidden default.

Status (2026-11-06):
- Done: a `source` field on `CalcStep` (`SourceKind` code, textbook, paper, input, derived, plus the citation
  text), returned by the API on every step and shown as a badge with the citation in the working panel.
  Every engine step sets its source explicitly (tests/test_sources.py). Today only Code and Input are used;
  λ_LT is Input (typed, member design), with B.6.3.1(1) named as the 0.2 gate.
- Done: chart hover text names the unit and clause of every value, reference lines hover, and each figure
  carries a `readout` (value tables with the source kind, CSV export, pin card, linked pins across tabs);
  tests/test_viz_hover.py, tests/test_viz_readout.py.
- Done: the 3D view on the Explore tab carries an "Illustrative" badge on the view itself; a computed shape
  (phase 2b) will say "Computed (finite strip, B.5.2(2))".
- Done: the Ω label in `apps/web/src/lib/example.ts` and the Ω tag in `data/input_help.json` now cite
  7.4.3.5(3) NOTE (15 unless the National Annex gives a different value). Ω is still typed, never pre-filled.
- Done: textbook hand checks in tests/test_gere_checks.py (Gere Prob. 10.3-7 section properties; B.20 with
  E_sh = 0 against eq. (10-17); B.20 against the bilinear rectangle of Prob. 10.7-7, marked Derived).

To do:
- a source badge on each chart and 3D view itself (today the value tables show the source kind, and the
  hover text names the clause);
- (closed 2026-11-30, open questions in docs/csm-review-items.md) the steps flagged as unsure when the sources were
  assigned: the channel and T-section flat widths, σ at C1 ε_u, M_el and M_pl, the elastic-perfectly plastic ε_y;
- the equilibrium neutral axis of B.6.3.3(3), from the Gere chapter named in section 9;
- the serviceability deflection of 9.2 (Formulae 9.1 and 9.2, Table 9.1), if displacements are wanted.

## 4i. Phase 2c spec: resultant forces of the stress block (Gere eqs. 10-3, 10-4)

Asked for by the user on 2026-11-17: "show the forces as shown in the textbook, by integrating the stress
distribution". **Built 2026-11-24** for a section template symmetric about the bending axis (see the build notes at the end of this section). This is a picture and a readout, not a resistance: M_csm,c,Rd stays the value of
B.19 and B.20.

**What it shows**, at every frame of the Stage slider, for bending:
- the compression force and the tension force (Gere's C and T, Fig. 10-4b, p. 518), each as one arrow at
  the centroid of its part of the stress block;
- the distance of each force from the neutral axis, and the lever arm between them;
- the moment of the drawn stress block, force times lever arm;
- the block split into its parts, each with its own force and distance: the elastic core, the yielded zone
  at f_y (Gere Fig. 10-7 and eq. (b), p. 521), and the part above f_y that the B.4 hardening adds.

**Source (section 4h): Derived.** Every step cites one of:
- Textbook: Gere & Timoshenko, Mechanics of Materials, 2nd ed., eq. (10-3), p. 516 (the force, ∫σ dA) and
  eq. (10-4), p. 517 (the moment, ∫σ y dA); Fig. 10-4 and eq. (10-8), pp. 518 to 519 (T and C at the
  centroids of the two areas); Fig. 10-7 and eq. (b), p. 521 (plastic zone and elastic core).
- Code: EN 1993-1-4:2025, B.4, for the stress at each strain (as the frames already do).
- Geometry: the section outline from the typed dimensions (`sections/properties.py`), reference only.

**Scope.**
- Bending about an axis of symmetry (the B.6.3.2 scope of phase 2): the neutral axis is at mid-depth, as
  the frames assume today.
- Unsymmetric sections come with phase 3. The same routine then finds the neutral axis from ∫σ dA = 0
  (eq. 10-3), which is the equilibrium route of B.6.3.3(3) that section 9 already assigns to this chapter.
- It needs the outline. Offered for a section template, and for a custom section once the request carries
  its nodes and links (`custom_loops`). With plates typed one by one, or a typed σ_cr,cs with no section,
  there is no outline: the view says so and shows no forces.
- Tension and compression: every fibre has the same stress, so there is one resultant at the centroid,
  σ times the typed A. No integration; it is the term of B.12, B.15 and B.16 before γ_M0.

**Engine** (`csm/stress_resultants.py`, called where `bending_frames` is called).
- The frame's stress is a straight line between its corner depths (-1, -1/r, 0, 1/r, 1, with
  r = ε/ε_y). Cut the outline by lines parallel to the bending axis at those depths: at most four bands.
- In one band σ = a + b z, with z measured from the neutral axis. With the band's area A_k, first moment
  S_k and second moment I_k about the neutral axis (Green's theorem on the clipped polygon, as `_clip` and
  `_moments` do today):
  - force of the band: F_k = a A_k + b S_k
  - moment of the band about the neutral axis: M_k = a S_k + b I_k
- F_c is the sum over the bands on the compression side and F_t over the tension side; the distance of
  each force from the neutral axis is its moment over its force; the lever arm is the sum of the two
  distances; the moment of the block is the sum of the M_k.
- This is exact for the polygon: no numerical quadrature and no step size. Fillets and circles are
  already polygons of many sides in `properties.py`.
- The parts: inside a yielded band the stress is split into f_y (constant) and σ - f_y (linear from
  zero), so the yielded zone and the hardening part each get a force and a distance.
- Minor-axis bending cuts by lines in the other direction; write the routine with the `normal` vector, as
  `_side` does. `_clip` and `_moments` are private to `properties.py` today: share them, do not copy them.
- Symbols: Gere's C and T are written F_c and F_t, because C₁, C₂ and C₃ are the Table B.1 coefficients.
- Each frame gains `resultants` (None when there is no outline): F_c, F_t, z_c, z_t, the lever arm, the
  moment of the block, and the parts. A CalcStep for the limit frame shows the working with its sources.
- Check carried in the result: F_c = F_t for these sections (relative difference under 1e-9).

**Why the block's moment is not M_csm,c,Rd.** The view shows both, labelled "moment of the drawn stress
block (Gere eq. 10-4)" and "M_csm,c,Rd (B.19 or B.20)", with the three reasons:
1. γ_M0 divides the code value and not the block.
2. B.20 is a fitted formula. It equals the integral exactly for a rectangle without hardening
   (tests/test_gere_checks.py, eq. 10-17); for other shapes and with hardening it lies within about 1 %,
   on either side (see the values below).
3. W_el and W_pl are typed for B.19 and B.20; the block is integrated over the drawn outline. A table
   value typed for W differs slightly from the geometry.

**Website.**
- Stage, bending case: a "Forces" choice, off at the start. Turning it on is the user's click, as section
  4h asks for a route from outside the code. A "Textbook" badge with the citation sits on the view.
- 2D drawing: the two arrows beside the stress block at z_c and z_t, the lever arm as a dimension, and the
  readout lines F_c, F_t, lever arm and moment, in kN, mm and kN m.
- 3D cut: a switch between the field of arrows (today) and the two resultants standing at the centroids of
  the stress volume; a "parts" view that pulls the block apart into the elastic core, the yielded zone and
  the hardening part, each with its force.
- The browser integrates nothing: it draws the engine's values of the current frame.
- Help: one paragraph and a sketch after Gere Fig. 10-4 in "Buckling and bending"; symbols F_c, F_t, z_c,
  z_t and the lever arm.

**Build notes (2026-11-24).** Engine: `csm/stress_resultants.py` (`neutral_axis`, `stress_resultants`,
`fibre_table`, `fibre_forces`) on the new public `band_moments` of `sections/properties.py`; `csm/stage.py`
adds `resultants`, `fibre_force` and `axial_force` to each frame and `resultants_working`, `fibre_depth`
and `fibre_width` to the frames, through `with_resultants` and `with_axial_force`, called from
`services.run_bending`, `run_tension` and `run_compression`. Where it differs from the spec above:
- The distances are called d_c and d_t, not z_c and z_t, because z_c is already the vertical centroid in the
  glossary. The glossary group is "Stress block forces (textbook)".
- The working of the forces (four cited lines) travels with the frames and is shown under the Forces
  readout; it is not in the main calculation trace, so a textbook step never enters the code's working
  unasked.
- Hover: the engine also returns, per frame, the force from the nearer edge to each of 81 fibres, and once
  the width of the section at each fibre, so the browser reads them and integrates nothing.
- Website: the Forces switch on the Stage (2D drawing and 3D cut), the readout and parts table
  (`ForcesPanel`), the force column and hover cards of the drawing, and in the 3D cut the choice of two
  forces, parts pulled apart, or the field of arrows. Help: "The forces in the stress block".
- Custom and unsymmetric sections (built 2026-11-24, after the above): the request carries the nodes and
  links (`custom_section`) and the direction (`hogging`); `csm/equilibrium.py` finds the neutral axis of
  each frame from ∫σ dA = 0 (Gere eq. 10-3 with N = 0) with the extreme compression fibre at the slider's
  ε/ε_y, on `WidthProfile` of `sections/properties.py`, which gives the moments of any strip exactly and
  fast. The frames carry `neutral_depth`; the depth scale stays -1 to +1 over the whole section, so the
  axis is no longer at 0. A section outline is now used for the frames of a template too (the result is the
  old one for a symmetric section). Hogging is computed with the section turned over, then drawn mirrored as
  before. If the extreme tension fibre passes the end of the B.4 curve the frames fall back to mid-depth
  and a note says why. Not built: the clause (B.6.3.3) for the resistance of such a section, and
  unsymmetric templates (channel minor axis, T-section major axis, angles), which `check_scope` still
  refuses. The 3D cut was checked as scene data in tests, not yet looked at in a browser.

**Values for the tests** (computed 2026-11-17 with the engine's own outline by the method above; the
implementer repeats each by hand before using it).

Gere Prob. 10.3-7 (p. 543): h 320, b 160, t_f 15, t_w 8, sharp corners, σ_y 250, E_sh = 0, major axis.
A = 7 120 mm², S = 799 870.8 mm³, Z = 900 200 mm³.

| ε/ε_y | F_c = F_t (N) | lever arm (mm) | moment of the block (N mm) | hand check |
|---|---|---|---|---|
| 1 | 703 281.25 | 284.335 | 199 967 708 | σ_y S; F = σ_y (Z/2)/(h/2) |
| 2 | 810 000 | 272.572 | 220 783 333 | flange 600 000 + web at f_y 130 000 + elastic core 80 000 |
| very large | 890 000 | 252.865 | 225 050 000 | σ_y A/2; arm = Z/(A/2); σ_y Z (eq. 10-9) |

The example I-section (rolled 200 x 100 x 5.6 x 8.5, r 12; f_y 230, E 200 000, E_sh 3 417.79, α 2.0),
major axis, with W_el 194 317.7 and W_pl 220 639.6 from the same outline and no γ_M0:

| ε/ε_y | F_c = F_t (N) | lever arm (mm) | moment of the block (N mm) | B.19 or B.20 (N mm) | B against block |
|---|---|---|---|---|---|
| 0.8 | 202 988 | 176.140 | 35 754 455 | 35 754 455 | equal |
| 1.0 | 253 736 | 176.140 | 44 693 068 | 44 693 068 | equal |
| 3.0 | 313 879 | 164.720 | 51 702 289 | 51 601 960 | -0.19 % |
| 6.0 | 337 437 | 161.053 | 54 345 226 | 54 397 737 | +0.10 % |

For the Gere section with E_sh = 0 at ε/ε_y = 2, B.20 gives 218 779 427 against 220 783 333: -0.91 %.

Tests: every row above; below first yield the block's moment equals (ε/ε_y) W_el f_y to 1e-9; F_c = F_t;
with E_sh = 0 the moment tends to f_y W_pl; a rectangle with hardening equals the formula of Gere
Prob. 10.7-7 (p. 548) to 1e-9; no outline gives `resultants = None`; the contract test.

**Who does what.** Sonnet: the engine, the tests, the API and the 2D drawing. Opus: review of the engine
and of the sources. Haiku: symbols, Help, types. Fable: only the 3D resultants and the parts view.

**To confirm with the user before building:** the "Forces" choice off at the start; showing the difference
between the block's moment and M_csm,c,Rd as a percentage with the three reasons.

## 4j. Website layout 2: tabs by load case (proposed 2026-11-17, not approved)

Proposed to the user on 2026-11-17, who asked for it to be written here. Nothing is built. The next step is
a prototype for the user to look at, as was done for the Section Stage (`docs/prototypes/`).

**The problem.** Two ways of dividing the results compete:
- the Stage divides by load case, with a switch inside it (tension, compression, bending);
- the other tabs divide by clause number (B.4, B.5, B.6.1, B.6.2, B.6.3) and show the same numbers again.

Material and Deformation are not results: they are steps on the way to every resistance, and the Stage
already shows them as its cards 1 and 2. With combined loading, the summary and the buckling view still to
come, tabs by clause would pass ten.

**The proposal: divide by load case only.** Keep the Stage; retire the clause tabs (the Stage hand-off in
section 4b lists "the clause tabs are not retired" among what is left; they were kept until the user
accepts the Stage).

```
Today:     Stage | Material | Deformation | Tension | Compression | Bending | Explore | Help
Proposed:  Summary | Tension | Compression | Bending | Combined | Compare | Help
```

- **Each load case is a Stage page.** The case switch becomes the tabs, and the name "Stage" disappears.
  Each tab keeps its status icon (waiting, done, not applicable, error).
- **One page, four depths**, from beginner to expert:
  1. the answer: the headline resistance and what it gains over yield;
  2. the picture: the drawing and the 3D cut with the slider;
  3. the three step cards: how far can it strain, what stress is that, what does it resist;
  4. the full working and every chart of that clause, when a card is opened.
- **Material (B.4) and Deformation (B.5) become steps.** Their charts, tables and working move inside cards
  2 and 1. B.5 belongs to the load case anyway: the k_σ of bending differ from those of compression.
- **Summary** is the phase 6 page (B.1 to B.3): every resistance in one place, the applicability checks and
  the flow diagram. It is the first tab.
- **Combined** (phases 4 and 5) is a fourth load case; its picture is the interaction curve or surface with
  the design point.
- **Compare** is today's Explore (stocky against slender), and later the generic sweep and the comparison
  of grades.
- **Clause numbers stay** as a badge on every card, and a small "jump to clause" menu opens the card that
  holds a clause, for a reader who thinks in clause numbers.
- **Buckling** (phase 2b) sits inside step 1 as a route, as section 4g already has it.
- **Teaching pieces** that are not Annex B (the plastic hinge, if approved) go under Help.
- **The dock does not change**: it stays the only place inputs are typed.

**Before a clause tab is deleted**, everything it shows that the cards lack moves into the opened card.
Known today: the metric cards of each tab, the plates table and the base curve at full size (Deformation),
the capacity curve and the compression point on the material curve (Compression), the tension chart
(Tension), Table B.2 and the two bending charts at full size (Bending), the material chart with its
plain-English explainer (Material). Make the full list from the six pages before starting.

**Work.**
1. Fable: a single-file prototype of the shell, with one load case filled in and a card opened, for the
   user to approve or correct.
2. Sonnet: the port, one load case at a time, the clause tab deleted only when its content has moved; the
   tests that name tabs (`App.*.test.tsx`) updated in the same step.
3. Help and the README screenshots follow the new names.

**To decide with the user:** the tab names; whether Summary is the first tab or the last; whether Material
also keeps a page of its own; the name of Compare.

## 4a. Who does what (model split and hand-off)

Each phase is split by model tier. Use one chat per task, not one chat switched between models, so each
agent starts with a clean context and only the brief.

| Model | Takes | Examples |
|---|---|---|
| Haiku | Mechanical work, pattern copying, transcription | Table B.2 into JSON; `symbols.json` entries and README regeneration; type regeneration; contract tests following existing ones; simple 2D charts (capacity curve, M against ε_csm/ε_y, α curves, bar charts, tornado, criterion bars); Help drafts; README rows; the phase-8 test repairs once the cause is known |
| Sonnet | Engine logic, hand-calculated tests, harder front end | `csm/compression.py`, `bending.py`, `combined.py`; continuity and limit tests; API routes and mappers; the compression, bending and combined pages; gain surfaces and the 3D stub column, beam and member views; the summary page; sweep, report export |
| Opus | Judgement, standard ambiguities, review | Drafting recommendations for the section 8 items and the section 9 decisions, which you decide; the B.6.3.3 neutral-axis procedure; the B.18 refusal rules; the applicability gate for B.1 to B.3; reviewing each phase's engine before merge; reviewing the phase 0 layout (section 4b) |

**Workflow per phase:**

1. Opus writes the phase spec from this plan: formulas, test values, refusals.
2. Sonnet writes the engine and tests, and checks each hand-calculated value independently.
3. Haiku does the API boilerplate, the generated types, the symbols, the README, the Help drafts and the simple charts.
4. Opus reviews the engine diff before merge. Sonnet reviews the Haiku output.

**Hand-off rule:** each chat ends by writing what it did and what is left into this file (the phase table in
section 4 and the checkboxes in section 10). The next chat starts from this file, not from memory of an earlier chat.

**Standing rule for every agent:** any value not in EN 1993-1-4 is a typed input. Nothing is pre-filled, taken
from another clause or standard, or assumed. See the rule at the top of this file.

## 5. Visualisations, per clause

"live" means it redraws as inputs change, driven by the engine through the API (the browser never
re-derives a formula). Every 3D surface gets a 2D contour of the same data beside it. Static sketches
in Help stay as they are.

### B.4 Material (B.4, B.5, Table B.1, Figure B.1)
- done: bilinear curve against the elastic-perfectly-plastic one, schematic and true-scale, Table B.1 with the selected row.
- Family comparison: austenitic, duplex and ferritic curves, normalised (σ/f_y against ε/ε_y), same f_y and f_u.
- E_sh against f_y/f_u, with the invalid region (C2 ε_u <= ε_y) shaded red. This explains the validation rule.
- Hardening surface (3D): x = f_y, y = f_u, z = E_sh, the invalid region cut out. Contour beside it.
- Ductility-cap map: C1 ε_u / ε_y over f_y and f_u, with the line where it equals 15 (the B.14 crossover).

### B.5 Deformation capacity (B.6 to B.11)
- done: base curve with zones, cap, your section; live 3D comparison with the thickness slider; plate and tube meshes.
- σ_cr,p against b̄/t with the f_y line, so λ is seen as where the two meet.
- λ_p,cs against b̄/t for each plate, with the governing plate highlighted (bar chart).
- Cap-source diagram: Ω against C1 ε_u / ε_y, showing which one sets the cap for the chosen family.
- Plates against CHS base curves on one chart, normalised.
- Heatmap: ε_csm/ε_y over (b̄/t, f_y), and over (λ, Ω).
- Plate-buckling mode animation (3D): the half-sine wave of B.9 growing as λ rises. Illustrative, labelled as such.
- Phase 2b (section 4g): the signature curve from the finite strip analysis, with the mode at each point as a 2D cross-section, the G, D, L, O shares and a 3D member. These are computed shapes, not illustrations.

### B.6.1 Tension (B.12 to B.14)
- done in step 2: tension point on the B.4 curve, the two caps with the governing one marked.
- Gain surface (3D): x = f_y, y = f_u, z = f_csm,t / f_y, one per family, with the crease where B.14 switches. The crease is exact: C1 C3 (1 - f_y/f_u) E / f_y = 15.
- Gain against f_y, one line per family, with the kink.
- Bar chart of f_csm,t / f_y for every Table 5.1 grade.
- 3D tension member, illustrative: an extruded section with load arrows, in one colour because stress in pure tension is uniform. No elongation is drawn or calculated. The section dimensions are typed inputs that only set the drawing's shape.
  **Amendment 2026-11-11 (user request, Section Stage):** the tension member of the Stage's 3D cut lengthens: the Stage's 3D cut now draws the member deforming by the engine's strain of the current frame (the strain of the slider frame, `StageFrame.strain`), under ONE rule for every load case: every strain is drawn 10 times larger (`STAGE_MAGNIFICATION` in `lib/stage3d.ts`), the cut face moves by strain x drawn length x 10 (the drawn length is 2 x the larger side of the section, illustrative). The view states the factor and says the length is illustrative; no displacement value is calculated or shown, so the 9.2 deflection method stays unused. 

### B.6.2 Compression (B.15 to B.17)
Done in phase 1: the capacity curve (with the junction marker and your section as a dot, without the slider dot)
and the compression point on the material curve. Remaining: the slider dot (Explore), the sensitivity chart,
the gain surface, the 3D stub column and the stocky-against-slender view with real resistances.
- Capacity curve: N_csm,Rd / (A f_y / γ_M0) against λ, with the B.15 branch, the B.16 branch and the cap. One marker where ε_csm/ε_y = 1: the base curve reaches 1 at λ = 0.68 for plates and λ = 0.30 for tubes, which is the same point as the B.6 and B.7 switch, not a second one. It is a true kink only if the cap does not govern. Your section as a dot, the slider as a second dot.
- Compression point on the material curve (ε_csm, f_csm), with the extra strength above f_y shaded.
- Continuity marker at ε_csm/ε_y = 1 (B.15 meets B.16 there).
- Sensitivity chart (tornado): how much N_csm,Rd moves for a change of p % in each input (f_y, f_u, t, Ω, E). The step p is a user setting, empty until typed, never a fixed 10 %.
- Gain surface (3D): f_csm / f_y over (λ, f_y/f_u), and over (λ, Ω), with contours.
- 3D stub column, illustrative: local waves from the live slenderness, coloured by N_csm,Rd / (A f_y / γ_M0). The column length is a typed input that sets only the drawing's proportions. No shortening is calculated or shown. Annex B has no displacement rule; clause 9.2 gives a serviceability deflection method (secant modulus, Formulae 9.1 and 9.2, Table 9.1), which the tool does not use yet, so the drawing stays illustrative and shows no displacement value.
  **Amendment 2026-11-11 (user request, Section Stage):** the compression member of the Stage's 3D cut shortens: the Stage's 3D cut now draws the member deforming by the engine's strain of the current frame (the strain of the slider frame, `StageFrame.strain`), under ONE rule for every load case: every strain is drawn 10 times larger (`STAGE_MAGNIFICATION` in `lib/stage3d.ts`), the cut face moves by strain x drawn length x 10 (the drawn length is 2 x the larger side of the section, illustrative). The view states the factor and says the length is illustrative; no displacement value is calculated or shown, so the 9.2 deflection method stays unused. 
- Stocky against slender side by side, as in the Visualise tab, now with real resistances.

### B.6.3 Bending (B.18 to B.20, Table B.2)
- Cross-section drawing to scale from the entered dimensions, with the neutral axes at the positions the user enters (or, when the user chooses the equilibrium route of section 9, solved by the cited method, with the source shown), and strain and stress blocks at ε_csm. Replaces today's shape-agnostic picture with real moments.
- M_csm,c,Rd against ε_csm/ε_y, with M_el and M_pl as reference lines, so the CSM gain above M_pl is seen at once.
- Effect of α: curves for α = 1.0, 1.2, 1.5 and 2.0 on one chart, the selected one highlighted; Table B.2 beside it with the selected row lit.
- Shape-factor effect: M_csm,c,Rd / M_el over (ε_csm/ε_y, W_pl/W_el), a 3D surface with a contour.
- M_csm,c,Rd / M_pl against λ (follows the base curve).
- B.18 interpolation line: M_csm,int,Rd against λ_LT between 0.2 and 0.4, with M_csm,c,Rd and M_c,Rd as its ends.
- B.6.3.3 neutral-axis shift diagram: the elastic axis, the plastic axis, the design axis (midway, or by equilibrium when chosen), and ε_csm,t against ε_csm.
- Continuity marker: B.19 meets B.20 at ε_csm/ε_y = 1 (both equal W_el f_y / γ_M0).
- Resultant forces of the stress block (phase 2c, section 4i): the compression and tension forces at the centroids of their parts of the block, the lever arm, and the block's moment beside M_csm,c,Rd, in the 2D drawing and the 3D cut of the Stage. Textbook (Gere eqs. 10-3 and 10-4), computed by the engine.
- 3D beam, illustrative: a deflected shape coloured by strain, with local wrinkling on the compression flange from the live slenderness. The span and load are typed inputs that only draw the shape. No displacement value is calculated or shown. Annex B has no displacement rule; EN 1993-1-4:2025, 9.2 estimates deflections with the secant modulus E_s,ser = (E_s,1 + E_s,2)/2 (Formula 9.1), with E_s,i from Formula 9.2 and the exponent n from Table 9.1 (ferritic 14, austenitic 7, duplex 8); 9.2(9) allows the finite element methods of FprEN 1993-1-14:2025 instead. The tool does not use 9.2 yet, so the drawing is illustrative and carries no displacement value. Using 9.2 would be a code-sourced addition (section 4h).
  **Amendment 2026-11-11 (user request, Section Stage):** the beam of the Stage's 3D cut curves, the top fibres shortening and the bottom fibres lengthening, the cut face turning about the neutral axis: the Stage's 3D cut now draws the member deforming by the engine's strain of the current frame (the strain of the slider frame, `StageFrame.strain`), under ONE rule for every load case: every strain is drawn 10 times larger (`STAGE_MAGNIFICATION` in `lib/stage3d.ts`), the cut face moves by strain x drawn length x 10 (the drawn length is 2 x the larger side of the section, illustrative). The view states the factor and says the length is illustrative; no displacement value is calculated or shown, so the 9.2 deflection method stays unused. 

### B.6.4 Combined bending and axial force (B.21 to B.29)
- Interaction curve, M_N / M against n_csm, for the selected criterion (RHS, I-section major and minor axes, CHS), with the design point inside or outside.
- α_csm against n_csm for RHS: the curve 1.66 / (1 - 1.13 n²) rising to 6 at n_csm = 0.8, with the join marked.
- I-section minor-axis curve with the kink at n_csm = a (B.26 flat, B.27 falling).
- CHS: B.28 (1 - n^1.7) against the linear B.29 rule, with the λ_c,cs = 0.27 switch.
- N-My-Mz interaction surface (3D) for RHS and I-section, with the design point; a contour slice at the current n_csm.
- B.24 plane: the linear criterion drawn as a plane, for λ > 0.60.
- Criterion bars: each criterion's value against 1, with the governing one highlighted.

### Whole-section
- Flow diagram with the formula number on every arrow, and the path taken in this calculation lit (for example B.15 or B.16, B.19 or B.20).
- Summary dashboard: N_csm,t,Rd, N_csm,Rd, M_csm,c,Rd and the criteria, one card each, with the clause.
- Generic input sweep: choose any input, plot any output against it, one engine call per point (the pattern of `run_comparison`).
- Printable report: working, charts and inputs, with the unit conventions stated.
- Qualitative IS 800 comparison sketches stay qualitative (no IS 800 numbers).

## 6. Engine and API additions

| Piece | New |
|---|---|
| `data/` | `bending_parameters.json` (Table B.2) |
| `csm/` | `compression.py`, `bending.py`, `combined.py`, an `applicability.py` for B.1 to B.3 |
| `buckling/` (phase 2b) | `solver.py` (the only import of pyCUFSM), `strip_model.py`; `run_buckling` in `services.py`; `POST /api/v1/buckling`; the `finite_strip` geometry route |
| `services.py` | `run_compression`, `run_bending`, `run_combined`, `run_summary` |
| `api/` | `POST /api/v1/compression`, `/bending`, `/combined`, `/summary`; schemas and mappers |
| `viz/` | one figure function per chart above; Plotly for 2D and surfaces, three.js for members |
| `symbols.json` | every new symbol (N_csm,Rd, f_csm, W_el, W_pl, α, a_w, a_f, a, n_csm, α_csm, M_N,csm,Rd, ε_csm,max, ε_csm,t, λ_LT ...), regenerate the README table |
| `apps/web` | the layout of section 4b: one input dock on the left, one result tab per clause in clause order (Material, Deformation, Tension, Compression, Bending, Combined, Summary), then Explore (replaces Visualise, keeps the live comparison) and Help |

## 7. Tests

- A hand-calculated worked example per formula, with the working in the test, like `tests/test_tension.py`.
- Continuity (the standard's formulas must join):
  - B.15 and B.16 give the same value at ε_csm/ε_y = 1.
  - B.19 and B.20 give W_el f_y / γ_M0 at ε_csm/ε_y = 1.
  - α_csm of B.23 is 1.66 / (1 - 1.13 * 0.64) = 5.997 at n_csm = 0.8, which meets 6 to within 0.1 %.
  - B.26 and B.27 meet at n_csm = a.
  - The B.6 branches meet at λ_p,cs = 0.68 and the B.7 branches at λ_c,cs = 0.30, both at ε_csm/ε_y ≈ 1.00. The coefficients are rounded, so the joins differ by about 0.2 % (plates: 1.0021 and 1.0002; tubes: 1.0008 and 0.9991). Test with a tolerance of 0.5 %, chosen so the rounding passes, not with exact equality.
- Limits: B.20 tends to W_pl f_y / γ_M0 as ε_csm/ε_y grows when E_sh is zero (tested on the pure B.20 function, not through the engine: B.4 rejects f_u = f_y, and the strain ratio is capped at min(Ω, C1 ε_u/ε_y)); B.28 gives M at n = 0 and 0 at n = 1; B.21 and B.25 never exceed M_csm,Rd (the cap).
- Refusals: λ_p,cs > 1.60 and λ_c,cs > 0.60 (the B.5 limits, B.2); λ_LT above 0.4 (B.18 is silent, section 8 item 6); bending with tension, and sections outside B.6.4 (B.3(2)); a missing input.
- Not refusals: the 0.60 switch (B.24 applies above it) and the 0.27 switch (B.29 applies above it). These change the formula, so they are tested as switches.
- Contract test per endpoint (service against API give identical numbers).
- Front end: tests for each new page and visual, mocking WebGL as the Visualise test does.
- The 20 out-of-date front-end tests and `make_fixtures.py` are repaired later, as decided (tests come after the site works). Every new test added from now on must pass, and the Python suite stays green throughout.

## 8. Places where the standard's text needs care

1. B.24 writes N_csm,c,Rd while B.15 and B.16 write N_csm,Rd. B.3 equates N_c,Rd with N_csm,c,Rd, so they are taken as the same quantity. Confirm against the standard.
2. B.25 prints "but M_N,csm,y,Rd < M_csm,y,Rd" (strict) where B.21 prints "<=". Implement as a cap at M_csm,y,Rd; the result is the same.
3. The Annex does not define b, h, t or t_f. From the formulas: for an RHS (B.21, B.22), a_w = (A - 2bt)/A and a_f = (A - 2ht)/A, so b and h are the outer width and height and t is the uniform wall thickness. For an I-section (B.25), a = (A - 2bt_f)/A, so b is the flange width and t_f the flange thickness. Confirm against the section-dimension figure of EN 1993-1-1, and put a labelled sketch beside the fields.
4. B.6.3.3 gives a procedure, not a formula. The outer-fibre tensile strain follows from a linear strain distribution about the neutral axis (ε_csm,t = ε_csm times the distance to the tension fibre over the distance to the compression fibre). That relation is derived, not printed, so the working states it. B.6.3.3(3) lets the design neutral axis come from cross-section equilibrium or, as an approximation, from the midway position; the code gives no procedure for the equilibrium solve, so that route needs a cited source (section 9).
5. B.6.3.1 (1) says "from B.6.3.1 or B.6.3.2" where B.6.3.2 and B.6.3.3 appear meant. Follow the intent: B.6.3.2 for an axis of symmetry, B.6.3.3 otherwise.
6. B.18 is silent for λ_LT above 0.4 and when M_csm,c,Rd does not exceed M_c,Rd. Report "CSM does not apply" or "use the 8.2.4 value" instead of inventing a rule.
7. B.2 requires the member slenderness limits of 8.3.2.1(3) and 8.3.3.1(3). The limits are in the same standard (Table 8.3 gives λ̄0; 8.3.3(3) gives 0.4), so they are checked, but the member slenderness λ̄ itself comes from member design (N_cr), outside Annex B: it is a typed input, and without it the check is reported as "not checked", never assumed (superseded: the first version only stated the requirement).
7a. B.2 cites "8.3.3.1(3)" for lateral-torsional buckling, but the printed clause is 8.3.3(3): "Lateral torsional buckling effects may be ignored and only cross sectional checks apply when the relative slenderness λ̄_LT ≤ 0,4". It is read as a cross-reference slip. The checks, the working and the README name the printed clause and say B.2 cites it as 8.3.3.1(3).
8. B.5.2(2) and (3): σ_cr,cs from reference [9] and k_σ from EN 1993-1-5:2024, 6.4.1 are not in the PDF. They stay inputs.
9. For n_csm ≥ 1, B.21, B.25 and B.27 give a moment capacity of zero or less, and B.28 does the same at n = 1 and above. The moment criterion cannot then be met. Recommended: show "not satisfied" with the reason, never a negative capacity. This is one of the section 9 decisions for you to confirm.
10. B.6.3.3(1) says "as indicated in B.6.3.1", the same slip as item 5. It means B.6.3.2, which holds B.19, B.20 and Table B.2.
11. c for the channel web and the T-section flange follows the I-section sketches of Tables 7.2 and 7.3 by analogy (the PDF draws neither). Reviewed 2026-11-30 against the page images: Table 7.3 does draw a rolled channel flange (c from the fillet toe, b − t_w − r, as built); Table 7.2 draws no channel web, but its α_c note uses n_w = 1 for channels, the one web of an I-section, so c_w = h − 2t_f − 2r stands; the T-section flange meets the stem as an I flange meets its web, so (b − t_w − 2r)/2 stands. Welded channels and T-sections are by analogy. The T-section stem is drawn nowhere, so its c is a typed input (open: docs/csm-review-items.md).
12. Angles: 8.2.2(5) gives b̄ = h only (the longer leg), so one plate is checked; Table 7.4 also refers to Table 7.3 for outstands.
13. B.5 slenderness depends on the stress pattern (k_σ, or σ_cr,cs), so a section has one λ_p,cs and ε_csm in compression and another in bending about each axis. Annex B does not say this in words; it follows from B.8, B.9 and EN 1993-1-5. The tool keeps separate typed k_σ for compression and for bending.

## 9. Decisions needed from you

**Decided 2026-11-29 (custom-section detection):**

- Detection is automatic: the type and the symmetry of a custom section come from the nodes and links and are used without
  asking. The UI shows "Detected: ..." with a "Wrong? Edit" dialog where the user overrides the section type and the
  symmetry. The backend takes the override as `section_type` and `symmetric_about_axis` and says in the notes, the
  trace (`sym_axis [your choice]`) and the response (`symmetry_source`, `section_type_matches`) when it differs from the
  drawing. A typed choice always wins.
- Line model (as `sections/properties.py`): straight chains of one thickness through a node with only two links are one
  plate; the node-degree pattern and the directions give the shape; all plates must be parallel to y or z (rotated or
  inclined drawings, Z-sections, lips and separate pieces are `shape: null` with the reason). Unequal flanges or
  thicknesses keep the shape and change the symmetry. Tolerance: a thousandth of the larger side for positions, the same
  fraction of the larger thickness.
- Symmetry about y-y (horizontal) and z-z (vertical) is a mirror test of the plates with their thicknesses. An equal-leg
  angle is symmetric about its 45° axis only (`symmetric_about_diagonal`); B.6.3.3 treats angles as not symmetric.
- A shape that is not one of the B.2 shapes is noted, not refused: the section type the user chose is used for Table B.2,
  and B.6.3.2 or B.6.3.3 follows the drawn symmetry.
- The website example (unequal-flange I-section about its major axis) now goes through B.6.3.3 and the engine asks for the
  typed neutral-axis inputs; the web form still has to offer them.
- Every value is geometry, "not a rule of EN 1993-1-4"; trace steps `sym_axis`, `shape_ok`, `h/b`, `legs_eq` have the
  source kind "derived".

**Decided 2026-11-29 (B.6.3.3 readings, built in the engine):**

- Positions are typed from the extreme tension fibre toward the extreme compression fibre: h_b (depth along the
  bending direction), z_el, z_pl (midway only). Then d_t = z, d_c = h_b − z, and the same numbers hold for sagging and
  hogging; the Stage's `hogging` flag only turns the drawn section over (the outline's low edge is the tension fibre).
- ε_csm,t = ε_csm d_t / d_c (derived; the trace says "derived", naming the linear strain assumption of B.6.3.3(3)).
  ε_csm,max = max(ε_csm, ε_csm,t). If ε_csm,max/ε_y ≤ 1 nothing is recalculated; above 1 the design axis is found and
  ε_csm,max taken again from it (B.19 or B.20 then follows the new ratio, so it can fall below 1).
- Equilibrium route: ∫σ dA = 0 on the section outline (`csm/equilibrium.equilibrium_axis`, Gere and Timoshenko 10.7,
  Formula (10-28)), the extreme compression fibre at ε_csm (the B.5.1 value), σ from the B.4 curve. It needs an outline
  (a template or a custom section) and a typed depth that agrees with it within 0.5 %. Angles: not built, because the axes
  are the tilted principal axes u-v and the outline is not rotated to them; the midway method works for angles.
- `symmetric_about_axis` (BendingInput, BendingForm, BendingRequest) overrides the type table: None keeps it, False sends
  any shape (for example an I-section with unequal flanges) through B.6.3.3, True through B.6.3.2. Detecting it from the
  geometry is `sections/detect.py` (section 4, phase 3b).

**Decided 2026-11-28:**

**Decided 2026-11-29 (B.6.4.1 readings, built in the engine):**

- The condition λ_p,cs <= 0.60 is read on the cross-section slenderness of the section in compression (the B.5 result behind N_csm,Rd), because B.6.4.1 names n_csm and N_csm,Rd and no bending slenderness. It decides between B.21 to B.23 and B.24 for both axes. The trace and a note say so.
- N_csm,c,Rd of B.24 is N_csm,Rd (section 8 item 1); M_csm,y,Rd and M_csm,z,Rd are the design bending resistances (`design_resistance`, so B.18 and B.6.3.3 carry through). y-y is parallel to the outer width b, z-z to the outer depth h.
- b, h, t come from the RHS template, else from the custom-section detection, else typed (`rhs_b`, `rhs_h`, `rhs_t`); a typed value wins and a note says so.
- N_Ed is a positive compression force; a tension is refused (NotApplicableError). M_y,Ed and M_z,Ed are magnitudes. A bending axis's inputs are asked for only where its moment is not zero. Both moments zero: only n_csm <= 1 is checked, with a note that pure compression is B.6.2.
- n_csm >= 1 under B.21 to B.23: "not satisfied", no criterion value, no moment capacity shown. B.24 needs no such rule (it is linear). n_csm exactly 1 with a moment: not satisfied.
- The response carries interaction-curve points (M_N/M against n_csm for each axis, α_csm against n_csm, the B.23 contour at the actual n_csm) for the website charts of section 5.
- Component runs share one trace; the symbols of the second and third are tagged ("[compression]", "[bending y-y]", "[bending z-z]").

**Decided 2026-11-29 (B.6.4.2 readings, built in the engine):**

- Same readings as B.6.4.1 for λ_p,cs <= 0.60 (read on the section in compression) and N_csm,c,Rd = N_csm,Rd. y-y is the major axis and z-z the minor axis (Table B.2).
- B.25 prints "<" where B.21 prints "<=": implemented as a cap at M_csm,y,Rd, the same result; the trace says so (section 8 item 2).
- b and t_f of a = (A - 2 b t_f) / A (capped at 0.5) are the flange width and thickness (section 8 item 3), from the I template, else from a drawn I with equal flanges of one thickness, else typed (`i_b`, `i_t_f`; a typed value wins and a note says so). For unequal flanges, or flanges of different thickness, the standard's a assumes equal flanges and does not say which flange: the tool refuses with that reason until b and t_f are typed. It never picks one.
- B.26 (n_csm <= a) and B.27 (n_csm > a); the boundary n_csm = a belongs to B.26. n_csm >= 1 is "not satisfied" with the reason for every axis (B.27 gives zero capacity at n_csm = 1).
- B.23 for an I-section: alpha_csm,y = 2 and alpha_csm,z = 5 n_csm but not below 1 (B.6.4.2(2)); the result carries `alpha` (y) and `alpha_z`. For the rectangular hollow section both are the same alpha_csm. B.24 is as in B.6.4.1.
- The response has `a` (null for an RHS), `alpha_csm_z`, and for an I-section `h` is null and `t` holds t_f. Interaction curves: y_curve is B.25, z_curve is B.26/B.27 (the parabola), alpha_curve is alpha_csm,z, the contour uses both exponents.

**Decided 2026-11-29 (B.6.4.3 readings, built in the engine):**

- λ_c,cs is the tube slenderness of B.5.2 (B.10, B.11) of the section in compression, the B.5 result behind N_csm,Rd; N_csm,c,Rd of B.29 is N_csm,Rd. The boundary λ_c,cs = 0.27 belongs to B.28 (the standard writes "<= 0,27"). The trace and a note say so.
- M_csm,c,Rd is the design bending resistance of the tube (B.18 carries through). A CHS bends alike about every axis: one `bending` input, no axis; `bending_y` and `bending_z` are refused for a CHS.
- The standard names one moment M_Ed. A tube has no preferred axis, so the request takes `m_ed`, or `m_y_ed` and `m_z_ed` whose resultant sqrt(M_y,Ed^2 + M_z,Ed^2) is used (a DERIVED trace step: not printed in Annex B, from the rotational symmetry of the tube; a note and the README say so). Both forms at once are an InvalidSectionError. For the other sections `m_y_ed` and `m_z_ed` stay required.
- B.28 at n_csm >= 1 gives zero or negative capacity: "not satisfied" with the reason, no capacity shown (as B.6.4.1). B.29 is linear and just evaluated; if it fails with n_csm >= 1 the reason says the axial force alone reaches N_csm,Rd. M_Ed = 0 gives the axial-only check.
- A CHS needs no b, h or t, so the response has them null (`b`, `t` now nullable) and adds `m_ed` (the one used), `m_n_rd` (M_N,csm,Rd of B.28) and `bending`. Interaction curves: `chs_b28` (1 - n^1.7) and `chs_b29` (1 - n) against n_csm, for the CHS chart.

**Decided 2026-11-29 (B.1 to B.3 readings, built in the backend):**

- The scope checks have three statuses: satisfied, not satisfied, not checked. "Not checked" is where a value has not been given (member type, λ̄, λ_LT, section type), a status and not a refusal. A custom drawing that is none of the six shapes, or whose detected shape differs from the chosen section type, is "not satisfied": outside B.2, with the reason. The resistance is still calculated from what was typed; the scope says it is outside Annex B.
- Cross-section slenderness is checked against the B.5 limit for every load case that gives a geometry (1.60 plates, 0.60 tubes); a case beyond it is "not applicable" and its scope check "not satisfied". Tension needs only the area, so its slenderness is "not checked".
- Member limits: λ̄0 is Table 8.3 by member type, axis (major or minor; "any" where the table prints one row) and the steel family of the material; λ̄ ≤ λ̄0 is satisfied (equality included, as 8.3.2.1(3) writes "≤"). One check per axis. Lateral-torsional buckling: λ̄_LT ≤ 0.4 (8.3.3(3), cited by B.2 as 8.3.3.1(3), section 8 item 7a), for each bending case and each axis with a moment in the combined case.
- B.3(1): the summary names N_t,Rd = N_csm,t,Rd (B.1), N_c,Rd = N_csm,c,Rd (B.2), M_c,Rd = M_csm,c,Rd (B.3). Where B.18 applies (0.2 < λ_LT ≤ 0.4) a second row names M_csm,int,Rd, the design resistance of B.6.3.1(2). B.3(2): the combined case gives the B.6.4 criterion as the verdict (the Annex B criterion alone). B.3(3): a note when the enhanced strengths are used; Annex B does not say how to check they came from 5.1.2.3.
- A load case is computed, not applicable, waiting for inputs, or invalid; none stops the others. "Waiting" comes from a `MissingInputError` (a kind of `InvalidSectionError`, so the other endpoints still answer 422 with the same `error_type`).
- The decision path (`core/decision.py`, `DecisionStep(question, answer, clause, source)`) is built inside each engine module from the branch it took (tension strain limit, B.5.1 stocky or slender, B.15/B.16, B.19/B.20, B.6.3.2/B.6.3.3 with the fibre that governs, λ_LT ≤ 0.2 or B.18, B.21 to B.29). A combined result joins the compression, bending and B.6.4 paths with the stage in front of each question. For a custom section the symmetry step also says whether the drawing or the user decided.

- B.6.4 may show "satisfied / not satisfied", labelled as the Annex B criterion alone. This is the
  one exception to "numbers only", and the README says so. N_Ed, M_y,Ed and M_z,Ed are typed inputs.
- When n_csm ≥ 1, show "not satisfied" with the reason (the axial force alone reaches N_csm,Rd).
  Never show a negative or zero moment capacity as a result.
- Build order: the engine, API and tests for every remaining clause first (phases 3, 4, 5, 6, then
  2b, the finite strip). The website pages come after.
- Workflow: done in one session on the branch `annex-b-complete`, one commit per phase once its
  tests pass.
- The finite-strip rows below are taken as recommended unless the spike shows otherwise.

| Decision | Recommendation |
|---|---|
| B.6.4 is a pass/fail criterion (≤ 1) and needs the design actions N_Ed and M_Ed. You removed the pass/fail verdict and utilisation on 2026-10-06, and the README says "no pass/fail verdict, no force check". | Allow it for B.6.4 only. The criterion is defined inside Annex B; the loads are typed inputs. Show the criterion value and "satisfied / not satisfied" labelled as the Annex B criterion alone, and say in the README that this is the one exception. |
| Section dimensions (b, h, t, t_f) and W_el, W_pl | Plain inputs with a labelled sketch, no section presets, as today. |
| λ_LT drives the bending route (B.6.3.1(1)), and M_c,Rd is needed only for B.18 | λ_LT is an input on every bending check. M_c,Rd is an input, shown only when λ_LT is in the 0.2 to 0.4 range. |
| B.6.3.3 neutral-axis inputs | Take the elastic and plastic axis positions and the extreme-fibre distances as inputs. B.6.3.3(3) itself allows the design neutral axis "based on cross-section equilibrium" and gives the midway position between the elastic and plastic axes as the permitted approximation. Offer both as a choice the user selects; the axis positions may still be typed in. The code gives no procedure for the equilibrium solve, so the method comes from a cited source: Gere and Timoshenko, Mechanics of Materials, 2nd ed., CBS Publishers, Chapter 10 "Inelastic Bending", section 10.7: Formula (10-28), ∫σ b dε = 0 over the section, and for a T-section equations (f), (g) and (h) on p. 538, with σ taken from the B.4 bilinear material (Figure B.1). The working names this source (section 4h). |
| Ω (7.4.3.5(3)) | The NOTE gives 15 unless the National Annex gives a different value. Question for you: should the app now offer Ω as "15 (EN 1993-1-4:2025, 7.4.3.5 NOTE), or your National Annex value"? Until you decide, Ω stays an empty input and the Load example value keeps its own label. |
| n_csm ≥ 1 (B.21, B.25, B.27 and B.28 give a moment capacity of zero or less) | Show "not satisfied" with the reason, never a negative capacity. This is the one row you confirm before phase 4. |
| Where the printed Annex lives in the repo | Keep a short transcription (this section 2) in the plan and the clause numbers in the code; do not commit the PDF. |
| Finite strip (phase 2b): a route or a Use button | A route under "Slenderness from", so the value follows the dimensions as they change. A copied value would go stale when t changes. Choosing the route is the user's click, so nothing enters a calculation unasked. |
| Finite strip: the section model | Plate centrelines with sharp corners. Root radii, welds, r_o and the c of 8.2.2(5) are left out, and the working says so. Corner strips for r_o can come later if wanted. |
| Finite strip: the reference stress in bending | 1 N/mm² at the extreme compression fibre of the real section. Then σ_cr,cs is compared with f_y at the same fibre as W_el f_y in B.19 and B.20. |
| Finite strip: which minimum is σ_cr,cs | The first minimum of the unconstrained curve, when its mode is local. Otherwise no value, with the reason: no rule is invented for a curve without a local minimum. Look at this again after the spike shows how pyCUFSM classifies outstands. |
| Finite strip: mesh and half-wavelength range | Fixed numerical settings (six strips per plate, 80 log-spaced half-wavelengths), shown in the working. They are not inputs: they are settings of the method, not engineering values, and the tests show the answer does not depend on them. |

## 10. Definition of done for each clause

- [ ] engine function with a CalcTrace and LaTeX for every step
- [ ] hand-calculated test, continuity test, limit tests, refusal tests
- [ ] schema, route, mapper, regenerated OpenAPI and TypeScript types
- [ ] contract test (service against API)
- [ ] website page with inputs, working, charts and the visualisations listed above
- [ ] symbol entries in `symbols.json`, README table regenerated, test_symbols passes
- [ ] Help module text and, where useful, a sketch
- [ ] README coverage row marked done

Ticked per phase in the phase hand-offs above; phase 1 (B.6.2) did every item except the remaining charts of section 5.
