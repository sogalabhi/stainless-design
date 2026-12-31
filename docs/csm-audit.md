# CSM audit: EN 1993-1-4:2025 against the engine

Audited 2026-11-30, branch `annex-b-complete`, read-only. Source: the extracted text of
EN 1993-1-4:2025 (Annex B printed pages 59 to 66; 7.4.3.1 to 7.4.3.5; 8.2.1; 9.1, 9.2). Engine: `src/stainless_csm/`.
Tests were read, not run. "Built" means an engine function and a test exist.

Short answer: every printed formula of Annex B (B.1 to B.29, Tables B.1 and B.2, Figure B.1), of 7.4.3.5
(7.7 to 7.12) and Table 9.1 is built and tested. Formulae 9.1 and 9.2 are not. The gaps are listed below.

## Clause table

| Clause | Formula | Built | File: function | Test |
|---|---|---|---|---|
| B.1 use of the annex | none | n/a | none | none |
| B.2 scope (shapes; B.5 limits; member limits of 8.3.2.1(3) and 8.3.3.1(3)) | none | yes | `csm/scope.py`: `check_section_type`, `check_cross_section`, `check_lateral_torsional`, `check_member`, `limit_slenderness`; `services.py`: `run_summary`; `data/member_slenderness.json` | `test_scope.py`, `test_summary.py` |
| B.3(1) | B.1, B.2, B.3 | yes | `services.py`: `run_summary` (names N_t,Rd, N_c,Rd, M_c,Rd as the CSM values) | `test_summary.py::test_every_case_computed_and_named_as_b3_replaces_it` |
| B.3(2) | none | yes | `services.py`: `run_summary` (verdict); `csm/combined.py`: `check_combined` | `test_summary.py::test_the_combined_case_gives_the_criterion_of_b3_2` |
| B.3(3) f_ya, f_ua | 5.1.2.3, Tables 5.3, 5.4 | yes | typed (`materials/material.py`, `scope.py` note) or computed: `materials/cold_formed.py` (press braked, RHS, CHS), parameters in `data/cold_formed_strength.json`, working heads the trace (gap G3 closed) | `test_cold_formed.py` (hand values), `test_summary.py::test_enhanced_strengths_add_the_b3_3_note` |
| B.4, Figure B.1 | B.4 (E_sh) | yes | `material_models/csm_bilinear.py`: `CSMBilinearModel.strain_hardening_modulus`, `key_points`, `stress` | `test_csm_bilinear.py::test_hand_checked_values`, `test_key_points`, `test_curve_hits_fy_and_fu` |
| B.4 | B.5 (ε_u) | yes | `CSMBilinearModel.ultimate_strain` | `test_csm_bilinear.py::test_hand_checked_values` |
| Table B.1 | C1, C2, C3 | yes | `material_models/csm_coefficients.py`, `data/csm_coefficients.json` | `test_csm_bilinear.py`, `test_material.py` |
| B.5.1 plates | B.6 | yes | `csm/deformation_capacity.py`: `raw_ratio`, `strain_cap`, `CSMDeformationCapacity.calculate` | `test_deformation_capacity.py::test_plate_curve_is_continuous_at_0_68`, `test_hand_checked_stocky_plate`, `test_slender_plate_uses_the_second_branch_without_a_cap` |
| B.5.1 circular hollow | B.7 | yes | same functions | `test_deformation_capacity.py::test_chs_curve_is_continuous_at_0_30`, `test_chs_branches` |
| B.5.2(1) | B.8 | yes | `csm/slenderness.py`: `plates_slenderness`, `direct_slenderness` | `test_slenderness.py::test_single_plate_slenderness_b8` |
| B.5.2(2) numerical or [9] | none | partly | typed σ_cr,cs (`direct_slenderness`) and the finite strip signature curve (`buckling/signature.py` `run_buckling`, `csm/slenderness.py` `strip_slenderness`, G1 closed 2026-12-31 for the numerical route). No [9] expressions | `test_slenderness.py::test_direct_sigma_cr` (typed route only) |
| B.5.2(3) | B.9 | yes (k_σ typed; EN 1993-1-5 is not in the PDF) | `slenderness.py`: `plate_critical_stress` | `test_slenderness.py::test_b9_hand_checked` |
| B.5.2(4) | B.10 | yes | `slenderness.py`: `chs_slenderness` | `test_slenderness.py` (via `test_chs_b11_hand_checked`) |
| B.5.2(5) | B.11 | yes | `slenderness.py`: `chs_critical_stress` | `test_slenderness.py::test_chs_b11_hand_checked` |
| B.6.1(1) tension | B.12, B.13, B.14 | yes | `csm/tension.py`: `CSMTension.calculate`; `services.run_tension` | `test_tension.py::test_hand_checked_values`, `test_governing_term_is_the_smaller_one`, `test_code_form_equals_hardening_line_form` |
| B.6.1(2) holes | none (refers to EN 1993-1-3:2024 8.1.2 or EN 1993-1-1:2022 8.2.3) | refused by design | `tension.py` raises `NotApplicableError` when `has_holes` | `test_tension.py::test_holes_are_not_covered` |
| B.6.2 compression | B.15, B.16, B.17 | yes | `csm/compression.py`: `capacity_ratio`, `hardened_stress`, `CSMCompression.calculate`; `services.run_compression` | `test_compression.py::test_b15_below_one`, `test_b16_at_exactly_one`, `test_b16_above_one`, `test_resistance_has_no_jump_across_one` |
| B.6.3.1(1) gate | none | yes | `csm/bending.py`: `check_scope` | `test_bending.py::test_lambda_lt_up_to_0_2_is_calculated`, `test_lambda_lt_above_0_4_is_refused` |
| B.6.3.1(2) | B.18 | yes (M_c,Rd of 8.2.4 typed, or computed for a template: G5 closed 2026-11-30) | `bending.py`: `moment_b18`, `interpolates`, `require_m_c_rd` | `test_bending.py::test_b18_interpolates_between_m_csm_and_m_c_rd`, `test_b18_is_continuous_at_0_2_and_0_4`, `test_b18_gives_no_csm_resistance_when_m_c_rd_is_not_smaller` |
| B.6.3.2 | B.19, B.20 | yes | `bending.py`: `moment_b19`, `moment_b20`, `moment_at`, `formula_for`; `CSMBending.calculate` | `test_bending.py::test_b19_below_one`, `test_b20_at_exactly_one_gives_w_el_fy_over_gamma`, `test_b20_at_three`, `test_b19_and_b20_meet_at_one` |
| Table B.2 | α | yes, every row (RHS, CHS, I major and minor, channel, T, equal and unequal angle) | `bending.py`: `table_b2_row`, `table_b2_rows`; `data/bending_parameters.json` | `test_bending.py::test_table_b2_is_the_whole_printed_table`, `test_table_b2_lookup`, `test_every_section_type_and_axis_has_exactly_one_row` |
| B.6.3.3 | none printed | partly | `bending.py`: `CSMBending.calculate` (ε_csm,max, ε_csm,t, midway axis), `NeutralAxisInput`, `_equilibrium_axis`; `csm/equilibrium.py`: `equilibrium_axis`. Equilibrium for angles across the principal axis (G2, closed 2026-12-31: `sections/properties.py` `PrincipalBending`, `services._angle_bending`); W_el of the first-yielding fibre may be taken from the section properties (G6, done; typed wins) | `test_bending.py::test_b633_*` (midway, no recalculation, equilibrium on a T-section), `test_equilibrium.py`, `test_api.py::test_bending_b633_*` |
| B.6.4.1(1) RHS uniaxial | B.21, B.22 | yes | `csm/combined.py`: `_rectangular` (a_w, a_f, M_N,csm,y,Rd, M_N,csm,z,Rd) | `test_combined.py::test_b21_reduces_the_moment_resistance_and_is_satisfied`, `test_b22_uses_a_f`, `test_b21_is_capped_at_the_bending_resistance` |
| B.6.4.1(2) RHS biaxial | B.23 | yes | `combined.py`: `_rectangular`, `alpha_csm`, `_Run.criterion_b23`, `biaxial_contour` | `test_combined.py::test_b23_with_n_below_0_8`, `test_b23_with_n_above_0_8_uses_alpha_6`, `test_b23_can_fail_where_each_axis_alone_passes`, `test_alpha_csm_is_continuous_to_within_rounding_at_0_8` |
| B.6.4.1(3) RHS, λ_p,cs > 0,60 | B.24 | yes | `combined.py`: `_Run.shortcut` (linear sum) | `test_combined.py::test_b24_is_linear_above_lambda_0_60`, `test_b24_uses_only_the_axis_with_a_moment`, `test_the_limit_0_60_itself_is_b21_to_b23` |
| B.6.4.2(1) I-section major | B.25 | yes | `combined.py`: `_i_section` | `test_combined.py::test_b25_reduces_the_major_axis_resistance`, `test_b25_is_capped_at_the_bending_resistance` |
| B.6.4.2(1) I-section minor | B.26, B.27 | yes | `combined.py`: `_i_section`, `i_z_moment_ratio` | `test_combined.py::test_b26_does_not_reduce_the_minor_axis_resistance_up_to_n_equal_a`, `test_b27_is_the_parabola_above_a` |
| B.6.4.2(2) I-section biaxial | B.23 with α_csm,y = 2, α_csm,z = 5 n_csm (not below 1) | yes | `combined.py`: `_i_section`, `alpha_z_i_section`, `biaxial_contour` | `test_combined.py::test_b23_for_an_i_section_uses_alpha_y_2_and_alpha_z_5n`, `test_b23_alpha_z_is_never_below_one_for_an_i_section` |
| B.6.4.2(3) I-section, λ_p,cs > 0,60 | B.24 | yes | `combined.py`: `_Run.shortcut` | `test_combined.py::test_i_section_slender_goes_to_b24_with_its_own_resistances` |
| B.6.4.3(1) CHS, λ_c,cs ≤ 0,27 | B.28 | yes | `combined.py`: `_circular`, `chs_moment_ratio` | `test_combined.py::test_b28_within_limits`, `test_b28_at_n_close_to_one_and_at_or_above_one`, `test_the_boundary_lambda_0_27_belongs_to_b28` |
| B.6.4.3(2) CHS, λ_c,cs > 0,27 | B.29 | yes | `combined.py`: `_circular` | `test_combined.py::test_b29_for_a_slender_tube` |
| 7.4.3.2(5) | none (CSM not used with the plastic hinge method) | yes (scope note) | `csm/plastic_zone.py`: scope note | `test_plastic_zone.py::test_plastic_hinge_scope_note_and_criteria_note` |
| 7.4.3.3, 7.4.3.4 | none (route choice) | yes | `plastic_zone.py`: `MaterialRoute` (bilinear, Ramberg-Osgood) | `test_plastic_zone.py::test_bilinear_*`, `test_ramberg_osgood_*` |
| 7.4.3.3(4), 7.4.3.4(3) E = 191 000 N/mm² for M4, M5 | none | yes (note, and a warning when E differs; E never replaced; only the plastic zone route has a method input) | `plastic_zone.py`: `AnalysisMethod`, `CSMPlasticZone.calculate` | `test_plastic_zone.py::test_m4_and_m5_warn_when_e_is_not_191_000` and following |
| 7.4.3.5(2) | 7.7 | yes (F_d, F_Rk, γ_M1 typed) | `plastic_zone.py`: `CSMPlasticZone.calculate`; `services.run_plastic_zone` | `test_plastic_zone.py::test_resistance_criterion_7_7`, `test_resistance_not_checked_without_inputs` |
| 7.4.3.5(3) | 7.8 | yes | same | `test_plastic_zone.py::test_strain_criterion_7_8` |
| 7.4.3.5(3) | 7.9 | yes | same (Ramberg-Osgood route, n from Table 9.1) | `test_plastic_zone.py::test_ramberg_osgood_stocky_adds_proof_strain_term`, `test_ramberg_osgood_slender_uses_sigma_and_n`, `test_ramberg_osgood_cap_applies_to_stocky_total` |
| 7.4.3.5(3) Ω (NOTE: 15) | none | yes, typed | `deformation_capacity.py`: `strain_cap` | `test_deformation_capacity.py::test_omega_is_a_separate_national_annex_setting` |
| 7.4.3.5(4), (5) L_b,cs, averaging of ε_Ed | none (L_b,cs from [10] or numerical) | yes (L_b,cs and element strains typed; greatest average over full windows) | `plastic_zone.py`: `average_strain` | `test_plastic_zone.py::test_average_over_two_elements` and following |
| 7.4.3.5(6) | 7.10, 7.11, 7.12 | yes | `plastic_zone.py`: `CSMPlasticZone.calculate` (rho, rho_csm) | `test_plastic_zone.py::test_shear_below_half_has_rho_csm_one`, `test_shear_above_half_reduces_the_strain_limit` |
| 7.4.3.5(1) scope: doubly symmetric I and RHS | none | yes | `services.py`: `run_plastic_zone` refuses other shapes | `test_plastic_zone.py::test_api_other_sections_are_refused` |
| 8.2.1(2) | none (points to Annex B) | yes | whole engine | n/a |
| 9.2(5) | 9.1 (E_s,ser = (E_s,1 + E_s,2) / 2) | yes | `csm/deflection.py`: `CSMDeflection`; `services.run_deflection`; `POST /api/v1/deflection` | `test_deflection.py` |
| 9.2(6) | 9.2 (E_s,i) | yes | `csm/deflection.py`: `secant_modulus` | `test_deflection.py::test_formula_9_2_for_1_4301` |
| 9.2(7), Table 9.1 | n = 14, 7, 8 | yes (data only, used by 7.9) | `data/strain_hardening_exponent.json`, `data/repository.py`: `strain_hardening_exponent_for` | `test_plastic_zone.py::test_table_9_1` |
| 9.1(3) to (6) visual distortion (σ_com,Ed,ser limited to σ_cr,cs and σ_cr,dist) | none (uses B.9, B.11) | yes (σ_cr,cs by B.9, B.11 or typed; σ_cr,dist typed) | `deflection.py`: `CSMDeflection.calculate` | `test_deflection.py::test_visual_distortion_*` |

