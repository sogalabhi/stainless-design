# Normal method against the continuous strength method

EN 1993-1-4:2025, clause 8.2 (normal method) against Annex B (CSM), cross-section resistance of stainless steel sections.

## 1. Aim and scope

The report compares two ways of finding the cross-section resistance of the same stainless steel section: the normal method of EN 1993-1-4:2025 (classification of 7.5 and effective widths of 8.2) and the continuous strength method (CSM) of Annex B. It shows what the CSM changes in the mass of the lightest section that carries a given load, why, and where the change disappears.

Limits of the scope, stated once here and again in section 7:

- Cross-section resistance only. Member buckling (EN 1993-1-4, 8.3) is not included, so the masses are those of short or fully restrained members.
- Stainless steel only, grades 1.4301 and 1.4404 (austenitic, f_y = 210 N/mm²) and 1.4162 and 1.4462 (duplex, f_y = 450 N/mm²).
- Loads are design values; the same value is used for both methods.

## 2. Method

**Same requirement for both methods.** Four load cases were run, each at five load levels: A axial compression (200 to 2000 kN), B major-axis bending (25 to 300 kN m), C axial tension, and D compression with a moment M_Ed = 0.1 m × N_Ed. For every grade, case and level the lightest passing section was searched in two families: catalogue sections (SP 6(1) rolled I sections, IS 4923 square and rectangular hollow sections) and fabricated plate boxes. That gives 160 requirements, each designed by both methods. Case C, tension, is kept in the data but not drawn.

**Normal method.** The section is classified (7.5, Tables 7.2 to 7.4). Class 1 and 2 use the plastic modulus, Class 3 the elastic modulus, and Class 4 the effective section (8.2.2 to 8.2.4). Combined axial force and moment follow EN 1993-1-1:2022, 8.2.9. The yield stress f_y is the limit in every class: the strain hardening of the material is not used.

**CSM.** The material is the bilinear model with strain hardening of B.4. The plate slenderness λ_p,cs (B.5) gives the strain limit ε_csm/ε_y (B.6), and the resistance is read from the hardening stress at that strain (B.15 to B.20, B.21 to B.29 for combined loading). The method applies up to λ_p,cs = 1.60. For slender sections the CSM gives a resistance below A f_y or W_el f_y, and the normal method can then be better.

**Best-of and pure CSM.** Two CSM results are reported. *Best-of* takes the CSM, but where Annex B gives no lighter section than the normal method, it keeps the normal-method section (a fall-back). The sizing used for conclusions is best-of, because a designer is free to use the normal method. *Pure CSM* is the CSM alone; it falls back only where Annex B does not apply, which happened in none of the 160 requirements.

**Grades with the same strength.** Grades 1.4301 and 1.4404 have the same f_y and f_u in Table 5.1, so they give identical sections; the same holds for 1.4162 and 1.4462. The count of 160 requirements therefore contains 80 distinct designs, each counted twice.

## 3. How the two methods differ for one section

![Axial force and major-axis moment resistance of two sections: normal method (8.2.9, solid) against CSM (B.6.4, dotted). The point is a load of N = 500 kN, M = 50 kN m, which the normal method does not carry and the CSM does for ISMB 250.](figures_csm/04_nm_interaction.png)

*Axial force and major-axis moment resistance of two sections: normal method (8.2.9, solid) against CSM (B.6.4, dotted). The point is a load of N = 500 kN, M = 50 kN m, which the normal method does not carry and the CSM does for ISMB 250.*


Figure 1 shows the effect for two sections. In both, the CSM curve lies outside the normal-method curve because the CSM allows the section to reach a strain above first yield, where the stress is above f_y. For ISMB 250 in grade 1.4301 the major-axis moment resistance rises from 87.52 kN m to 104.82 kN m (19.8 %) and the compression resistance from 907.8 kN to 939.7 kN (3.5 %). In case D at 500 kN the same section has a utilisation of 1.054 by the normal method, so it fails, and it passes with the CSM.

![Mass saving of the pure CSM over the normal method against the plate slenderness λ_p,cs, grades 1.4301 and 1.4462, cases A, B and D.](figures_csm/11_csm_saving_vs_slenderness.png)

*Mass saving of the pure CSM over the normal method against the plate slenderness λ_p,cs, grades 1.4301 and 1.4462, cases A, B and D.*


The saving is largest at low slenderness (Figure 2): the stocky section is limited by the ductility cap of the material (B.6, 15 ε_y or C_1 ε_u) and not by buckling, so the whole hardening range is used. As λ_p,cs rises towards 0.7 and above the strain limit falls towards ε_y and the saving goes to zero. The largest λ_p,cs among the selected sections is 1.02.

## 4. Results

All 160 requirements are in `results/sizes.csv`; the tables in section 8 list every stainless row for cases A, B and D. The summary below is computed from that file.

