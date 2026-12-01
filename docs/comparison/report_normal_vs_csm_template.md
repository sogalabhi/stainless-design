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

{{FIG:04_nm_interaction|Axial force and major-axis moment resistance of two sections: normal method (8.2.9, solid) against CSM (B.6.4, dotted). The point is a load of N = 500 kN, M = 50 kN m, which the normal method does not carry and the CSM does for ISMB 250.}}

Figure 1 shows the effect for two sections. In both, the CSM curve lies outside the normal-method curve because the CSM allows the section to reach a strain above first yield, where the stress is above f_y. For ISMB 250 in grade 1.4301 the major-axis moment resistance rises from {{m_normal}} kN m to {{m_csm}} kN m ({{m_gain}} %) and the compression resistance from {{n_normal}} kN to {{n_csm}} kN ({{n_gain}} %). In case D at 500 kN the same section has a utilisation of {{util_normal}} by the normal method, so it fails, and it passes with the CSM.

{{FIG:11_csm_saving_vs_slenderness|Mass saving of the pure CSM over the normal method against the plate slenderness λ_p,cs, grades 1.4301 and 1.4462, cases A, B and D.}}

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

{{FIG:05_mass_vs_load_case_a|Case A, axial compression: lightest passing section against load, normal method and CSM best-of, for catalogue sections and fabricated boxes. A cross marks a requirement where the pure CSM is heavier than the best-of.}}

{{FIG:05_mass_vs_load_case_b|Case B, major-axis bending.}}

{{FIG:05_mass_vs_load_case_d|Case D, compression with M_Ed = 0.1 m × N_Ed.}}

**Where the saving comes from.** Tension has the highest mean saving (18.6 %) because the strain limit of 15 ε_y lifts the design stress well above f_y for every section; there is no buckling to reduce it. In compression and combined loading the saving depends on the slenderness of the sections that the search selects. The highest saving for fabricated boxes is 22.8 %.

**Where it vanishes.** In 24 of the 160 requirements the CSM gives no lighter section and the best-of design keeps the normal-method section: 2 in case A, 14 in case B and 8 in case D. Bending has the most fall-backs, 14 of 40; the table in section 8 shows them. Why bending gains least was not investigated further. In 8 requirements the pure CSM section is heavier than the normal-method section, by up to 6.3 %; six of the eight are duplex, and counting the equal-strength grades once there are four distinct cases. In these requirements the CSM resistance of the section that the normal method selects is lower than its normal-method resistance, so the CSM needs a heavier section. The 8 cases are marked in the tables of section 8 by a pure CSM mass above the normal-method mass.

## 5. Worked calculation

Section ISMB 250, grade 1.4301 (f_y = 210 N/mm², E = 200 000 N/mm², γ_M0 = 1.1), area {{area}} mm². The traces are printed from the same engine that produced the study; each substitution evaluates to the value shown.

### 5.1 Normal method, major-axis bending (8.2.4)

{{WORKED_NORMAL}}

### 5.2 CSM, major-axis bending (B.6.3.2)

{{WORKED_CSM}}

For compression the plate slenderness is λ_p,cs = {{lam_c}}; the normal method gives N_c,Rd = {{n_normal}} kN and the CSM N_csm,Rd = {{n_csm}} kN.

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

{{FIG:12_signature_curve|Signature curve of the finite strip method for the I-section 300 × 200 × 4 × 6 in uniform compression, against the lowest plate value of B.9.}}

{{FIG:13_secant_modulus|Secant modulus of Formula (9.2) against stress for grades 1.4301 and 1.4462 (n from Table 9.1). The marker is at 0.65 f_y.}}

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

{{SIZE_TABLES}}

## 9. How the numbers were checked

Three kinds of check support the numbers in this report. First, the normal-method implementation was run against Examples 2, 3 and 7 to 14 of the SCI Design Manual (section 6). Second, the CSM engine reproduces SCI Example 15. Third, the other CSM clauses were checked by independent hand calculations: for each group, every intermediate value was computed from the text of EN 1993-1-4:2025 and plain section dimensions before the program was opened, and then compared with the program's printed working (17 cases for B.5, B.6.1 and B.6.2; 30 cases and 3 refusals for B.6.3; 41 cases and 3 refusals for B.6.4 and 7.4.3.5; I, channel, T, rectangular and circular sections in austenitic, duplex and ferritic grades). Hand and program agreed to better than 10^-4 in all but two cases. In one, a Class 4 section, the hand value had not iterated the web stress ratio; the repeated calculation matched. The other is the reading of Formula 7.9 noted in section 6. The study itself (160 requirements) is computed by the same engine, so it is only as good as these checks; the printed manual numbers were not re-derived by hand.

## 10. Use of AI tools

The author studied the standard first, then defined the scope, what was to be built where, the order of the steps, the software architecture and the technology stack, and wrote part of the code. An AI coding assistant (Claude Code, Anthropic) was used to turn the formulas and clauses of the standard into functions and tests and to draft interface text and the first version of this report. The author decided each point where the standard is open and reviewed all results and text manually. The independent hand checks of section 9 were derived from the standard separately by an assistant, so they compare the program with a second derivation, not with a person's calculation. The author is responsible for the content.