Not CSM but in the same clauses and not built: Formulae 7.3, 7.4, 7.5, 7.6, Table 7.1 (elastic and plastic global analysis,
7.4.1 to 7.4.3.1). They are outside this audit's goal and are listed only so the 7.4 range is accounted for.

## Gaps

Eight gaps, ranked by importance to the tool (what a user of the CSM would hit first).

| # | Gap | Clause text it needs | Size |
|---|---|---|---|
| G1 | Numerical elastic critical stress of the full cross-section (finite strip) and its mode split. Closed 2026-12-31 for the numerical route: σ_cr,cs = first local-scale minimum of the pyCUFSM signature curve, wired through services and the API (`sigma_cr_method` "finite_strip", `tests/test_api_finite_strip.py`); the mode split stays out (user chose the signature curve only) and the [9] expressions stay open. Today σ_cr,cs is a typed number or the conservative most-slender-plate value of B.9. This lowers CSM gains where the plate-by-plate value is too low. Also B.5.2(2) names "the analytical expressions given in [9]" (Gardner, Fieber, Macorini 2019), which is not in the PDF | B.5.2(2) "σcr,cs may be determined from numerical methods or the analytical expressions given in [9]"; also 7.4.3.5(3) and 9.1(3) to (5) use the same σ_cr,cs. plan.md 4g is the spec (pyCUFSM) | large (the formulae of [9] alone: medium, needs the paper cited) |
| G2 | Equilibrium neutral axis for angles in B.6.3.3(3). Closed 2026-12-31: the outline is taken across the principal axis (v for u, −u for v); depth, axis positions, W_el per fibre and W_pl about u and v come from the section properties; the Stage turns the angle; checked against a cell-by-cell integration (`test_bending.py::test_b633_equilibrium_for_an_angle_works_across_its_principal_axis`) | B.6.3.3(3) "based on cross-section equilibrium" and B.6.3.3(1) "elastic section modulus taken relative to the fibre that yields first". Needs the outline rotated to the principal axes u-v | medium |
| G3 | f_ya and f_ua of cold-formed sections: B.3(3) lets them replace f_y and f_u, and 5.1.2.3 gives Tables 5.3 and 5.4 (corner area A_c, f_yc, f_yf, n_p, ε_c, ε_f). The engine took them typed only. Closed 2026-11-30: `materials/cold_formed.py` computes them from the typed product, t, r (or r = 2 t as an explicit choice), n_c, A, b, h or d and the elongation after fracture; the typed path stays. The formulas are in the PDF, so building it needed no outside source | B.3(3); 5.1.2.3(1), (2), Tables 5.3 and 5.4 | medium |
| G4 | Serviceability: deflection by the secant modulus (9.1, 9.2), also the E_s/E > 0,2 test of 7.3 and 7.4 which has the same expression; and the visual distortion limit of 9.1(3) to (6) (σ_com,Ed,ser against σ_cr,cs, which B.9 and B.11 already give). Table 9.1 is already loaded | 9.2(4) to (8), Formulae 9.1 and 9.2, Table 9.1; 9.1(3) to (6). Not CSM in the strict sense, but in the standard's CSM chapter set and in plan.md item 3 | small |
| G5 | M_c,Rd of 8.2.4 is a typed input for B.18 (0,2 < λ_LT ≤ 0,4). The standard says "determined according to 8.2.4", which needs classification (7.5, Tables 7.2 to 7.4) and effective widths (8.2.2). `comparison/en_normal.py` already has Formula 8.8 and classification for hollow sections, so a link for RHS and CHS is available | B.6.3.1(2); 8.2.4 Formula (8.8); 7.5; 8.2.2 | medium (hollow sections: small; all six shapes: large) |
| G6 | W_el and W_pl are typed. For a section not symmetric about the bending axis the W_el must be for the fibre that yields first (B.6.3.3(1)), and hogging needs another value. The `section-properties` endpoint computes them but the bending request does not take them from it. Listed in remaining.md | B.6.3.3(1) | small |
| G7 | Plastic zone method conveniences. Nothing warns that 7.4.3.3(4) and 7.4.3.4(3) require E = 191 000 N/mm² (fifth percentile) for methods M4 and M5. ε_Ed averaging over L_b,cs (7.4.3.5(4), (5)) is left to the user; L_b,cs is from [10] or numerical, not in the PDF | 7.4.3.3(4), 7.4.3.4(3), 7.4.3.5(4), (5) | small (the E note), medium (L_b,cs, needs [10]) |
| G8 | Combined N + M for channels, T-sections and angles: no clause in Annex B (B.3(2) lists "hollow sections and I-sections" only). Refused with a pointer to EN 1993-1-1:2022 8.2.9. Not a gap of this standard. `comparison/en_normal.py` has Formula 8.2.9 for hollow sections only | B.3(2); EN 1993-1-1:2022 8.2.9 (not in this PDF) | outside Annex B |