| Group | Best-of, mean saving (%) | Best-of, maximum (%) | Pure CSM, mean (%) | Pure CSM, minimum (%) | Fall-backs |
|---|---|---|---|---|---|
| A, compression | 11.6 | 21.5 | 11.3 | −6.2 | 2 |
| B, bending | 3.6 | 23.4 | 3.5 | −2.4 | 14 |
| C, tension | 18.6 | 23.5 | 18.6 | 0.0 | 0 |
| D, N + M | 5.3 | 13.5 | 4.9 | −6.3 | 8 |
| Catalogue sections | 10.4 | 23.5 | 10.1 | −6.3 | 10 |
| Fabricated boxes | 9.2 | 22.8 | 9.1 | −2.4 | 14 |
| All 160 | 9.8 | 23.5 | 9.6 | −6.3 | 24 |

Saving = (1 − CSM mass / normal-method mass) × 100, for the same grade and family. A negative value means the pure CSM section is heavier than the normal-method section.

![Case A, axial compression: lightest passing section against load, normal method and CSM best-of, for catalogue sections and fabricated boxes. A cross marks a requirement where the pure CSM is heavier than the best-of.](figures_csm/05_mass_vs_load_case_a.png)

*Case A, axial compression: lightest passing section against load, normal method and CSM best-of, for catalogue sections and fabricated boxes. A cross marks a requirement where the pure CSM is heavier than the best-of.*


![Case B, major-axis bending.](figures_csm/05_mass_vs_load_case_b.png)

*Case B, major-axis bending.*


![Case D, compression with M_Ed = 0.1 m × N_Ed.](figures_csm/05_mass_vs_load_case_d.png)

*Case D, compression with M_Ed = 0.1 m × N_Ed.*


**Where the saving comes from.** Tension has the highest mean saving (18.6 %) because the strain limit of 15 ε_y lifts the design stress well above f_y for every section; there is no buckling to reduce it. In compression and combined loading the saving depends on the slenderness of the sections that the search selects. The highest saving for fabricated boxes is 22.8 %.

**Where it vanishes.** In 24 of the 160 requirements the CSM gives no lighter section and the best-of design keeps the normal-method section: 2 in case A, 14 in case B and 8 in case D. Bending has the most fall-backs, 14 of 40; the table in section 8 shows them. Why bending gains least was not investigated further. In 8 requirements the pure CSM section is heavier than the normal-method section, by up to 6.3 %; six of the eight are duplex, and counting the equal-strength grades once there are four distinct cases. In these requirements the CSM resistance of the section that the normal method selects is lower than its normal-method resistance, so the CSM needs a heavier section. The 8 cases are marked in the tables of section 8 by a pure CSM mass above the normal-method mass.

## 5. Worked calculation

Section ISMB 250, grade 1.4301 (f_y = 210 N/mm², E = 200 000 N/mm², γ_M0 = 1.1), area 4755 mm². The traces are printed from the same engine that produced the study; each substitution evaluates to the value shown.

### 5.1 Normal method, major-axis bending (8.2.4)

| Quantity | Clause | Formula | Substituted | Result |
|---|---|---|---|---|
| f_y | Table 5.1 | Table 5.1 | 210 | 210 N/mm² |
| epsilon | 5.1.5(3) | sqrt(235 / f_y) | sqrt(235 / 210) | 1.05785 |
| class(flange outstand) | 7.5(1), Table 7.3 | smallest class whose limit is not exceeded | c/t = 3.684 | 1 |
| class(web) | 7.5(1), Table 7.2 | smallest class whose limit is not exceeded | c/t = 28.84 | 1 |
| class | 7.5(1) | largest element class | 1, 1 | 1 |
| gamma_M0 | 8.1(1) | typed by the caller | 1.1 | 1.1 |
| M_c,Rd,major | 8.2.4(1) | W_pl f_y / gamma_M0 | 458422 x 210 / 1.1 | 8.75169e+07 N mm |

### 5.2 CSM, major-axis bending (B.6.3.2)

