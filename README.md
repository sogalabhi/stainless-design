# stainless-csm

Continuous Strength Method (EN 1993-1-4:2025, Annex B) for stainless steel: a calculation engine,
a web API and a website that shows every step of the working, for beginners and experts alike.

Internal units are always **N, mm, N/mm²**. Conversion to kN happens only when a number is shown.

## What is implemented

### Annex B formulas (the core scope)

| Clause | Content | Status |
|---|---|---|
| B.1, B.2 | Use of the annex, scope: I-sections, channels, T-sections, angles, RHS and CHS that satisfy the B.5 slenderness limits and the member limits of 8.3.2.1(3) and 8.3.3.1(3) | done 2026-11-29 (backend; website not yet): `POST /api/v1/summary` returns one check each for the section type (the six shapes; a custom drawing that is none of them, or disagrees with the chosen type, is "outside B.2" with the reason), the cross-section slenderness of each load case against the B.5 limit (1.60 plates, 0.60 tubes), lateral-torsional buckling (λ_LT ≤ 0.4) and flexural buckling per axis (λ̄ ≤ λ̄0 of **Table 8.3**, from `data/member_slenderness.json`, by member type, axis and steel family). Each check is *satisfied*, *not satisfied* or *not checked* (a status, not a refusal) with the reason and clause. The member type (Table 8.3) and λ̄ for each axis (member design, N_cr) are typed, no default; without them the check says "not checked: give λ̄ (member design, 8.3.2.1)". **B.2 cites "8.3.3.1(3)" but the printed clause is 8.3.3(3)**; the checks name the printed clause and say so |
| B.3 | General: CSM resistances replace 8.2 resistances; cold-formed f_ya, f_ua may be used | done 2026-11-29 (backend; website not yet): `POST /api/v1/summary` runs every load case whose inputs are complete (tension, compression, bending about each axis, combined) and names each result as B.3(1) does: N_t,Rd = N_csm,t,Rd (B.1), N_c,Rd = N_csm,c,Rd (B.2), M_c,Rd = M_csm,c,Rd (B.3), and the B.6.4 criterion in place of EN 1993-1-1:2022, 8.2.9 (B.3(2)). A case is *computed*, *not applicable* (with the reason), *waiting for inputs* (which ones) or *invalid* (the message); none stops the others. f_ya and f_ua are either typed as custom enhanced values, or computed from 5.1.2.3 (Tables 5.3 and 5.4: press braked sections, cold-formed RHS and CHS) by giving the product, t, r (or r = 2 t as an explicit choice), n_c, A, b, h or d and the elongation after fracture, with the working at the head of every calculation (`material.cold_formed` on any route); the table parameters are data in `data/cold_formed_strength.json`. The summary notes B.3(3) either way, and says which |
| decision path | not a clause: the "which rule applies?" map (docs/ui-redesign-plan.md, 2a) | done 2026-11-29 (backend): every result of tension, compression, bending and combined carries `decision_path`, a list of plain questions with the answer, clause and source (for example "Is the beam braced against twisting? λ_LT = 0.3" → "Partly: 0.2 < λ_LT ≤ 0.4, so the gain is reduced" → B.6.3.1(2), B.18), built by the engine from the branch it took and never re-derived by a front end. The summary carries them per case |
| B.4 | Material model: Formulas B.4, B.5, Table B.1, Figure B.1 | done |
| B.5.1 | Base curves, Formulas B.6 (flat plates) and B.7 (circular hollow sections), with the Ω cap | done |
| B.5.2 | Slenderness, Formulas B.8 to B.11 | done, conservative route (most slender plate); plates, circular hollow sections, or a numerical σ_cr,cs |
| 8.2.2(5) | Section templates: the six shapes of B.2 from typed dimensions, with the flat width c of each plate (Tables 7.2 to 7.4) | done (phase 1b): c is derived where the PDF prints or draws it; the T-section stem c is typed |
| geometry | Section properties (A, centroid, I, W_el, W_pl, plastic axes, shear centre) from the typed dimensions | done (phase 1c): reference values only, geometry and not a rule of EN 1993-1-4; used only when you click Use |
| B.6.1 | Tension, Formulas B.12 to B.14 (resistance only; no force check) | done |
| B.6.2 | Compression, Formulas B.15 to B.17 (resistance only; no force check) | done |
| B.6.3.1(1), B.6.3.2 | Bending about an axis of symmetry, Formulas B.19 and B.20, Table B.2 (resistance only; no moment check) | done (phase 2): I-section (major, minor), rectangular and circular hollow sections, channel (major), T-section (minor); λ_LT up to 0.2 |
| B.6.3.1(2), 8.2.4 | Interpolation, Formula B.18, for 0.2 < λ_LT ≤ 0.4, with M_c,Rd of 8.2.4 | done: a typed M_c,Rd wins; left out, it is computed for a section template (7.5 classification with Tables 7.2 to 7.4, 8.2.2(5) effective widths for Class 4, Formula 8.8 with W_pl, W_el or W_eff; γ_M0 and f_y as in the run) and the working says `M_c,Rd [8.2.4, computed]`, with the class. The code is in `src/stainless_csm/normal_method/` (the comparison study uses the same rules). The six templates: I, channel, T, angle (Class 3 at best; Class 4 not iterated), RHS, CHS (Class 4 refused, 8.2.2(6) and Table 7.4 point to EN 1993-1-6). A section given as plates, a critical stress or drawn nodes has no plates to classify: M_c,Rd stays a typed input and the message says why. Class 4 uses k_σ(ψ) from the SCI Design Manual Tables 5.3 and 5.4, because EN 1993-1-5 is not available (flagged in the working). If M_csm,c,Rd is not greater than M_c,Rd the tool says there is no CSM resistance (use 8.2.4). λ_LT above 0.4 is refused (B.6.3.1 does not apply; use 8.2.4) |
| B.6.3.3 | Bending about an axis that is not one of symmetry (channel minor, T-section major, angles) | done 2026-11-29 (backend; website fields not yet): ε_csm,t from a linear strain distribution, ε_csm,max, then B.19 or B.20 with W_el for the fibre that yields first. Typed inputs: depth along the bending direction, elastic neutral axis, plastic neutral axis (midway method only) and the design-axis method (midway, or equilibrium after Gere and Timoshenko, 10.7; the equilibrium route is not built for angles). B.18 applies on top |
| B.6.4.1 | Combined bending and axial compression, rectangular hollow sections, Formulae B.21 to B.24 (B.21 or B.22 for one axis, B.23 for biaxial bending, B.24 for λ_p,cs above 0.60) | done 2026-11-29 (backend; website not yet): `POST /api/v1/combined` runs B.5 and B.6.2 in compression and B.5 and B.6.3 about each axis with a moment, then the criterion. N_Ed (compression only), M_y,Ed and M_z,Ed are typed; n_csm of 1 or more is "not satisfied" with the reason. b, h and t come from the template, the detected custom section, or typed values. **B.6.4 is the one place where a verdict (satisfied or not satisfied) is shown, and it is the Annex B criterion alone, not member buckling (8.3).** The response also carries the points of the interaction curves |
| B.6.4.2 | Combined loading, I-sections: B.25 (major axis), B.26 and B.27 (minor axis), B.23 with α_csm,y = 2 and α_csm,z = 5 n_csm (not below 1), B.24 for λ_p,cs above 0.60 | done 2026-11-29 (backend; website not yet): the same `POST /api/v1/combined` with `section_type` "I-section". The flange width b and thickness t_f of a = (A − 2 b t_f) / A come from the template, or a drawn I with equal flanges, or are typed (`i_b`, `i_t_f`); for unequal flanges the tool asks you to type them, because the standard does not say which flange. B.25 is applied as a cap at M_csm,y,Rd (the standard prints "<"); n_csm of 1 or more (where B.27 gives zero) is "not satisfied" with the reason. Same verdict label: the Annex B criterion alone |
| B.6.4.3 | Combined loading, circular hollow sections: B.28 (λ_c,cs up to 0.27, the boundary included) and B.29 (above it) | done 2026-11-29 (backend; website not yet): the same `POST /api/v1/combined` with `section_type` "circular hollow section". λ_c,cs is the tube slenderness of B.5.2 of the section in compression (the B.5 result behind N_csm,Rd, which is also N_csm,c,Rd), and M_csm,c,Rd is the design bending resistance of the tube (B.18 carries through), the same about every axis. Give the single moment `m_ed`, or `m_y_ed` and `m_z_ed`, whose resultant √(M_y,Ed² + M_z,Ed²) is used as M_Ed: **this resultant is not printed in Annex B**; it follows from the rotational symmetry of the tube, and the working says so. Both forms at once are refused. n_csm of 1 or more under B.28 is "not satisfied" with the reason; B.29 is linear. The response carries the B.28 curve and the B.29 line. **The whole of B.6.4 is now built.** Channels, T-sections and angles are outside B.6.4 (EN 1993-1-1, 8.2.9) |
| 7.4.3.5 | CSM strain limits for plastic zone analysis, Formulae 7.7–7.12 and Table 9.1 | done (backend; no website fields yet). The cap is min(Ω, C₁ε_u/ε_y) on both routes; ε_Ed, σ, V_Ed, V_pl,Rd, F_d, F_Rk and γ_M1 are typed from the user's analysis. ε_Ed is typed, or L_b,cs and the maximum strain of each element are typed and the program averages them as 7.4.3.5(4), (5) state (L_b,cs itself is outside the standard's text). With `analysis_method` M4 or M5 a warning says when your E is not 191 000 N/mm² (7.4.3.3(4), 7.4.3.4(3)); E is never replaced |
| 9.1, 9.2 | Serviceability: the secant modulus for deflections, Formulae 9.1 and 9.2 with n from Table 9.1; the visual distortion limit of 9.1(3) | done (backend; no website fields yet): `POST /api/v1/deflection` takes σ_1,Ed,ser and σ_2,Ed,ser (typed magnitudes) and returns E_s,1, E_s,2, E_s,ser and E_s,ser/E. An optional deflection computed with E is scaled by E / E_s,ser (derived: 9.2(4) prints no deflection formula). With σ_com,Ed,ser and the section (σ_cr,cs by B.9 or B.11, or typed) it checks σ_com,Ed,ser ≤ σ_cr,cs; σ_cr,dist is typed. The effective moment of inertia (9.2(2)) and [13] are not built |