G8 is not an Annex B gap, so the count is seven gaps in the standard plus one item that is outside it.

Other points checked, no gap:

- Elliptical hollow sections: the standard names them in Tables 7.2 to 7.4 and 8.2.2(6), but B.2 does not list them and B.5.1
  has no curve for them. Not covered by Annex B, correctly refused.
- B.2 cites "8.3.3.1(3)" and the printed clause is 8.3.3(3); recorded in plan.md section 8, item 7a.
- Tension, compression, bending for channel, T-section and angle are built (B.6.1, B.6.2 with the typed plate widths; Table B.2 rows).
  The flat widths of the channel web and the T-section flange are by analogy with the I-section (plan.md section 8, item 11); reviewed 2026-11-30, see docs/csm-review-items.md.
- Partial or conservative choices recorded in plan.md section 8 and 9: λ_p,cs for B.6.4 is read on the section in compression
  (item "B.6.4.1 readings"); n_csm ≥ 1 reported as "not satisfied" with the reason; B.25 strict "<" implemented as a cap
  (same result); a ≤ 0,5 caps; Ω typed (15 in the NOTE, not pre-filled); k_σ typed; the most-slender-plate σ_cr,cs route is
  conservative by the standard's own text (B.5.2(3)).
- The website has no fields yet for B.6.3.1(2), B.6.3.3, B.6.4 and the summary (backend only); this is a UI matter, not a clause gap.