| Quantity | Clause | Formula | Substituted | Result |
|---|---|---|---|---|
| E | input | input | 200000 | 200000 N/mm² |
| C₁ | B.4 | Table B.1 | austenitic | 0.1 |
| C₂ | B.4 | Table B.1 | austenitic | 0.16 |
| C₃ | B.4 | Table B.1 | austenitic | 1 |
| ε_y | B.4 | f_y / E | 210 / 200000 | 0.00105 |
| ε_u | B.4 | C₃ (1 − f_y / f_u) | 1 × (1 − 210 / 500) | 0.58 |
| E_sh | B.4 | (f_u − f_y) / (C₂ε_u − ε_y) | (500 − 210) / (0.16 × 0.58 − 0.00105) | 3160.76 N/mm² |
| C₁ε_u | B.4 | C₁ × ε_u | 0.1 × 0.58 | 0.058 |
| C₂ε_u | B.4 | C₂ × ε_u | 0.16 × 0.58 | 0.0928 |
| σ(C₁ε_u) | B.4 | f_y + E_sh (C₁ε_u − ε_y) | 210 + 3160.76 × (0.058 − 0.00105) | 390.005 N/mm² |
| E_sh/E | B.4 | E_sh / E | 3160.76 / 200000 | 0.0158038 |
| C₁ε_u/ε_y | B.4 | C₁ε_u / ε_y | 0.058 / 0.00105 | 55.2381 |
| c_w | 8.2.2(5) | h − 2 t_f − 2 r | 250 − 2 × 12.5 − 2 × 13 | 199 mm |
| c_f | 8.2.2(5) | (b − t_w − 2 r) / 2 | (125 − 6.9 − 2 × 13) / 2 | 46.05 mm |
| σ_cr,p [web] | B.5.2 | k_σ π² E t² / (12 (1 − ν²) b²) | 23.9 × π^2 × 200000 × 6.9^2 / (12 × (1 − 0.3^2) × 199^2) | 5193.94 N/mm² |
| λ_p [web] | B.5.2 | √(f_y / σ_cr,p) | √(210 / 5193.94) | 0.201076 |
| σ_cr,p [flange] | B.5.2 | k_σ π² E t² / (12 (1 − ν²) b²) | 0.43 × π^2 × 200000 × 12.5^2 / (12 × (1 − 0.3^2) × 46.05^2) | 5727.12 N/mm² |
| λ_p [flange] | B.5.2 | √(f_y / σ_cr,p) | √(210 / 5727.12) | 0.191488 |
| σ_cr,cs | B.5.2 | min σ_cr,p | min{5193.94 ; 5727.12} | 5193.94 N/mm² |
| λ_p,cs | B.5.2 | √(f_y / σ_cr,cs) | √(210 / 5193.94) | 0.201076 |
| λ_cs | B.5.1 | B.5.2 | 0.201076 | 0.201076 |
| min(Ω, C₁ε_u/ε_y) | B.5.1 | min{Ω ; C₁ε_u / ε_y} | min{15 ; 55.2381} | 15 |
| (ε_csm/ε_y) base curve | B.5.1 | 0.25 / λ^3.6 | 0.25 / 0.201076^3.6 | 80.5082 |
| ε_csm/ε_y | B.5.1 | min{base curve ; cap} | min{80.5082 ; 15} | 15 |
| ε_csm | B.5.1 | (ε_csm / ε_y) × ε_y | 15 × 0.00105 | 0.01575 |
| λ_LT | B.6.3.1 | λ_LT ≤ 0.2: B.19 or B.20 | 0 ≤ 0.2 | 0 |
| α | B.6.3.2 | Table B.2 | I-section, major axis: α = 2 | 2 |
| M_el | B.6.3.2 | W_el f_y / γ_M0 | 410500 × 210 / 1.1 | 7.83682e+07 N mm |
| M_pl | B.6.3.2 | W_pl f_y / γ_M0 | 458422 × 210 / 1.1 | 8.75169e+07 N mm |
| ε_csm/ε_y vs 1 | B.6.3.2 | ε_csm/ε_y < 1.0: B.19;  ε_csm/ε_y ≥ 1.0: B.20 | 15 ≥ 1.0, so B.20 | 15 |
| M_csm,c,Rd | B.6.3.2 | (W_pl f_y / γ_M0) [1 + (E_sh/E)(W_el/W_pl)(ε_csm/ε_y − 1) − (1 − W_el/W_pl)(ε_csm/ε_y)^−α] | (458422 × 210 / 1.1) [1 + 0.0158038 × 0.895463 × (15 − 1) − (1 − 0.895463) / 15^2] | 1.04815e+08 N mm |

For compression the plate slenderness is λ_p,cs = 0.492; the normal method gives N_c,Rd = 907.8 kN and the CSM N_csm,Rd = 939.7 kN.

## 6. Validation

**Normal method.** The implementation of 7.5 and 8.2 was run against the worked examples of the SCI Design Manual for Structural Stainless Steel, 4th ed.: Examples 2, 3 and 7 to 14. The manual is based on EN 1993-1-4:2006+A1, so differences from the 2025 rules are expected. Where the rules are the same in both editions (λ_p, class limits as multiples of ε, resistance formulae) the results agree to rounding. The remaining differences are four changes between editions:

| Example | Quantity | SCI manual | This implementation | Reason |
|---|---|---|---|---|
| 2 | ρ, welded I 200×200×6 (1.4401), welded = false | 0.93 | 0.9283 | The manual prints ρ and ε rounded. |
| 2 | A_eff / W_eff | 3370 mm² / 246.1 cm³ | 3368 mm² / 245.7 cm³ (−0.05 % / −0.2 %) | Same rounding. |
| 2 | ρ, welded = true | 0.93 | 0.7705 (−17 %) | The 2025 welded formula (8.2) is stricter than the single formula of 2006. |
| 3 | ρ, sheet flange (1.4003) | 0.901 | matches | |
| 7, 8 | Web ψ, plate girder | −1 (gross section) | −0.92 (iterated on the effective section), k_σ 23.9 against 21.9 | The 2025 standard iterates ψ on the effective section; the manual starts from the gross value. |
| 7 | Welded flange class | Class 3 | Class 4 | The 2025 welded limit is 11.5 ε, and no weld-throat deduction is taken. |
| 9 | λ_p / ρ, cold-formed channel | 0.830 / 0.932 | 0.8341 / agrees (A_eff −0.12 %, M_c,Rd −0.22 %) | The manual rounds ε to 0.97 (unrounded 0.9657). |
| 11 | ρ, flange (CP500) | 0.728 | −0.3 % | The internal-element ρ constant differs by 0.001/λ_p² between editions. |
| 12 | Internal flange class | Class 2 | Class 1 | The 2025 ε is 2.5 % larger and the section is on the boundary (23.12 against 23.59). |
| 10, 13, 14 | Classification of RHS and lipped sections | printed class | same | |