### Inputs from outside Annex B (never assumed)

Anything that Annex B uses but does not define is an input. Every one starts **empty** on the
website and none is suggested. Nothing is pre-filled; a complete worked example is loaded only when the user clicks Load example, and every example value shows its source. The engine has no defaults (each is a required
argument). The working shows such a value as "input", never as a clause.

| Input | Used in |
|---|---|
| E | B.4 (ε_y), B.9, B.11 |
| ν (Poisson's ratio), unless σ_cr,cs is entered | B.9, B.11 |
| γ_M0 | B.12, B.15, B.16, B.19, B.20 |
| Ω (defined in 7.4.3.5(3); the NOTE gives 15 unless the National Annex gives another value; still typed, never pre-filled) | B.6, B.7 |
| k_σ of each plate role (web, flange, stem, leg) | B.9 |
| Section dimensions h, b, t_w, t_f, t, r (rolled) or s (welded), d, and for a T-section the stem width c_stem | 8.2.2(5), B.9, B.11 |
| Outer corner radius r_o of a rectangular hollow section, root radius r of an angle (0 is sharp) | the section properties and the drawing only; never c |
| Plate widths b̄ and thicknesses t, when the plates are entered one by one | B.9 |
| σ_cr,cs and the section family, optionally (a numerical value) | B.8 |
| Axis of bending (major or minor; none for a circular hollow section) | Table B.2, which is in the PDF, so α is looked up and never typed |
| W_el and W_pl about the axis of bending (the Use buttons may copy them from the geometry window, only on a click). A typed value always wins; left out, the bending request takes them from the section properties of the template or the drawn section (W_el of the fibre that yields first, the smaller modulus; the same for hogging) and the working says so. Not for angles | B.19, B.20 |
| σ_1,Ed,ser, σ_2,Ed,ser, σ_com,Ed,ser, σ_cr,dist, the deflection computed with E (serviceability) | 9.1(3), 9.2 |
| L_b,cs and the element strains of the plastic zone analysis; the analysis method M4, M5 or other | 7.4.3.3(4), 7.4.3.4(3), 7.4.3.5(4), (5) |
| λ_LT | B.6.3.1 (the gate: up to 0.2 B.19 and B.20, 0.2 to 0.4 B.18, above 0.4 not applicable) |
| M_c,Rd | 8.2.4 (outside Annex B; needed only for 0.2 < λ_LT ≤ 0.4, B.18). Typed, it wins; left out, it is computed from the section template by 7.5, 8.2.2(5) and Formula 8.8 |
| Member type (Table 8.3), and λ̄ about each axis from member design | B.2: λ̄ ≤ λ̄0 (8.3.2.1(3)); optional, "not checked" without them |
| k_σ of each plate role for **bending** about the chosen axis (or a typed σ_cr,cs for bending), separate from the compression ones | B.9 for the section in bending |
| Area A | B.12, B.15, B.16, B.21, B.22 (a_w, a_f) |
| N_Ed (compression), M_y,Ed, M_z,Ed | B.21 to B.24 (outside Annex B: the design actions) |
| b, h, t of a rectangular hollow section, when neither a template nor a drawing gives them | B.21, B.22 |
| b and t_f of an I-section, when neither a template nor an equal-flange drawing gives them (always for unequal flanges) | B.25 to B.27 (a) |
| "Section has holes" (tension only; B.6.2 has no holes clause) | B.12 |
| f_y, f_u and the family (or f_ya, f_ua when cold-formed, B.3(3), typed or computed from 5.1.2.3) | B.4 |
| For f_ya, f_ua computed from 5.1.2.3: the product, t, the elongation after fracture, and A, r (or r = 2 t), n_c, b, h or d as the product needs | B.3(3), Tables 5.3, 5.4 |

Table 8.3 (λ̄0, the member limits that B.2 refers to) is a second lookup from the same standard, in
`data/member_slenderness.json`. Apart from it, the only lookup that is not an Annex B formula is the grade library (Table 5.1, with corrosion
classes from Table A.3). It exists because grade, f_y and f_u are linked fields: picking a grade
fills f_y, f_u and the family, f_y and f_u stay editable, and a combination that matches no grade is
simply "Custom".

There are no section presets (no RHS or I-section shortcuts) and no force check or "classic"
comparison, because those need rules from outside Annex B. The one exception to "numbers only" is
B.6.4: its criterion is defined inside Annex B, so the tool shows its value and "satisfied / not
satisfied", labelled as the Annex B criterion alone.

Also added, none of it affecting results:

- **Input checks and guard rails:** f_u > f_y, C₂ε_u > ε_y, 0 <= ν < 0.5, a section too slender for
  the CSM, a section with holes in tension. Nothing fails silently.
- **Presentation:** a calculation trace for every step (clause, formula, numbers, result, LaTeX),
  charts, the symbol glossary, the web API and the website.

### Deliberately not implemented

Section classification (7.5), effective widths (8.2.2), member buckling (8.3), lateral-torsional
buckling, connections, fatigue, fire. The engine does not check anything outside Annex B.

## Symbols

One line per symbol, in the order they appear. The same glossary is served by `GET /api/v1/symbols`
and shown on each website page under "Symbols used on this page". Longer explanations can be added
later in a separate module. The source is `src/stainless_csm/data/symbols.json`; this table is
generated from it (`python -m stainless_csm.symbols`) and a test keeps the two in step.

<!-- symbols:start -->
**Material and the CSM model (B.4)**

| Symbol | Meaning | Unit | Clause |
|---|---|---|---|
| f_y | Yield strength: The 0.2 % proof strength: the stress where the steel starts to yield; an input. | N/mm² | input |
| f_u | Ultimate tensile strength: The highest stress the steel reaches before it fails; an input. | N/mm² | input |
| f_ya, f_ua | Average strengths of cold-formed sections: Yield and ultimate strength raised by cold-forming; may replace f_y and f_u (B.3(3)); typed or computed (5.1.2.3). | N/mm² | B.3(3) |

**Cold-formed sections (5.1.2.3)**

| Symbol | Meaning | Unit | Clause |
|---|---|---|---|
| ε_p0.2 | Strain at the 0,2 % proof strength: 0,002 + f_y / E: the total strain at the proof strength, the start of the enhancement curve. | - | 5.1.2.3, Table 5.3 |
| ε_fr | Elongation after fracture: Elongation after fracture of the product standard; typed. It caps the ultimate strain ε_u. | - | input |
| ε_u,cf | Ultimate strain of the enhancement: ε_u = 1 − f_y/f_u (ferritic 0,6 times that), but not more than the elongation ε_fr (Table 5.3). | - | 5.1.2.3, Table 5.3 |
| n_p | Strain hardening exponent of the enhancement: ln(f_y/f_u) / ln(ε_p0,2/ε_u): the exponent of the power law of Table 5.3. | - | 5.1.2.3, Table 5.3 |
| ε_c | Forming strain in the corners: t / (2 (2 r + t)): the strain induced in the corner regions of a press braked section or RHS. | - | 5.1.2.3, Table 5.3 |
| ε_f | Forming strain in the flat faces of an RHS: t/900 + π t / (2 (b + h − 2 t)): the strain induced in the flat portions of a cold-formed RHS. | - | 5.1.2.3, Table 5.3 |
| ε_CHS | Forming strain in a circular hollow section: t / (2 (d − t)): the strain induced in the wall of a cold-formed circular hollow section. | - | 5.1.2.3, Table 5.3 |
| f_yc | Enhanced yield strength of the corners: 0,85 f_y (ε_c/ε_p0,2 + 1)^n_p, limited to f_y ≤ f_yc ≤ f_u (Table 5.3). | N/mm² | 5.1.2.3, Table 5.3 |
| f_yf | Yield strength of the flat portions: f_y for a press braked section; 0,85 f_y (ε_f/ε_p0,2 + 1)^n_p, limited to f_y and f_u, for an RHS. | N/mm² | 5.1.2.3, Table 5.3 |
| f_yCHS | Enhanced yield strength of a circular hollow section: 0,85 f_y (ε_CHS/ε_p0,2 + 1)^n_p, limited to f_y ≤ f_yCHS ≤ f_u (Table 5.3). | N/mm² | 5.1.2.3, Table 5.3 |
| n_c | Number of corners: Number of 90 degree corners in the section; typed for a press braked section (4 for an RHS). | - | 5.1.2.3, Table 5.3 |
| A_c | Corner area: n_c π (t/4)(2 r + t) (+ 4 n_c t² for an RHS): the total cross-sectional area of the corners (Table 5.3). | mm² | 5.1.2.3, Table 5.3 |
| r | Internal bend radius: Internal radius of the corners of a press braked section or RHS; typed, or r = 2 t where it is not known (Table 5.3). | mm | 5.1.2.3, Table 5.3 |
| f_ya | Average yield strength: Weighted average of the corner and flat yield strengths of the cold-formed section (Table 5.3). | N/mm² | 5.1.2.3, Table 5.3 |
| f_ua | Average tensile strength: f_ya / (0,2 + 185 f_ya/E) (ferritic 0,46 and 145): tensile strength of the cold-formed section (Table 5.4). | N/mm² | 5.1.2.3, Table 5.4 |

**Material and the CSM model (B.4)**

| Symbol | Meaning | Unit | Clause |
|---|---|---|---|
| E | Modulus of elasticity: Stiffness of the elastic range, the slope of the first line; an input. | N/mm² | input |
| ν | Poisson's ratio: Ratio of lateral to axial strain in the elastic range; an input. | - | input |
| ε_y | Yield strain: Elastic strain at the yield strength, f_y / E. | - | B.4 |
| ε_u | Ultimate strain: Strain at the ultimate strength, estimated from f_y / f_u (Formula B.5). | - | B.4 |
| E_sh | Strain hardening modulus: Slope of the second line of the bilinear model: rise over run from (ε_y, f_y) to (C₂ε_u, f_u). | N/mm² | B.4 |
| C₁ | CSM coefficient C1: Sets the ductility cap C₁ε_u (Table B.1). | - | B.4 |
| C₂ | CSM coefficient C2: Sets where the hardening line ends, C₂ε_u (Table B.1). | - | B.4 |
| C₃ | CSM coefficient C3: Scales the ultimate strain ε_u; lower for the less ductile ferritic steels (Table B.1). | - | B.4 |
| C₁ε_u | Ductility cap: The largest strain the method lets you use. | - | B.4 |
| C₂ε_u | End of the bilinear curve: Strain where the stress reaches f_u: an anchor point for the straight line, not the fracture strain. | - | B.4 |
| σ(C₁ε_u) | Stress at the ductility cap: Stress on the hardening line at C₁ε_u. | N/mm² | B.4 |
| E_sh/E | Hardening ratio: Hardening slope as a fraction of the elastic slope. | - | B.4 |
| C₁ε_u/ε_y | Ductility cap ratio: The ductility cap as a multiple of the yield strain; compared with 15 in Formula B.14. | - | B.4 |

**Slenderness and the base curve (B.5)**

| Symbol | Meaning | Unit | Clause |
|---|---|---|---|
| σ_cr,p | Plate buckling stress: Elastic critical buckling stress of one plate element (Formula B.9). | N/mm² | B.5.2 |
| σ_cr,cs | Section buckling stress: Elastic critical local buckling stress of the full cross-section; here the most slender plate. | N/mm² | B.5.2 |
| σ_cr,c | Tube buckling stress: Elastic critical local buckling stress of a circular hollow section (Formula B.11). | N/mm² | B.5.2 |
| λ_p | Plate slenderness: Relative slenderness of one plate, the square root of f_y / σ_cr,p. | - | B.5.2 |
| λ_p,cs | Cross-section slenderness (plates): Relative slenderness of a section of flat plates: the square root of f_y / σ_cr,cs (Formula B.8). | - | B.5.2 |
| λ_c,cs | Cross-section slenderness (tube): Relative slenderness of a circular hollow section: the square root of f_y / σ_cr,c (Formula B.10). | - | B.5.2 |
| λ_cs | Cross-section slenderness: The slenderness used on the base curve: λ_p,cs for plates or λ_c,cs for tubes. | - | B.5.1 |
| k_σ | Plate buckling factor: How easily a plate buckles; an input for each plate, and a separate input for bending. | - | input |
| ε_csm | CSM strain limit: The limiting compressive strain the cross-section can reach before local buckling. | - | B.5.1 |
| ε_csm/ε_y | Strain limit ratio: The CSM strain limit as a multiple of the yield strain; above 1 the section can strain-harden. | - | B.5.1 |
| (ε_csm/ε_y) base curve | Base curve value: The value read from the base curve (B.6 or B.7) before the cap is applied. | - | B.5.1 |
| min(Ω, C₁ε_u/ε_y) | Strain cap: The cap on the stocky branch: the smaller of Ω and the material ductility cap. | - | B.5.1 |
| Ω | Plastic deformation parameter: Limit on the permitted plastic strain (7.4.3.5(3)); 15 unless the National Annex differs. An input. | - | 7.4.3.5 |

**Section dimensions**

| Symbol | Meaning | Unit | Clause |
|---|---|---|---|
| b̄ | Flat plate width: Width of the flat part of a plate element; an input. | mm | input |
| t | Thickness: Thickness of a plate or wall; an input. | mm | input |
| d | Outer diameter: Outer diameter of a circular hollow section; an input. | mm | input |
| c_w | Web flat width: Flat width of the web, an internal plate, from the section dimensions as 8.2.2(5) and Tables 7.2 to 7.4 draw it. | mm | 8.2.2(5) |
| c_f | Flange flat width: Flat width of the flange outstand (or the flange of a rectangular hollow section), derived from the section dimensions per 8.2.2(5). | mm | 8.2.2(5) |
| c_stem | Stem flat width: Flat width of the T-section stem outstand: an input, because no table in the standard draws it. | mm | input |

**Area and partial factor (B.6)**

| Symbol | Meaning | Unit | Clause |
|---|---|---|---|
| A | Cross-sectional area: Gross area of the cross-section; an input. | mm² | input |
| γ_M0 | Partial factor: Safety factor on cross-section resistance; an input. | - | input |

**Tension (B.6.1)**

| Symbol | Meaning | Unit | Clause |
|---|---|---|---|
| ε_csm,t/ε_y | Tensile strain limit ratio: The smaller of 15 and C₁ε_u/ε_y (Formula B.14). | - | B.6.1 |
| ε_csm,t | Tensile strain limit: Maximum attainable CSM tensile strain. | - | B.6.1 |
| 15ε_y | Fixed strain cap: The fixed limit of 15 times the yield strain written into Formula B.14. | - | B.6.1 |
| f_csm,t | CSM tensile design stress: Stress on the hardening line at ε_csm,t (Formula B.13). | N/mm² | B.6.1 |
| N_csm,t,Rd | CSM tension resistance: Design value of the CSM resistance to tension axial force (Formula B.12). | N | B.6.1 |

**Compression (B.6.2)**

| Symbol | Meaning | Unit | Clause |
|---|---|---|---|
| ε_csm/ε_y vs 1 | Branch test: Compares ε_csm/ε_y with 1.0 to pick the formula: B.15 or B.16 in compression, B.19 or B.20 in bending. | - | B.6.2, B.6.3.2 |
| f_csm | CSM compressive design stress: Stress on the hardening line at ε_csm (Formula B.17); used only when ε_csm/ε_y is at least 1.0. | N/mm² | B.6.2 |
| N_csm,Rd | CSM compression resistance: Design value of the CSM resistance of the cross-section to compression axial force (Formulas B.15 and B.16). | N | B.6.2 |

**Section dimensions**

| Symbol | Meaning | Unit | Clause |
|---|---|---|---|
| r_o | RHS outer corner radius: Outer corner radius of a rectangular hollow section; an input, 0 for sharp corners. | mm | input |

**Section properties (from geometry)**

| Symbol | Meaning | Unit | Clause |
|---|---|---|---|
| y_c | Centroid, horizontal: Horizontal position of the centroid from the lower left corner of the bounding box. | mm | geometry, not a rule of EN 1993-1-4 |
| z_c | Centroid, vertical: Vertical position of the centroid from the lower left corner of the bounding box. | mm | geometry, not a rule of EN 1993-1-4 |
| e_top | Centroid to the top fibre: Distance from the centroid to the extreme fibre at the top. | mm | geometry, not a rule of EN 1993-1-4 |
| e_bottom | Centroid to the bottom fibre: Distance from the centroid to the extreme fibre at the bottom. | mm | geometry, not a rule of EN 1993-1-4 |
| e_left | Centroid to the left fibre: Distance from the centroid to the extreme fibre on the left. | mm | geometry, not a rule of EN 1993-1-4 |
| e_right | Centroid to the right fibre: Distance from the centroid to the extreme fibre on the right. | mm | geometry, not a rule of EN 1993-1-4 |
| I_y | Second moment of area about y-y: Second moment of area about the horizontal axis through the centroid (the major axis of most sections). | mm⁴ | geometry, not a rule of EN 1993-1-4 |
| I_z | Second moment of area about z-z: Second moment of area about the vertical axis through the centroid (the minor axis of most sections). | mm⁴ | geometry, not a rule of EN 1993-1-4 |
| I_yz | Product of inertia: Product of inertia about the centroid; zero when a symmetry axis exists, and shown for angles. | mm⁴ | geometry, not a rule of EN 1993-1-4 |
| W_el,y | Elastic section modulus about y-y: Second moment I_y divided by the distance to the extreme fibre; the smaller of the two sides is the one listed. | mm³ | geometry, not a rule of EN 1993-1-4 |
| W_el,z | Elastic section modulus about z-z: Second moment I_z divided by the distance to the extreme fibre; the smaller of the two sides is the one listed. | mm³ | geometry, not a rule of EN 1993-1-4 |
| z_pl,y | Plastic neutral axis for y-y: Height of the line parallel to y that cuts the area into two equal halves, from the lowest point. | mm | geometry, not a rule of EN 1993-1-4 |
| y_pl,z | Plastic neutral axis for z-z: Distance from the leftmost point to the line parallel to z that cuts the area into two equal halves. | mm | geometry, not a rule of EN 1993-1-4 |
| W_pl,y | Plastic section modulus about y-y: First moment of the area about the plastic neutral axis for y-y: the bending resistance per unit yield stress when fully yielded. | mm³ | geometry, not a rule of EN 1993-1-4 |
| W_pl,z | Plastic section modulus about z-z: First moment of the area about the plastic neutral axis for z-z: the bending resistance per unit yield stress when fully yielded. | mm³ | geometry, not a rule of EN 1993-1-4 |
| y_s | Shear centre, horizontal: Horizontal position of the shear centre from the lower left corner; a thin-walled approximation. | mm | geometry, not a rule of EN 1993-1-4 |
| z_s | Shear centre, vertical: Vertical position of the shear centre from the lower left corner; a thin-walled approximation. | mm | geometry, not a rule of EN 1993-1-4 |
| θ_u | Major principal axis angle: Angle of the major principal axis u of an angle section from the y axis, counter-clockwise with z up. | ° | geometry, not a rule of EN 1993-1-4 |
| I_u | Second moment about the major axis: Largest second moment of area of an angle, about the major principal axis u. | mm⁴ | geometry, not a rule of EN 1993-1-4 |
| I_v | Second moment about the minor axis: Smallest second moment of area of an angle, about the minor principal axis v. | mm⁴ | geometry, not a rule of EN 1993-1-4 |

**Bending (B.6.3)**

| Symbol | Meaning | Unit | Clause |
|---|---|---|---|
| W_el | Elastic section modulus: Section modulus up to first yield, about the axis of bending; typed, or from the section properties. | mm³ | input |
| W_pl | Plastic section modulus: Section modulus of the fully plastic section, about the axis of bending; typed, or from the section properties. | mm³ | input |
| λ_LT | Relative slenderness for lateral-torsional buckling: How much lateral-torsional buckling limits the beam; decides whether B.6.3 applies; an input. | - | B.6.3.1 |
| α | CSM bending parameter: The exponent in Formula B.20 that sets how fast the plastic reserve is reached; read from Table B.2. | - | B.6.3.2, Table B.2 |
| M_el | Elastic moment: W_el f_y / γ_M0, the moment at first yield; a reference line, equal to Formula B.19 at ε_csm/ε_y = 1.0. | N mm | B.6.3.2, 8.2.4(1) |
| M_pl | Plastic moment: W_pl f_y / γ_M0, the factor in front of the bracket of Formula B.20; a reference line. | N mm | B.6.3.2, 8.2.4(1) |
| M_csm,c,Rd | CSM bending resistance: Design value of the CSM bending moment resistance of the cross-section about an axis of symmetry. | N mm | B.6.3.2 |
| M_c,Rd | Bending resistance of the cross-section (8.2.4): The ordinary design bending resistance of 8.2.4; B.3(1) allows M_csm,c,Rd in its place; typed, or computed for B.18. | N mm | 8.2.4, Formula (8.8); B.3(1), Formula B.3 |

**Bending resistance of 8.2.4 (for B.18)**

| Symbol | Meaning | Unit | Clause |
|---|---|---|---|
| ε | Material parameter: The factor sqrt(235 / f_y) that scales every width-to-thickness limit of Tables 7.2 to 7.4. | - | 5.1.5(3), Formula (5.2) |
| class | Cross-section class: The class (1 to 4) of a part or of the whole section, from c/t against the limits of Tables 7.2 to 7.4. | - | 7.5(1) |
| k_σ(ψ) | Buckling factor of the effective width: The plate buckling factor for the stress ratio ψ of a compressed part, from the SCI Design Manual tables. | - | 8.2.2(5), SCI Design Manual Tables 5.3 and 5.4 |
| ρ_p | Plate reduction factor: The reduction factor of a compressed plate, Formulae 8.1 to 8.4, applied to its width. | - | 8.2.2(5), Formulae (8.1) to (8.4) |
| A_eff | Effective area: The gross area less the ineffective strips of the compressed plates (8.2.2). | mm² | 8.2.2(2) |
| W_eff | Effective elastic modulus: The elastic modulus of the effective section, for the weaker bending sense; used for a Class 4 section. | mm³ | 8.2.2(2), 8.2.4(1) |

**Bending (B.6.3)**

| Symbol | Meaning | Unit | Clause |
|---|---|---|---|
| M_csm,int,Rd | Interpolated CSM bending resistance: Design CSM bending resistance for 0.2 < λ_LT ≤ 0.4, between M_csm,c,Rd and M_c,Rd. | N mm | B.6.3.1(2), Formula B.18 |
| h_b | Depth along the bending direction: Distance between the extreme tension fibre and the extreme compression fibre; an input. | mm | B.6.3.3(3), input |
| z_el | Elastic neutral axis position: Distance from the extreme tension fibre to the elastic neutral axis (through the centroid); an input. | mm | B.6.3.3(3), input |
| z_pl | Plastic neutral axis position: Distance from the extreme tension fibre to the plastic neutral axis (equal areas); an input for the midway method. | mm | B.6.3.3(3), input |
| z_d | Design neutral axis position: Distance from the extreme tension fibre to the design neutral axis, midway between z_el and z_pl or from equilibrium. | mm | B.6.3.3(3) |
| d_c (outer fibre) | Distance to the compression fibre: Distance from the neutral axis to the extreme compression fibre, h_b minus the axis position. | mm | B.6.3.3(3) |
| d_t (outer fibre) | Distance to the tension fibre: Distance from the neutral axis to the extreme tension fibre, equal to the axis position z. | mm | B.6.3.3(3) |
| ε_csm,t (outer fibre) | Outer-fibre tensile strain (bending): Strain at the extreme tension fibre from the linear strain distribution about the neutral axis, as a multiple of ε_y. | - | B.6.3.3(3) |
| ε_csm,max | Maximum design strain: The larger of ε_csm and the outer-fibre tensile strain, as a multiple of ε_y; B.19 and B.20 use it. | - | B.6.3.3(2) |
| ε_csm,max vs ε_y | Is the design axis recalculated: Compares ε_csm,max with ε_y: only above it is the design neutral axis recalculated. | - | B.6.3.3(3) |
| sym_axis | Symmetric about the axis of bending (drawing): 1 if the drawn section is its own mirror image in the axis of bending, 0 if not; geometry of your nodes and links. | - | B.6.3.3, geometry |
| shape_ok | Detected shape is the section type chosen: 1 if the shape read from your nodes and links is the section type you chose, 0 if not; your choice is used. | - | B.2, geometry |
| h/b | Aspect ratio of the section: Overall height over overall width of the drawn section, for the rows of Table B.2 that depend on it; geometry. | - | B.6.3.2(1), Table B.2, geometry |
| legs_eq | Equal legs of the angle: 1 if both legs of the drawn angle have the same length and thickness, 0 if not; geometry of your nodes and links. | - | B.6.3.2(1), Table B.2, geometry |

**Stress block forces (textbook)**

| Symbol | Meaning | Unit | Clause |
|---|---|---|---|
| F_c | Compression force of the stress block: The resultant of the compressive stress over the section, ∫σ dA on the compression side. | N | Gere eq. (10-3) |
| F_t | Tension force of the stress block: The resultant of the tensile stress over the section, a magnitude; equal to F_c in pure bending. | N | Gere eq. (10-3) |
| d_c | Distance of F_c from the neutral axis: Where the compression force acts: ∫σ y dA over the compression side divided by F_c. | mm | Gere eq. (10-8) |
| d_t | Distance of F_t from the neutral axis: Where the tension force acts, measured from the neutral axis as a distance. | mm | Gere eq. (10-8) |
| M_block | Moment of the drawn stress block: ∫σ y dA over the section: the moment the drawn stress block carries, equal to F_c times the lever arm z_c + z_t. | N mm | Gere eq. (10-4) |

**Combined loading (B.6.4)**

| Symbol | Meaning | Unit | Clause |
|---|---|---|---|
| N_Ed | Design axial compression force: The design compression force on the section; an input, a positive number. | N | B.6.4.1, input |
| M_y,Ed | Design bending moment about y-y: The design bending moment about the y-y axis; an input, the magnitude (zero or more). | N mm | B.6.4.1, input |
| M_z,Ed | Design bending moment about z-z: The design bending moment about the z-z axis; an input, the magnitude (zero or more). | N mm | B.6.4.1, input |
| n_csm | Axial force ratio: The design axial force over the CSM compression resistance, N_Ed / N_csm,Rd. | - | B.6.4.1(1) |
| a_w | Web area share: The share of the area not in the two flanges, (A − 2 b t) / A, capped at 0.5; for bending about y-y. | - | B.6.4.1(1) |
| a_f | Flange area share: The share of the area not in the two sides, (A − 2 h t) / A, capped at 0.5; for bending about z-z. | - | B.6.4.1(1) |
| M_N,csm,y,Rd | Moment resistance about y-y with axial force: The CSM bending resistance about y-y reduced for the axial force (Formula B.21), never above M_csm,y,Rd. | N mm | B.6.4.1(1), Formula B.21 |
| M_N,csm,z,Rd | Moment resistance about z-z with axial force: The CSM bending resistance about z-z reduced for the axial force (Formula B.22), never above M_csm,z,Rd. | N mm | B.6.4.1(1), Formula B.22 |
| α_csm | Exponent of the biaxial criterion: The exponent of B.23 (the same for both axes): 1.66 / (1 − 1.13 n_csm²) up to n_csm = 0.8, then 6. | - | B.6.4.1(2), Formula B.23 |
| λ_p,cs vs 0.60 | Which criterion applies: Compares λ_p,cs with 0.60: up to it B.21 to B.23 apply, above it B.24. | - | B.6.4.1(1) to (3) |
| criterion (axial) | Axial check, no moment: With both moments zero only the axial force is compared with N_csm,Rd (n_csm up to 1). | - | B.6.2 |
| criterion (n_csm ≥ 1) | Axial force reaches the resistance: n_csm is 1 or more, so B.21 to B.23 leave no moment capacity: not satisfied. | - | B.6.4.1(1) |
| criterion (B.21) | Criterion B.21: M_y,Ed over M_N,csm,y,Rd; satisfied when it does not exceed 1. | - | B.6.4.1(1), Formula B.21 |
| criterion (B.22) | Criterion B.22: M_z,Ed over M_N,csm,z,Rd; satisfied when it does not exceed 1. | - | B.6.4.1(1), Formula B.22 |
| criterion (B.23) | Criterion B.23: The sum of the two moment ratios, each to the power α_csm; satisfied when it does not exceed 1. | - | B.6.4.1(2), Formula B.23 |
| criterion (B.24) | Criterion B.24: The linear sum of the axial and moment ratios for λ_p,cs above 0.60; satisfied when it does not exceed 1. | - | B.6.4.1(3), Formula B.24 |
| a | Area share outside the flanges (I-section): The share of the area not in the two flanges, (A − 2 b t_f) / A, capped at 0.5; for both bending axes of an I-section. | - | B.6.4.2(1) |
| α_csm,y | Exponent of the major-axis term (I-section): The exponent of the y-y term of B.23 for an I-section: 2. | - | B.6.4.2(2), Formula B.23 |
| α_csm,z | Exponent of the minor-axis term (I-section): The exponent of the z-z term of B.23 for an I-section: 5 n_csm, but not below 1. | - | B.6.4.2(2), Formula B.23 |
| criterion (B.25) | Criterion B.25: M_y,Ed over M_N,csm,y,Rd (major axis, I-section); satisfied when it does not exceed 1. | - | B.6.4.2(1), Formula B.25 |
| criterion (B.26) | Criterion B.26: M_z,Ed over M_N,csm,z,Rd = M_csm,z,Rd (minor axis, I-section, n_csm up to a); satisfied when it does not exceed 1. | - | B.6.4.2(1), Formula B.26 |
| criterion (B.27) | Criterion B.27: M_z,Ed over M_N,csm,z,Rd (minor axis, I-section, n_csm above a); satisfied when it does not exceed 1. | - | B.6.4.2(1), Formula B.27 |
| M_Ed | Design bending moment of a circular hollow section: The design bending moment of a tube; an input, the magnitude (zero or more), or the resultant of M_y,Ed and M_z,Ed. | N mm | B.6.4.3, input |
| λ_c,cs vs 0.27 | Which criterion applies to a tube: Whether λ_c,cs of the section in compression is up to 0.27 (B.28) or above it (B.29). | - | B.6.4.3(1) and (2) |
| M_N,csm,Rd | Moment resistance of a tube with axial force: The CSM bending resistance of a circular hollow section reduced by the axial force, M_csm,c,Rd (1 − n_csm^1.7). | N mm | B.6.4.3(1), Formula B.28 |
| criterion (B.28) | Criterion B.28: M_Ed over M_N,csm,Rd for a circular hollow section with λ_c,cs up to 0.27; satisfied when it does not exceed 1. | - | B.6.4.3(1), Formula B.28 |
| criterion (B.29) | Criterion B.29: The linear sum of the axial and moment ratios of a circular hollow section with λ_c,cs above 0.27; satisfied when it does not exceed 1. | - | B.6.4.3(2), Formula B.29 |

**Scope and summary (B.1 to B.3)**

| Symbol | Meaning | Unit | Clause |
|---|---|---|---|
| N_t,Rd | Design tension resistance (8.2): The tension resistance of the cross-section in 8.2; B.3(1) allows N_csm,t,Rd in its place. | N | B.3(1), Formula B.1 |
| N_c,Rd | Design compression resistance (8.2): The compression resistance of the cross-section in 8.2; B.3(1) allows N_csm,c,Rd in its place. | N | B.3(1), Formula B.2 |
| λ̄ | Relative member slenderness: How slender the member is against flexural buckling about one axis; from member design (N_cr), an input. | - | 8.3.2.1(3), input |
| λ̄0 | Limit slenderness (Table 8.3): The member slenderness up to which flexural buckling may be ignored; Table 8.3, by member type, axis and steel family. | - | 8.3.2.1(3), Table 8.3 |
| member type | Member type (Table 8.3): The kind of member (hot rolled I-section, cold-formed RHS, ...) that sets λ̄0 in Table 8.3; an input. | - | 8.3.2.1(3), Table 8.3, input |
| λ_p,cs vs 1.60 | Plate slenderness against the B.5 limit: The check that a section of flat plates is slender enough for B.5.1 to apply (B.2); working step. | - | B.2(1), B.5.1 |
| λ_c,cs vs 0.60 | Tube slenderness against the B.5 limit: The check that a circular hollow section is slender enough for B.5.1 to apply (B.2); working step. | - | B.2(1), B.5.1 |
| λ_LT vs 0.4 | Lateral-torsional slenderness against 0.4: The check that lateral-torsional buckling may be ignored (B.2); working step. | - | 8.3.3(3), cited in B.2 as 8.3.3.1(3) |
| λ̄ vs λ̄0 | Member slenderness against Table 8.3: The check that flexural buckling may be ignored about one axis (B.2); working step. | - | 8.3.2.1(3), Table 8.3 |

**Plastic zone strain limits (7.4.3.5)**

| Symbol | Meaning | Unit | Clause |
|---|---|---|---|
| λ_p,cs,max | Upper slenderness limit of the plastic zone route: The largest cross-section slenderness λ_p,cs the plastic zone strain limits accept: 1.0. | - | 7.4.3.5 |
| n | Strain hardening exponent: Exponent of the two-stage Ramberg–Osgood curve: 14 ferritic, 7 austenitic, 8 duplex (Table 9.1). | - | 7.4.3.5 |
| σ | Maximum compressive stress: The largest compressive stress in your analysis, in N/mm²; an input, used by Formula (7.9) only. | N/mm² | 7.4.3.5 |
| ε_Ed/ε_csm | Strain check: Design strain over the CSM strain limit (7.8); satisfied when it is 1.0 or less. | - | 7.4.3.5 |
| ρ | Shear reduction parameter: Shear ratio term (2V_Ed/V_pl,Rd − 1)²; zero at half the plastic shear resistance, 1 at the full one. | - | 7.4.3.5 |
| ρ_csm | Strain limit reduction for shear: Bending–shear factor on the CSM strain limit (7.11); 1.0 when V_Ed is at most half V_pl,Rd. | - | 7.4.3.5 |
| ε_Ed/(ρ_csm ε_csm) | Bending–shear strain check: Design strain over the shear-reduced CSM strain limit (7.10); satisfied when it is 1.0 or less. | - | 7.4.3.5 |
| F_Rd | Design resistance of the structure: The characteristic resistance F_Rk divided by the partial factor γ_M1; the value F_d is checked against. | as F_d | 7.4.3.5 |
| F_d/F_Rd | Resistance check: Design action F_d over the design resistance F_Rd (7.7); satisfied when it is 1.0 or less. | - | 7.4.3.5 |
| L_b,cs | Local buckling half-wavelength: Elastic critical local buckling half-wavelength of the member; an input, for averaging ε_Ed. | mm | 7.4.3.5 |
| ε_Ed | Design strain: Maximum compressive strain at the design load, here averaged over L_b,cs from your element strains. | - | 7.4.3.5 |

**Serviceability (9.1, 9.2)**

| Symbol | Meaning | Unit | Clause |
|---|---|---|---|
| σ_1,Ed,ser | Tension flange stress at serviceability: Stress in the tension flange under the serviceability load; an input, typed as a magnitude. | N/mm² | 9.2 |
| σ_2,Ed,ser | Compression flange stress at serviceability: Stress in the compression flange under the serviceability load; an input, typed as a magnitude. | N/mm² | 9.2 |
| E_s,1 | Secant modulus, tension flange: Secant modulus for the stress σ_1 in the tension flange, Formula (9.2). | N/mm² | 9.2 |
| E_s,2 | Secant modulus, compression flange: Secant modulus for the stress σ_2 in the compression flange, Formula (9.2). | N/mm² | 9.2 |
| E_s,ser | Secant modulus for deflections: Mean of E_s,1 and E_s,2, the modulus 9.2(4) uses in place of E for deflections (Formula 9.1). | N/mm² | 9.2 |
| E_s,ser/E | Secant modulus ratio: How much of E is left in the secant modulus: the factor by which the deflection grows. | - | 9.2 |
| δ_Es | Deflection with the secant modulus: Your deflection computed with E, multiplied by E / E_s,ser; derived, not printed in the standard. | mm | 9.2 |
| σ_com,Ed,ser | Compressive stress at serviceability: The compressive stress in the cross-section under the serviceability load; an input. | N/mm² | 9.1(3) |
| σ_com,Ed,ser/σ_cr,cs | Visual distortion check, local buckling: Serviceability compressive stress over σ_cr,cs; the limit of 9.1(3) holds at 1.0 or less. | - | 9.1(3) |
| σ_com,Ed,ser/σ_cr,dist | Visual distortion check, distortional buckling: Serviceability compressive stress over σ_cr,dist; the limit of 9.1(3) holds at 1.0 or less. | - | 9.1(3) |
| σ_cr,dist | Distortional buckling stress: Elastic critical distortional buckling stress of the full cross-section; an input, for 9.1(3). | N/mm² | 9.1(3) |
<!-- symbols:end -->

## Layout

```
src/stainless_csm/
  core/            enums, errors, calculation trace (CalcStep, with LaTeX), LaTeX helper, units
  config/          E, ν, γM0, Ω and the fixed cap of 15 in B.14 (kept separate on purpose)
  data/            Table 5.1 and Table B.1 as JSON, and the repository that loads them
  materials/       Grade (Table 5.1) and Material (what the steel is)
  material_models/ stress-strain models: CSM bilinear (B.4) and the classic elastic-plastic one
  csm/             Annex B: slenderness (B.5.2), base curve (B.5.1), tension (B.6.1), compression (B.6.2),
                   bending (B.6.3.2, Table B.2 from data/bending_parameters.json)
  sections/        section templates (8.2.2(5)): six shapes from typed dimensions, the plates and c for B.5;
                   properties.py: A, centroid, I, W_el, W_pl, plastic axes, shear centre (reference values)
  services.py      use cases shared by every front end (no UI imports), incl. the thickness sweep
  formatting.py    number and text formatting (no UI imports)
  viz/             strain axis and Plotly figures (no UI imports)
  api/             FastAPI service: schemas, mappers, routes, OpenAPI export
  ui/              PySide6 desktop app (paused, see below)
apps/web/          React + TypeScript website, talks to the API only
tests/             engine, API, contract and desktop tests
```

Arrows point inward: `core` imports nothing, the engine never imports a UI, and the front ends
only call `services` or the API.

## Run the website

```
.venv/bin/pip install -e ".[web]"
cd apps/web && npm install && npm run build      # once, builds apps/web/dist
.venv/bin/stainless-csm-api                       # http://127.0.0.1:8100 (API and built site)
```

Start everything (API and the dev site with hot reload) in one line, from the repository root. Open the URL Vite prints (usually http://localhost:5173); Ctrl+C stops both:
```
bash -c 'trap "kill 0" EXIT; .venv/bin/stainless-csm-api & cd apps/web && npm run dev'
```

The website has one **input dock** on the left and the results on the right. Every input lives in
the dock, in groups (**Material**, **Section**, **Deformation capacity (B.5)**, **Bending (B.6.3)**; one open at a time),
so no two pages can hold different values of A or γM0. Each group header counts the fields still to
enter. Everything starts empty. The **section type** is
chosen once, in the Section group; it also decides whether B.5 asks for a tube (diameter and
thickness) or for section dimensions.

**The "?" help.** Every input in the dock and in the Section geometry window has a "?" button beside
its label (named "What is <label>?"). A click opens a short panel under the field, a second click or
Esc closes it, and only one is open at a time. The panel has four parts: what the input is, why it is
needed (the clauses and formulas that use it), where to get it, and a source tag, "In EN 1993-1-4
(clause)" or "Outside EN 1993-1-4: you provide it". It never suggests a value of its own. The text is
in `src/stainless_csm/data/input_help.json`, served by `GET /api/v1/input-help`; if that request fails
the buttons are hidden and the fields work as before.

**How a section is entered.** The Section group asks for the section type, then (I-section, channel,
T-section) whether it is rolled (root radius r) or welded (weld leg s), then shows a **Section
geometry** button with a small thumbnail of the shape, and the dimension fields: h, b, t_w, t_f for
the I-section and channel (the T-section adds c_stem), h, b, t for the angle (h the longer leg) and
the rectangular hollow section, d and t for the circular hollow section. All are typed, in mm, and
start empty. Two more radii are asked for, only for the section properties and the drawing: the outer
corner radius r_o of a rectangular hollow section and the root radius r of an angle (0 means sharp).
They never change c (8.2.2(5) fixes c = h − 3t and b̄ = h), so B.5 and B.6.2 do not wait for them.

**The Section geometry window** (the button in the dock; Esc or Close shuts it, and it fills the
screen on a phone) holds the large drawing, the layers to show on it, the same dimension fields as the
dock (one state, not a copy) and the section properties. The drawing redraws on every keystroke: a
dashed schematic (symbols only, "not to scale until every dimension is given") until all the
dimensions are in, then a solid drawing to scale with your numbers on the dimension lines, the axes,
fillets or weld triangles (and the corner radii), and a tinted band on each plate where its flat
width c is measured. The value of c shown on a band always comes from the engine (the latest B.5
result): the browser never computes it. A shape that cannot exist (for example 2t_f not less than h)
shows a message naming the dimensions and the drawing stays a schematic. Focusing a field lights its
dimension line, hovering a line lights its field, and clicking a line focuses the field. The **Show**
checkboxes switch the layers: dimensions, flat widths c, the y-y and z-z axes, fillets and welds
(on at first), and the centroid (circle with a cross), the plastic neutral axis (dashed line), the
shear centre (small square) and, for an angle, the principal axes u and v (off at first), each with a
legend entry. The choice is remembered in the browser.

**Section properties** are the second half of that window: A, the centroid, the second moments I_y and
I_z (and I_yz, I_u, I_v for an angle), W_el,y and W_el,z (both sides when they differ, the smaller one
marked), the plastic neutral axes and W_pl,y, W_pl,z, the extreme-fibre distances and the shear
centre. The engine computes them from your dimensions (`sections/properties.py`, `POST
/api/v1/section-properties`): the outline becomes a polygon, fillets and corner radii are arcs of many
segments and welds are triangles, Green's theorem gives A, the centroid and I, and the plastic axis is
found by bisection. The shear centre is a **thin-walled approximation**, labelled so (I, RHS and CHS at
the centroid; T and angle where the leg centrelines meet; the channel by e = 3b'²t_f / (6b't_f + h't_w)
from the web centreline). There is no I_t or I_w: Annex B does not use them. The browser only draws
and shows what the engine returns. These are **reference values**, labelled "computed from your
dimensions: geometry, not a rule of EN 1993-1-4": nothing enters a calculation unless you click
**Use** beside a value, which copies it into its input field (today only A has a field). After Use the
field says "copied from geometry"; if the A you typed differs from the geometry A by more than 0.5 %,
a note under the field gives the geometry value. Nothing is copied without a click, and A, W_el and
W_pl remain typed inputs as far as Annex B is concerned.

**Custom sections** (nodes and links) are read by `sections/detect.py` (`detect_custom_section`, in
`POST /api/v1/section-properties/custom` as `detected`, and in the bending and compression responses
as `detected_section`). Detection is automatic and is geometry, labelled "not a rule of EN 1993-1-4".
A web drawn as two links is one plate. The pattern of the plates gives an I-section, channel,
T-section, angle (equal or unequal legs) or rectangular hollow section; anything else (rotated or
inclined plates, a Z-section, lips, separate pieces) is `shape: null` with the reason, and Annex B
scope (B.2) is noted, not refused. Unequal flanges or thicknesses keep the shape and change the
symmetry: every plate is mirrored in the centroidal axis y-y and z-z and compared with the drawing
(`symmetric_about_y`, `symmetric_about_z`; an equal-leg angle is symmetric about its 45° axis only,
`symmetric_about_diagonal`, and B.6.3.3 treats angles as not symmetric). The bending check uses the
detected symmetry for the chosen axis when `symmetric_about_axis` is not given (so the unequal-flange
I-section about its major axis goes through B.6.3.3 and asks for its typed neutral-axis inputs), and
the detected h/b and equal or unequal legs for Table B.2. A typed `symmetric_about_axis` or
`section_type` always wins; the response says so (`symmetry_used`, `symmetry_source`,
`section_type_matches`, the notes and the trace steps `sym_axis`, `shape_ok`, `h/b`, `legs_eq`). Each
link also gets a plate role (internal, outstand, free). Tolerance: a thousandth of the larger side.

The Deformation group then asks for **Slenderness from**: "Section dimensions (8.2.2(5))" (the
default once a type is picked, a choice of route and not a value), "Flat plates entered one by one" or
"A typed critical stress" (a tube has "Diameter and thickness" or the typed stress). With section
dimensions it lists the plates of the shape, internal or outstand, with the c rule as text and one
empty k_σ field each. The engine derives c as 8.2.2(5) and Tables 7.2 to 7.4 draw it: I-section web
h − 2t_f − 2r and flange outstand (b − t_w − 2r)/2 (s in place of r when welded); channel web as the
I-section web (by analogy: Table 7.2 draws no channel, but its α_c note gives n_w = 1 for channels) and
flange b − t_w − r (Table 7.3 draws the rolled channel; welded by analogy); T-section flange as the
I-section flange (by analogy) and a typed stem c; angle b̄ = h; rectangular hollow section h − 3t and
b − 3t. Each c is a step of the working that names its source. A, W_el, W_pl and k_σ stay typed.

The result tabs are **Stage** (first, selected at the start), **Material (B.4)**, **Deformation (B.5)**, **Tension (B.6.1)**,
**Compression (B.6.2)**, **Bending (B.6.3)**, **Explore** and **Help**. Each tab carries a status icon (done, waiting for inputs, not applicable, arrives in a later phase, needs attention).
**Stage** is one screen for the three resistances: a Tension / Compression / Bending switch, the resistance
in large type with one plain sentence and a bar against `A f_y / γ_M0` (or `M_el` and `M_pl`), the section
drawn to scale beside its strain and stress diagrams on one depth axis, a slider from zero strain to the
section's limit (it steps through the frames the engine returns, with a "Load it" button), a 3D cut with
press and pull arrows on the cut face and the member shortening, lengthening or curving (every strain
drawn ten times larger, stated on the view; the drawn length is illustrative), three linked cards (how
far can it strain, what stress is that, what does it resist) with the engine's figures and working, and
in compression a thickness what-if that walks the engine's section-comparison sweep. The inputs stay in
the dock. A tab that is waiting lists what it needs as links ("Waiting for: A; γM0"); a link opens that field
in the dock. On a phone the dock becomes an **Inputs** button that slides a drawer out. "Graph view"
switches between a schematic (not to scale, like Figure B.1) and a true-scale view. "Show working"
lists each calculation step as a typeset equation, and "Symbols used on this page" explains every
symbol in one line.

**Compression (B.6.2)** has no inputs of its own: it uses the section type and B.5 inputs, and the area A
and γM0 of the Section group. It shows ε_csm/ε_y, f_csm (or "B.17 not used" when the ratio is below 1.0),
N_csm,Rd in kN, which formula applied (B.15 below 1.0, B.16 from 1.0) and why, a chart of the resistance
against slenderness (N_csm,Rd / (A f_y / γM0), the B.15 and B.16 branches, the cap and your section) and
the compression point on the material curve. Beyond the B.5 slenderness limit the tab is "not
applicable" and shows no resistance.

**Bending (B.6.3)** has its own Bending group in the dock: the axis of bending, W_el and W_pl about it, λ_LT and
one k_σ per plate for the bending stress pattern (a web in pure bending is held back less than one in uniform
compression, so these are separate from the compression k_σ; the engine runs B.5 again for the section in
bending). The Section geometry window gets Use buttons for W_el and W_pl of the chosen axis (y-y for the major
axis, z-z for the minor one), copied only on a click. The tab shows ε_csm/ε_y, α, M_csm,c,Rd in kN m, which
formula applied (B.19 below 1.0, B.20 from 1.0) and why, Table B.2 with the row used lit, a chart of M_csm,c,Rd
against ε_csm/ε_y with W_el f_y / γ_M0 and W_pl f_y / γ_M0 as reference lines and your section as a dot, and an
illustration of strain and stress across the depth at ε_csm. λ_LT above 0.4 is refused ("B.6.3.1 does not apply;
use 8.2.4"); the shapes that need B.6.3.3 show "arrives in phase 3". The engine and API already do B.18 (0.2 to 0.4, with M_c,Rd as an input); the tab has no M_c,Rd field yet; for a section template the engine now computes it by 8.2.4 (`m_c_rd_source` in the response), and for any other section it shows "Please give M_c,Rd" in that range, which is
a case not built yet and not a refusal of the standard.

**Explore** shows stocky against slender live. It uses the same dock inputs as the other tabs and
redraws as you type. A slider multiplies every thickness (t_w, t_f and t; h, b, r, s, d, c_stem and k_σ stay as entered, and c is derived again at each point), and each
position is a full B.5 calculation on the B.4 material, run by the engine, not re-derived in the
browser. It shows:

- a 3D view (three.js, loaded only when the tab opens) with your section, the section where the cap
  just holds, the one where the strain limit has fallen to yield, the thinnest section the method
  accepts, and the slider section, side by side. A section template is drawn assembled from the
  dimensions you typed (web and flanges in place, extruded; fillets and weld triangles are left out)
  and only the plate the engine reports as governing wrinkles. A tube is drawn from its diameter, and
  plates entered one by one are drawn as separate slabs because Annex B gives them no layout;
- the base curve and the material curve, each with those sections and the slider marked, and the
  flat-yield curve for contrast;
- a strain and stress picture across the depth of a bent section, with the CSM stress against the
  flat-yield stress (an illustration; the moment of the Bending tab comes from B.19 or B.20).

The wave size in 3D is only a picture of "more slender, more buckling": the CSM does not calculate a
buckled shape. A typed σ_cr,cs has no thickness to change, so that mode shows a message instead.

The Help tab also has a **Buckling and bending** topic: overall buckling, local buckling and plastic
bending, a moment-rotation sketch of the IS 800 classes against the continuous CSM, and a table of
mild steel (IS 800) against this tool.

The API port is 8100 (8000 is often taken by other dev servers); change it with
`STAINLESS_CSM_PORT`. For front-end development run `npm run dev` in `apps/web`; Vite proxies
`/api` to the API.

### API

| Method | Path | Clause |
|---|---|---|
| GET | `/api/v1/health` | |
| GET | `/api/v1/grades` | Table 5.1 |
| GET | `/api/v1/csm-coefficients` | Table B.1 |
| POST | `/api/v1/material-model` | B.4 |
| POST | `/api/v1/tension` | B.6.1; the response also carries `frames` (the Section Stage slider: strain and stress from zero to the limit, with `source`), `yield_resistance` and `above_yield` |
| POST | `/api/v1/compression` | B.6.2, with B.5 for the section; also `frames`, `yield_resistance` and `above_yield` |
| POST | `/api/v1/bending` | B.6.3.1 and B.6.3.2: the λ_LT gate (for 0.2 < λ_LT ≤ 0.4 B.18 with the typed `m_c_rd`; the response adds `m_c_rd`, `interpolated_resistance` and `design_resistance`), B.5 for the section in bending (`geometry.k_sigma` are the bending values), then B.19 or B.20 with α from Table B.2; also `frames` (with the resistance B.19 or B.20 give at each frame), `above_elastic` and `above_plastic`; 422 with `error_type` `NotApplicableError` (λ_LT above 0.4, beyond the B.5 limit) or `NotBuiltYetError` (B.6.3.3 shapes) |
| POST | `/api/v1/deformation-capacity` | B.5, with 8.2.2(5) for a section template (`geometry.kind = "template"`) |
| POST | `/api/v1/section-properties` | not a clause: reference geometry (A, centroid, I, W_el, W_pl, plastic axes, shear centre) from the template dimensions; needs r_o (RHS) or r (angle) |
| POST | `/api/v1/section-properties/custom` | not a clause: the same for nodes and links, plus `detected`: the shape (I-section, channel, T-section, angle, RHS or none, with the reason), symmetry about y-y and z-z, legs, dimensions and plate roles; geometry, not a rule of EN 1993-1-4 |
| POST | `/api/v1/summary` | B.1 to B.3: one material and the inputs of each load case (as their own endpoints take them, without the material), optional `member_type` and `member_lambda_major` / `member_lambda_minor`. Returns `cases` (each *computed* with its resistances named as B.3(1), or *not_applicable* / *waiting* / *invalid*, with `reason`, `missing` and `decision_path`), the combined `verdict` as B.3(2), and `scope` (checks with status, reason and clause, the B.3(3) notes, and their working). Missing inputs never become defaults |
| GET | `/api/v1/member-types` | Table 8.3: the member types and λ̄0 by axis and steel family |
| POST | `/api/v1/section-comparison` | B.5 and B.4 for the section made thicker and thinner (t_w, t_f and t are multiplied; c is derived again at each point) |
| POST | `/api/v1/plastic-zone-strain-limits` | 7.4.3.5, Formulae 7.7 to 7.12 and Table 9.1; ε_Ed, σ, V_Ed, V_pl,Rd, F_d, F_Rk and γ_M1 are typed |
| POST | `/api/v1/deflection` | 9.1 and 9.2, Formulae 9.1 and 9.2 and Table 9.1: the secant modulus for the two flange stresses (typed), an optional deflection scaled by E / E_s,ser, and the 9.1(3) check against σ_cr,cs and σ_cr,dist |

Domain errors come back as HTTP 422 with a plain message and an `error_type`. Interactive docs are
served at `/docs`. After changing the schemas, regenerate the TypeScript types:
`PYTHON=../../.venv/bin/python npm run gen:api` (from `apps/web`).

## Login

The site is protected by one shared password, checked on the server. It is read from the environment and never stored in the code or the repository.

| Variable | Meaning |
|---|---|
| `STAINLESS_CSM_PASSWORD` | The shared password. When set, every request needs a session cookie (`csm_session`, HttpOnly, valid 7 days) |
| `STAINLESS_CSM_SECRET` | Optional. Key used to sign the session cookie; if unset it is derived from the password. Changing either one logs everyone out |
| `STAINLESS_CSM_ENV` | Set to `production` to make the app refuse to start without a password (also implied when `VERCEL` is set) |

Without `STAINLESS_CSM_PASSWORD`, and outside production, login is disabled (a warning is logged once). That is the default for local development and the tests.

Locally: `STAINLESS_CSM_PASSWORD='choose-one' uv run stainless-csm-api`. On Vercel: Project Settings, Environment Variables, add `STAINLESS_CSM_PASSWORD` (and optionally `STAINLESS_CSM_SECRET`) and redeploy; without the password the function does not start.

What is gated: self-hosted, FastAPI serves the pages and the API, so the server gates every page and every API call (pages redirect to `/login?next=...`, API calls answer 401). On Vercel the static page shell is served by Vercel, not by FastAPI, so the server cannot gate it: the app asks `/api/auth/status` at start and sends the browser to `/login` (a rewrite to the API function), and every calculation under `/api/*` is gated. The static JS and CSS files can still be fetched by direct URL; they are the open-source code and contain no data. `/login` and `/logout` are also available as `/api/auth/login` and `/api/auth/logout`; `POST /logout` ends the session.

## Deploy to Vercel

One Vercel project with two services: the website (static build) and the API (one Python serverless function). The website calls the API through relative `/api/v1/...` URLs on the same domain, so no service binding is needed.

| File | Role |
|---|---|
| `vercel.json` | Two services: `web` (Vite, `apps/web`) and `api` (FastAPI, `api/index.py`). `/api/*` goes to `api`, everything else to `web` |
| `api/index.py` | The function: exposes the FastAPI `app` (adds `src/` to the path) |
| `pyproject.toml` | Function dependencies (`dependencies`: `fastapi`, `plotly`). Vercel installs from here and ignores `requirements.txt`. PySide6 and matplotlib stay in the `ui` extra, so they are not deployed |
| `.python-version` | Python version for the function |
| `.vercelignore` | Keeps `.venv`, `node_modules` and `tests` out of the upload |

Import the repository in Vercel (root directory = the repository root) or run `vercel` from it.
Try it locally first with `vercel dev`, which runs both services together. The first request after idle time is slower (cold start).

## Desktop app (paused)

A PySide6 version of steps 1 and 2 exists in `src/stainless_csm/ui`. It is not being developed and
lacks the linked grade fields, the LaTeX working and step 3.

```
.venv/bin/pip install -e ".[ui]"
.venv/bin/stainless-csm
```

## Develop

```
python -m venv .venv
.venv/bin/pip install -e ".[dev,web,ui]"
.venv/bin/pytest                                  # engine, API, contract tests
.venv/bin/ruff check . && .venv/bin/mypy         # lint and strict type check
cd apps/web && npm run build                      # `npm test` / `npm run typecheck`: to be updated
```

A contract test runs the same input through the service and through the API for all 15 grades and
asserts identical numbers, so the website can never disagree with the engine.

## Conventions

- Every derived value is recorded as a `CalcStep` in a `CalcTrace`: clause, formula, substituted
  numbers, result and a LaTeX equation. The website's "show working" and any report read it.
- The cap of 15 in Formula B.14 and the parameter Ω are separate settings (`TENSION_STRAIN_RATIO_CAP`
  and `OMEGA`), because the standard writes them as different symbols.
- Compression (negative strain) mirrors the tension curve. `stress_at` never extrapolates: outside
  the defined range it raises `OutOfRangeError`.
- Table data in `data/*.json` is transcribed from EN 1993-1-4:2025: Table 5.1 (p.14), Table A.3 for
  corrosion classes (p.57) and Table B.1 (p.60). Footnotes are kept in `note`.
- No emoji anywhere (UI, code or docs); messages are shown with an icon and words, never colour
  alone. `tests/test_no_emoji.py` enforces this.

## Third-party software

- pyCUFSM 0.2.0 (https://github.com/ClearCalcs/pyCUFSM), a Python port of CUFSM by Brooks Smith
  (ClearCalcs), from the MATLAB program CUFSM by Benjamin Schafer and co-workers, used for the finite
  strip buckling analysis of B.5.2(2). Licensed under the Academic Free License version 3.0; its
  copyright and attribution notices stay with the package. This project is not affiliated with
  ClearCalcs, Prof. Schafer or Johns Hopkins University.

## Known limits

- σ_cr,cs uses the conservative most-slender-plate route. The Gardner et al. formulae (reference
  [9]) and the full EN 1993-1-5 k_σ rules are not in the PDF; a numerical σ_cr,cs can be entered.
- Each plate's k_σ is the user's input; the app does not know the rules for it.
- Section templates: the PDF draws no channel web and no T-section (Table 7.3 does draw the rolled
  channel flange), so those c follow the I-section sketches by analogy and the T-section stem c is typed (see plan.md section 8, item 11). The toe
  radii of a rolled angle and the weld shape beyond a triangle of leg s are not modelled.
- Section properties are reference values from the dimensions you typed (a polygon with arcs, so
  A is within 0.01 % of the exact value): published tables include toe radii and rounding that
  differ a little. Only A has a Use button today; W_el, W_pl and the neutral-axis inputs get theirs
  when the bending phases add the fields. The shear centre is a thin-walled approximation.
- The front-end tests (`npm test`) are out of date after the "no assumptions" change and are
  to be updated; the Python tests (`pytest`) are current.
- The tension screen does not check the B.2 slenderness limits (only the area is given); step 3
  covers them for a section.
- Elliptical hollow sections are outside B.6.1.
- The Explore tab needs a circular hollow section or flat plates. A tube cannot be made thicker
  than half its diameter, so the slider stops there. The 3D wrinkles are illustrative, and the
  bending picture shows stress, not a moment.