## Biaxial bending conclusion

Biaxial bending with axial compression (N + M_y + M_z) is in the standard for two shapes, and it is built for both.

| Section | Standard gives a rule with both moments | Formulas | Engine |
|---|---|---|---|
| Rectangular hollow section | yes, B.6.4.1(2) for λ̄p,cs ≤ 0,60; B.6.4.1(3) for λ̄p,cs > 0,60 | B.23 with α_csm,y = α_csm,z = 1,66 / (1 − 1,13 n_csm²) for n_csm ≤ 0,8 and 6 above; B.24 linear sum | built: `combined.py::_rectangular`, `alpha_csm`, `_Run.criterion_b23`; both axes handled together when both moments are non-zero. Tests: `test_b23_with_n_below_0_8`, `test_b23_with_n_above_0_8_uses_alpha_6`, `test_b23_can_fail_where_each_axis_alone_passes`, `test_b24_is_linear_above_lambda_0_60` |
| I-section | yes, B.6.4.2(2) for λ̄p,cs ≤ 0,60; B.6.4.2(3) for > 0,60 | B.23 with α_csm,y = 2 and α_csm,z = 5 n_csm but not below 1, M_N,csm,y,Rd from B.25 and M_N,csm,z,Rd from B.26 or B.27; B.24 | built: `combined.py::_i_section`, `alpha_z_i_section`. Tests: `test_b23_for_an_i_section_uses_alpha_y_2_and_alpha_z_5n`, `test_b23_alpha_z_is_never_below_one_for_an_i_section`, `test_i_section_slender_goes_to_b24_with_its_own_resistances` |
| Circular hollow section | no. B.6.4.3 has one moment M_Ed only (B.28, B.29) | B.28, B.29 | The standard does not give a biaxial rule. The engine combines M_y,Ed and M_z,Ed as the resultant √(M_y,Ed² + M_z,Ed²) before B.28 or B.29. That step is not printed in Annex B; it is labelled DERIVED in the trace, a note and the README (`combined.py::check_chs_moment`, `_circular`; test `test_the_two_moments_are_combined_as_a_resultant_and_traced_as_derived`) |
| Channel, T-section, angle | no. B.3(2) and B.6.4 cover hollow sections and I-sections only | none | refused with `NotApplicableError` pointing to EN 1993-1-1:2022 8.2.9 (`combined.py::require_supported`; `test_channel_t_section_and_angle_are_outside_b64`) |

Conclusion by shape:

- RHS and I-section: in the standard and built. No second-moment term is missing.
- CHS: not in the standard for two moments. The engine adds a clearly labelled resultant that Annex B does not print.
  Decision for you: keep it (flagged) or refuse a pair of moments for a CHS.
- Channel, T-section, angle: not in Annex B for any N + M, uniaxial or biaxial.

Notes: bending about both axes without axial force is not given its own rule. The engine evaluates B.23 at n_csm = 0 (RHS
α = 1,66; I-section α_y = 2, α_z = 1); the standard writes "in combination with compression", so the n = 0 case is an extension
of the printed range, and no test covers a biaxial moment pair with N_Ed = 0 (the code path exists: `shortcut` does not stop
when only the moments are non-zero). Pure bending about one principal axis with no N is B.6.3.
Also, B.6.3 resistances are about one principal axis; no clause gives an interaction of M_y and M_z without N other than B.23 at n = 0.