The printed numbers of the manual were taken from the test file `tests/test_comparison_en_normal_sci.py`; they were not re-derived by hand.

**CSM.** The CSM engine reproduces Example 15 of the SCI manual (10.33 kN m against 10.31 kN m printed). That is the only external worked example for Annex B. The other clauses were checked by independent hand calculations (`docs/csm-independent-check-1.md` to `-3.md`): B.5, B.6.1 and B.6.2 in 17 cases; B.6.3 with the neutral axis of B.6.3.3 in 30 cases and 3 refusals; B.6.4 with 7.4.3.5 in 41 cases and 3 refusals. No engine bug was found. One hand value for a Class 4 section had not iterated the web stress ratio; the hand calculation was corrected and then matched the engine. For Formula 7.9, which the standard caps by Ω only while the engine also applies the cap of B.6, the engine's reading was kept. These checks use the classical k_σ on both sides, so they do not test k_σ; the open points are listed in the check files. Section 9 says how they were done.

**Finite strip.** The signature curve below comes from pyCUFSM 0.2.0 on the plate centrelines. For the welded I-section 300 × 200 × 4 × 6 in uniform compression the first local-scale minimum is σ_cr,cs = 209.2 N/mm² at a half-wavelength of 231 mm, while the lowest plate value of Formula (B.9) is 139.5 N/mm² (web, k_σ = 4). B.5.2(2) allows the finite strip value in place of the plate value.

![Signature curve of the finite strip method for the I-section 300 × 200 × 4 × 6 in uniform compression, against the lowest plate value of B.9.](figures_csm/12_signature_curve.png)

*Signature curve of the finite strip method for the I-section 300 × 200 × 4 × 6 in uniform compression, against the lowest plate value of B.9.*


![Secant modulus of Formula (9.2) against stress for grades 1.4301 and 1.4462 (n from Table 9.1). The marker is at 0.65 f_y.](figures_csm/13_secant_modulus.png)

*Secant modulus of Formula (9.2) against stress for grades 1.4301 and 1.4462 (n from Table 9.1). The marker is at 0.65 f_y.*


## 7. Limits

- Cross-section level only; member buckling (8.3) is not included.
- k_σ values (4.0 for an internal plate and 0.43 for an outstand in uniform compression, 23.9 for a web in pure bending) are the classical plate buckling values, as listed in the tables of the SCI Design Manual (4th ed.). Annex B refers to EN 1993-1-5:2024, 6.4.1, which was not available for this study. The same values are used for the normal method and the CSM plate route.
- The plastic modulus of rolled catalogue sections is computed from an idealised geometry, with the area within 4 % of the catalogue value.
- Shear interaction, N + M for channels and minor-axis N + M are not implemented.
- The 2025 welded ρ is stricter than the 2006 one, so welded Class 4 stainless sections come out heavier than a calculation to the 2006 edition would give.
- The finite strip gives the signature curve only: pyCUFSM's constrained finite strip method failed in our tests, so there is no split into global, distortional and local modes.
- The independent hand checks (section 9) were made against the standard's text with the classical k_σ, so k_σ itself is not tested.
- The 160 requirements contain 80 distinct designs (grades with the same strength give the same sections).

## 8. Sizes for every requirement

Stainless rows only. Normal method, CSM best-of and pure CSM; "no gain" marks a requirement where the best-of design fell back to the normal-method section. A section designation in brackets after the pure CSM mass is the pure CSM section where it differs from the best-of section.

### Case A, axial compression, catalogue sections

| Load (kN) | Grade | Normal method | kg/m | CSM best-of | kg/m | Pure CSM, kg/m | Saving, best-of (%) | Fall-back |
|---|---|---|---|---|---|---|---|---|
| 200 | 1.4301 | 75.0 x 75.0 x 4.0 | 8.64 | 63.5 x 63.5 x 4.5 | 7.98 | 7.98 | 7.68 |  |
| 200 | 1.4404 | 75.0 x 75.0 x 4.0 | 8.75 | 63.5 x 63.5 x 4.5 | 8.08 | 8.08 | 7.68 |  |
| 200 | 1.4162 | 40.0 x 40.0 x 3.6 | 3.78 | 38.0 x 38.0 x 2.9 | 2.97 | 2.97 | 21.3 |  |
| 200 | 1.4462 | 40.0 x 40.0 x 3.6 | 3.83 | 38.0 x 38.0 x 2.9 | 3.01 | 3.01 | 21.3 |  |
| 500 | 1.4301 | 132.0 x 132.0 x 5.4 | 21.01 | 100.0 x 100.0 x 6.0 | 17.09 | 17.09 | 18.68 |  |
| 500 | 1.4404 | 132.0 x 132.0 x 5.4 | 21.28 | 100.0 x 100.0 x 6.0 | 17.30 | 17.30 | 18.68 |  |
| 500 | 1.4162 | 72.0 x 72.0 x 4.8 | 9.47 | 63.5 x 63.5 x 4.5 | 7.78 | 7.78 | 17.91 |  |
| 500 | 1.4462 | 72.0 x 72.0 x 4.8 | 9.60 | 63.5 x 63.5 x 4.5 | 7.88 | 7.88 | 17.91 |  |
| 1000 | 1.4301 | 180 x 180 x 8 | 42.77 | ISHB 200 | 40.26 | 40.26 | 5.88 |  |
| 1000 | 1.4404 | 180 x 180 x 8 | 43.31 | ISHB 200 | 40.76 | 40.76 | 5.88 |  |
| 1000 | 1.4162 | ISMB 175 | 18.93 | 100.0 x 100.0 x 6.0 | 16.66 | 16.66 | 12.02 |  |
| 1000 | 1.4462 | ISMB 175 | 19.18 | 100.0 x 100.0 x 6.0 | 16.87 | 16.87 | 12.02 |  |
| 1500 | 1.4301 | ISHB 300 | 63.40 | ISMB 400 | 61.99 | 61.99 | 2.22 |  |
| 1500 | 1.4404 | ISHB 300 | 64.20 | ISMB 400 | 62.78 | 62.78 | 2.22 |  |
| 1500 | 1.4162 | ISHB 150 | 30.02 | ISWB 200 | 28.25 | 28.25 | 5.88 |  |
| 1500 | 1.4462 | ISHB 150 | 30.41 | ISWB 200 | 28.62 | 28.62 | 5.88 |  |
| 2000 | 1.4301 | ISMB 500 | 87.45 | ISHB 400 | 82.72 | 82.72 | 5.41 |  |
| 2000 | 1.4404 | ISMB 500 | 88.56 | ISHB 400 | 83.77 | 83.77 | 5.41 |  |
| 2000 | 1.4162 | ISHB 200 | 39.24 | ISHB 200 | 39.24 | 41.69 (180 x 180 x 8) | 0.0 | no gain |
| 2000 | 1.4462 | ISHB 200 | 39.74 | ISHB 200 | 39.74 | 42.23 (180 x 180 x 8) | 0.0 | no gain |

### Case A, axial compression, fabricated boxes

| Load (kN) | Grade | Normal method | kg/m | CSM best-of | kg/m | Pure CSM, kg/m | Saving, best-of (%) | Fall-back |
|---|---|---|---|---|---|---|---|---|
| 200 | 1.4301 | PB 110x82.5x3 | 8.84 | PB 120x60x3 | 8.25 | 8.25 | 6.7 |  |
| 200 | 1.4404 | PB 110x82.5x3 | 8.95 | PB 120x60x3 | 8.35 | 8.35 | 6.7 |  |
| 200 | 1.4162 | PB 100x50x3 | 6.65 | PB 100x50x3 | 6.65 | 6.65 | 0.0 |  |
| 200 | 1.4462 | PB 100x50x3 | 6.74 | PB 100x50x3 | 6.74 | 6.74 | 0.0 |  |
| 500 | 1.4301 | PB 120x60x8 | 20.73 | PB 110x82.5x6 | 17.11 | 17.11 | 17.45 |  |
| 500 | 1.4404 | PB 120x60x8 | 20.99 | PB 110x82.5x6 | 17.33 | 17.33 | 17.45 |  |
| 500 | 1.4162 | PB 110x55x4 | 9.67 | PB 110x55x4 | 9.67 | 9.67 | 0.0 |  |
| 500 | 1.4462 | PB 110x55x4 | 9.80 | PB 110x55x4 | 9.80 | 9.80 | 0.0 |  |
| 1000 | 1.4301 | PB 130x97.5x13 | 41.39 | PB 110x82.5x13 | 34.20 | 34.20 | 17.37 |  |
| 1000 | 1.4404 | PB 130x97.5x13 | 41.91 | PB 110x82.5x13 | 34.63 | 34.63 | 17.37 |  |
| 1000 | 1.4162 | PB 110x110x6 | 19.22 | PB 110x55x7 | 16.28 | 16.28 | 15.3 |  |
| 1000 | 1.4462 | PB 110x110x6 | 19.47 | PB 110x55x7 | 16.49 | 16.49 | 15.3 |  |
| 1500 | 1.4301 | PB 290x217.5x8 | 62.13 | PB 180x135x11 | 50.92 | 50.92 | 18.03 |  |
| 1500 | 1.4404 | PB 290x217.5x8 | 62.91 | PB 180x135x11 | 51.57 | 51.57 | 18.03 |  |
| 1500 | 1.4162 | PB 160x160x6 | 28.46 | PB 110x55x10 | 22.33 | 22.33 | 21.54 |  |
| 1500 | 1.4462 | PB 160x160x6 | 28.83 | PB 110x55x10 | 22.62 | 22.62 | 21.54 |  |
| 2000 | 1.4301 | PB 230x172.5x14 | 82.84 | PB 170x85x20 | 67.94 | 67.94 | 17.99 |  |
| 2000 | 1.4404 | PB 230x172.5x14 | 83.89 | PB 170x85x20 | 68.80 | 68.80 | 17.99 |  |
| 2000 | 1.4162 | PB 140x105x11 | 37.78 | PB 100x75x13 | 29.83 | 29.83 | 21.04 |  |
| 2000 | 1.4462 | PB 140x105x11 | 38.27 | PB 100x75x13 | 30.22 | 30.22 | 21.04 |  |

### Case B, major-axis bending, catalogue sections

| Load (kN m) | Grade | Normal method | kg/m | CSM best-of | kg/m | Pure CSM, kg/m | Saving, best-of (%) | Fall-back |
|---|---|---|---|---|---|---|---|---|
| 25 | 1.4301 | ISLB 175 | 16.81 | ISJB 225 | 12.88 | 12.88 | 23.35 |  |
| 25 | 1.4404 | ISLB 175 | 17.02 | ISJB 225 | 13.04 | 13.04 | 23.35 |  |
| 25 | 1.4162 | ISJB 175 | 7.95 | ISJB 175 | 7.95 | 7.95 | 0.0 |  |
| 25 | 1.4462 | ISJB 175 | 8.05 | ISJB 175 | 8.05 | 8.05 | 0.0 |  |
| 50 | 1.4301 | ISLB 250 | 28.08 | ISLB 225 | 23.65 | 23.65 | 15.77 |  |
| 50 | 1.4404 | ISLB 250 | 28.43 | ISLB 225 | 23.95 | 23.95 | 15.77 |  |
| 50 | 1.4162 | ISJB 225 | 12.55 | ISJB 225 | 12.55 | 12.55 | 0.0 | no gain |
| 50 | 1.4462 | ISJB 225 | 12.72 | ISJB 225 | 12.72 | 12.72 | 0.0 | no gain |
| 100 | 1.4301 | ISLB 300 | 37.94 | ISMB 250 | 37.54 | 37.54 | 1.06 |  |
| 100 | 1.4404 | ISLB 300 | 38.42 | ISMB 250 | 38.01 | 38.01 | 1.06 |  |
| 100 | 1.4162 | ISLB 225 | 23.05 | ISLB 225 | 23.05 | 23.05 | 0.0 |  |
| 100 | 1.4462 | ISLB 225 | 23.35 | ISLB 225 | 23.35 | 23.35 | 0.0 |  |
| 200 | 1.4301 | ISLB 400 | 57.26 | ISMB 350 | 52.73 | 52.73 | 7.91 |  |
| 200 | 1.4404 | ISLB 400 | 57.99 | ISMB 350 | 53.40 | 53.40 | 7.91 |  |
| 200 | 1.4162 | ISLB 300 | 36.98 | ISMB 250 | 36.59 | 36.59 | 1.06 |  |
| 200 | 1.4462 | ISLB 300 | 37.46 | ISMB 250 | 37.06 | 37.06 | 1.06 |  |
| 300 | 1.4301 | ISLB 500 | 75.48 | ISLB 450 | 65.72 | 65.72 | 12.93 |  |
| 300 | 1.4404 | ISLB 500 | 76.43 | ISLB 450 | 66.55 | 66.55 | 12.93 |  |
| 300 | 1.4162 | ISLB 350 | 48.55 | ISMB 300 | 43.35 | 43.35 | 10.71 |  |
| 300 | 1.4462 | ISLB 350 | 49.19 | ISMB 300 | 43.92 | 43.92 | 10.71 |  |

### Case B, major-axis bending, fabricated boxes

| Load (kN m) | Grade | Normal method | kg/m | CSM best-of | kg/m | Pure CSM, kg/m | Saving, best-of (%) | Fall-back |
|---|---|---|---|---|---|---|---|---|
| 25 | 1.4301 | PB 220x110x3 | 15.36 | PB 220x110x3 | 15.36 | 15.36 | 0.0 | no gain |
| 25 | 1.4404 | PB 220x110x3 | 15.55 | PB 220x110x3 | 15.55 | 15.55 | 0.0 | no gain |
| 25 | 1.4162 | PB 150x75x3 | 10.12 | PB 150x75x3 | 10.12 | 10.12 | 0.0 | no gain |
| 25 | 1.4462 | PB 150x75x3 | 10.25 | PB 150x75x3 | 10.25 | 10.25 | 0.0 | no gain |
| 50 | 1.4301 | PB 270x135x4 | 25.09 | PB 270x135x4 | 25.09 | 25.09 | 0.0 | no gain |
| 50 | 1.4404 | PB 270x135x4 | 25.41 | PB 270x135x4 | 25.41 | 25.41 | 0.0 | no gain |
| 50 | 1.4162 | PB 180x90x4 | 16.14 | PB 180x90x4 | 16.14 | 16.14 | 0.0 |  |
| 50 | 1.4462 | PB 180x90x4 | 16.35 | PB 180x90x4 | 16.35 | 16.35 | 0.0 |  |
| 100 | 1.4301 | PB 330x165x5 | 38.31 | PB 330x165x5 | 38.31 | 38.31 | 0.0 |  |
| 100 | 1.4404 | PB 330x165x5 | 38.80 | PB 330x165x5 | 38.80 | 38.80 | 0.0 |  |
| 100 | 1.4162 | PB 230x115x5 | 25.80 | PB 230x115x5 | 25.80 | 25.80 | 0.0 |  |
| 100 | 1.4462 | PB 230x115x5 | 26.13 | PB 230x115x5 | 26.13 | 26.13 | 0.0 |  |
| 200 | 1.4301 | PB 430x215x6 | 60.01 | PB 430x215x6 | 60.01 | 61.43 (PB 440x220x6) | 0.0 | no gain |
| 200 | 1.4404 | PB 430x215x6 | 60.77 | PB 430x215x6 | 60.77 | 62.21 (PB 440x220x6) | 0.0 | no gain |
| 200 | 1.4162 | PB 300x150x6 | 40.47 | PB 300x150x6 | 40.47 | 40.47 | 0.0 | no gain |
| 200 | 1.4462 | PB 300x150x6 | 41.00 | PB 300x150x6 | 41.00 | 41.00 | 0.0 | no gain |
| 300 | 1.4301 | PB 490x245x7 | 79.74 | PB 490x245x7 | 79.74 | 79.74 | 0.0 | no gain |
| 300 | 1.4404 | PB 490x245x7 | 80.75 | PB 490x245x7 | 80.75 | 80.75 | 0.0 | no gain |
| 300 | 1.4162 | PB 340x170x7 | 53.47 | PB 300x150x8 | 53.47 | 53.47 | 0.0 |  |
| 300 | 1.4462 | PB 340x170x7 | 54.16 | PB 300x150x8 | 54.16 | 54.16 | 0.0 |  |

### Case D, compression with M_Ed = 0.1 m x N_Ed, catalogue sections

| Load (kN) | Grade | Normal method | kg/m | CSM best-of | kg/m | Pure CSM, kg/m | Saving, best-of (%) | Fall-back |
|---|---|---|---|---|---|---|---|---|
| 200 | 1.4301 | ISMB 175 | 19.42 | ISLB 175 | 16.81 | 16.81 | 13.47 |  |
| 200 | 1.4404 | ISMB 175 | 19.67 | ISLB 175 | 17.02 | 17.02 | 13.47 |  |
| 200 | 1.4162 | 127.0 x 50.0 x 4.6 | 11.47 | ISMB 100 | 11.28 | 11.28 | 1.63 |  |
| 200 | 1.4462 | 127.0 x 50.0 x 4.6 | 11.62 | ISMB 100 | 11.43 | 11.43 | 1.63 |  |
| 500 | 1.4301 | ISWB 250 | 41.16 | ISMB 250 | 37.54 | 37.54 | 8.8 |  |
| 500 | 1.4404 | ISWB 250 | 41.68 | ISMB 250 | 38.01 | 38.01 | 8.8 |  |
| 500 | 1.4162 | ISWB 175 | 21.68 | ISWB 175 | 21.68 | 23.05 (ISLB 225) | 0.0 | no gain |
| 500 | 1.4462 | ISWB 175 | 21.96 | ISWB 175 | 21.96 | 23.35 (ISLB 225) | 0.0 | no gain |
| 1000 | 1.4301 | ISHB 350 | 67.83 | ISLB 450 | 65.72 | 65.72 | 3.12 |  |
| 1000 | 1.4404 | ISHB 350 | 68.69 | ISLB 450 | 66.55 | 66.55 | 3.12 |  |
| 1000 | 1.4162 | 180 x 180 x 8 | 41.69 | ISMB 250 | 36.59 | 36.59 | 12.24 |  |
| 1000 | 1.4462 | 180 x 180 x 8 | 42.23 | ISMB 250 | 37.06 | 37.06 | 12.24 |  |
| 1500 | 1.4301 | ISHB 450 | 93.09 | ISHB 450 | 93.09 | 93.09 | 0.0 |  |
| 1500 | 1.4404 | ISHB 450 | 94.27 | ISHB 450 | 94.27 | 94.27 | 0.0 |  |
| 1500 | 1.4162 | ISWB 350 | 55.81 | ISWB 350 | 55.81 | 55.81 | 0.0 | no gain |
| 1500 | 1.4462 | ISWB 350 | 56.54 | ISWB 350 | 56.54 | 56.54 | 0.0 | no gain |
| 2000 | 1.4301 | ISWB 600 | 134.55 | ISMB 600 | 123.38 | 123.38 | 8.3 |  |
| 2000 | 1.4404 | ISWB 600 | 136.25 | ISMB 600 | 124.94 | 124.94 | 8.3 |  |
| 2000 | 1.4162 | ISHB 350 | 71.02 | ISHB 350 | 71.02 | 71.02 (ISMB 450) | 0.0 | no gain |
| 2000 | 1.4462 | ISHB 350 | 71.94 | ISHB 350 | 71.94 | 71.94 (ISMB 450) | 0.0 | no gain |

### Case D, compression with M_Ed = 0.1 m x N_Ed, fabricated boxes

| Load (kN) | Grade | Normal method | kg/m | CSM best-of | kg/m | Pure CSM, kg/m | Saving, best-of (%) | Fall-back |
|---|---|---|---|---|---|---|---|---|
| 200 | 1.4301 | PB 160x160x4 | 19.72 | PB 170x85x5 | 19.36 | 19.36 | 1.84 |  |
| 200 | 1.4404 | PB 160x160x4 | 19.97 | PB 170x85x5 | 19.60 | 19.60 | 1.84 |  |
| 200 | 1.4162 | PB 110x82.5x4 | 11.37 | PB 110x82.5x4 | 11.37 | 11.52 (PB 130x65x4) | 0.0 | no gain |
| 200 | 1.4462 | PB 110x82.5x4 | 11.51 | PB 110x82.5x4 | 11.51 | 11.67 (PB 130x65x4) | 0.0 | no gain |
| 500 | 1.4301 | PB 220x220x6 | 40.57 | PB 240x120x7 | 38.27 | 38.27 | 5.69 |  |
| 500 | 1.4404 | PB 220x220x6 | 41.09 | PB 240x120x7 | 38.75 | 38.75 | 5.69 |  |
| 500 | 1.4162 | PB 160x80x7 | 24.36 | PB 160x80x6 | 21.07 | 21.07 | 13.53 |  |
| 500 | 1.4462 | PB 160x80x7 | 24.68 | PB 160x80x6 | 21.34 | 21.34 | 13.53 |  |
| 1000 | 1.4301 | PB 340x170x9 | 69.96 | PB 330x165x9 | 67.83 | 67.83 | 3.05 |  |
| 1000 | 1.4404 | PB 340x170x9 | 70.85 | PB 330x165x9 | 68.69 | 68.69 | 3.05 |  |
| 1000 | 1.4162 | PB 200x150x8 | 41.15 | PB 210x105x8 | 36.84 | 36.84 | 10.48 |  |
| 1000 | 1.4462 | PB 200x150x8 | 41.68 | PB 210x105x8 | 37.31 | 37.31 | 10.48 |  |
| 1500 | 1.4301 | PB 370x277.5x10 | 99.14 | PB 300x150x14 | 93.35 | 93.35 | 5.85 |  |
| 1500 | 1.4404 | PB 370x277.5x10 | 100.40 | PB 300x150x14 | 94.53 | 94.53 | 5.85 |  |
| 1500 | 1.4162 | PB 240x180x9 | 55.72 | PB 220x110x11 | 52.17 | 52.17 | 6.36 |  |
| 1500 | 1.4462 | PB 240x180x9 | 56.44 | PB 220x110x11 | 52.85 | 52.85 | 6.36 |  |
| 2000 | 1.4301 | PB 460x230x12 | 126.27 | PB 350x262.5x13 | 120.47 | 120.47 | 4.6 |  |
| 2000 | 1.4404 | PB 460x230x12 | 127.87 | PB 350x262.5x13 | 121.99 | 121.99 | 4.6 |  |
| 2000 | 1.4162 | PB 270x202.5x10 | 69.69 | PB 200x150x13 | 64.86 | 64.86 | 6.92 |  |
| 2000 | 1.4462 | PB 270x202.5x10 | 70.59 | PB 200x150x13 | 65.71 | 65.71 | 6.92 |  |


## 9. How the numbers were checked

Three kinds of check support the numbers in this report. First, the normal-method implementation was run against Examples 2, 3 and 7 to 14 of the SCI Design Manual (section 6). Second, the CSM engine reproduces SCI Example 15. Third, the other CSM clauses were checked by independent hand calculations: for each group, every intermediate value was computed from the text of EN 1993-1-4:2025 and plain section dimensions before the program was opened, and then compared with the program's printed working (17 cases for B.5, B.6.1 and B.6.2; 30 cases and 3 refusals for B.6.3; 41 cases and 3 refusals for B.6.4 and 7.4.3.5; I, channel, T, rectangular and circular sections in austenitic, duplex and ferritic grades). Hand and program agreed to better than 10^-4 in all but two cases. In one, a Class 4 section, the hand value had not iterated the web stress ratio; the repeated calculation matched. The other is the reading of Formula 7.9 noted in section 6. The study itself (160 requirements) is computed by the same engine, so it is only as good as these checks; the printed manual numbers were not re-derived by hand.

## 10. Use of AI tools

The author studied the standard first, then defined the scope, what was to be built where, the order of the steps, the software architecture and the technology stack, and wrote part of the code. An AI coding assistant (Claude Code, Anthropic) was used to turn the formulas and clauses of the standard into functions and tests and to draft interface text and the first version of this report. The author decided each point where the standard is open and reviewed all results and text manually. The independent hand checks of section 9 were derived from the standard separately by an assistant, so they compare the program with a second derivation, not with a person's calculation. The author is responsible for the content.
