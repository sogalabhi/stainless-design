# Results of the mild steel against stainless steel study

Written by `python -m stainless_csm.comparison.study` (or `run_study(outdir)` in
`stainless_csm/comparison/study.py`). One command re-runs everything and overwrites these files; there is
no timestamp, so identical inputs give identical files. The specification is `docs/comparison/study-spec.md`.
Scope: cross-section level only (IS 800:2026 for E250, EN 1993-1-4:2025 for stainless), loads are design
values, money is INR, ratios are stainless over mild steel. Rounding is fixed: mass kg/m 3 decimals, area m2/m 4 decimals, dimension mm 1 decimals, utilisation 4 decimals, ratio 4 decimals, lambda 4 decimals, percent 2 decimals, money INR 1 decimals, price INR/kg 0 decimals. Rows are sorted by
case, level, family, material, method. In CSV files an empty cell means not applicable.

Methods: `is800` (E250), `en_normal` (stainless normal method), `csm_best_of` (CSM with the normal-method
fall-back and the better-of rule: the sizing the study uses), `csm_pure` (raw CSM, `better_of=False`: it falls
back only where Annex B does not apply).

Cost designs: the stainless design of a cost pair is the lighter of its `en_normal` and `csm_best_of` designs of
the same family (a tie goes to `en_normal`), paired with the E250 design of that family. Inland: 1.4301, 1.4162,
1.4462 against painted E250. Coastal: 1.4404, 1.4162, 1.4462 against painted and against galvanised E250.
Break-even year 0 means stainless is not dearer than mild steel at year 0; `none` means never within the life.

## Files

### sizes.csv, sizes.md
Every requirement (cases A to D, five levels each), material and method, in both section families.
Case C is kept and marked 'identical to A at cross-section level'. Columns of `sizes.csv`:

- `case`: Load case A (axial compression), B (major-axis bending), C (axial tension), D (N + M).
- `level`: Load level: kN for A, C, D (axial force); kN m for B (moment). D uses M_Ed = 0.1 m x N_Ed.
- `level_unit`: kN or kN m.
- `family`: Section family: catalogue (SP 6(1) rolled I, IS 4923 SHS and RHS) or plate box (fabricated).
- `material`: E250 or the stainless grade.
- `standard`: Standard that produced the design.
- `method`: is800, en_normal, csm_best_of (CSM with fall-back and better-of) or csm_pure (raw CSM).
- `status`: ok, or 'no catalogue section' / 'no plate box section' when nothing passes.
- `section`: Designation of the lightest passing section (plate box: PB DxBxt in mm).
- `shape`: I, SHS or RHS.
- `depth_mm`: Section depth h.
- `width_mm`: Section width b.
- `thickness_mm`: Wall or governing plate thickness.
- `section_class`: Cross-section class of the standard used (empty in tension and for non-fall-back CSM rows).
- `lambda_p_cs`: Cross-section plate slenderness of the CSM (B.5), CSM rows only.
- `mass_per_m`: Mass in kg/m at the density of the material.
- `surface_area_per_m`: External surface area in m2/m (paint area).
- `utilisation`: Utilisation (resistance ratio) of the section; for case D the interaction ratio.
- `utilisation_kind`: 'utilisation', or 'interaction ratio' for case D.
- `governing_clause`: Clause that governs the check.
- `fell_back`: yes when the CSM row uses the normal-method result of its section (see fallback_kind).
- `fallback_kind`: scope (Annex B does not apply, B.2(1)/B.5.1) or no_gain (CSM worse than the normal method; best-of only).
- `fallback_reason`: The reason, with clause and numbers.
- `mass_ratio_to_e250`: Mass over the E250 mass of the same requirement and family (E250 itself is 1).
- `saving_vs_normal_pct`: CSM rows: (1 - CSM mass / normal-method mass) x 100 for the same grade and family.
- `note`: Free-text notes (case C identity with A, sections skipped by the checks, closest attempt).

`sizes.md` is the same content as tables per requirement (short fall-back reason only).

### mass_summary.md
Per case and level: lightest mass by material and method, mass ratio to mild steel (E250 of the same family),
CSM saving over the normal method (best-of and pure), and a count line of the requirements (grade x section
family) that fell back to the normal method.

### cost.csv, cost.md, sources.md
`cost.csv`: every requirement and family, every pair, price set (low, base, high), discount rate (7.3, 10, 12 %)
and life (50, 100 years). `cost.md`: the headline requirements (A 500 kN, B 100 kN m, D 500 kN) at the base
case with ranges. `sources.md`: the ids of the cost inputs used, their low, base and high values and their source
lines from `docs/comparison/cost-data.md`. Columns of `cost.csv`:

- `case`: Load case.
- `level`: Load level (kN or kN m).
- `family`: Section family.
- `environment`: inland (ISO 12944 C3) or coastal (C5).
- `mild_protection`: paint or galvanised (galvanised: coastal only).
- `stainless_material`: Stainless grade.
- `stainless_method`: en_normal or csm_best_of: the lighter of the two designs.
- `stainless_section`: Section of the stainless design.
- `stainless_mass_per_m`: kg/m.
- `stainless_area_per_m`: m2/m.
- `mild_section`: E250 section of the same family.
- `mild_mass_per_m`: kg/m.
- `mild_area_per_m`: m2/m.
- `mass_ratio`: stainless mass over mild steel mass.
- `price_set`: low, base or high (cost-inputs 'price' category).
- `discount_rate_pct`: 7.3, 10 or 12.
- `life_years`: 50 or 100.
- `initial_stainless_per_m`: Initial cost, INR per metre.
- `initial_mild_per_m`: Initial cost, INR per metre.
- `initial_ratio`: stainless over mild steel.
- `lcc_stainless_per_m`: Life-cycle cost (NPV), INR per metre.
- `lcc_mild_per_m`: Life-cycle cost (NPV), INR per metre.
- `lcc_ratio`: stainless over mild steel.
- `break_even_year`: First year the cumulative cost of stainless is at or below that of mild steel; 0 = from the start; none.
- `initial_stainless_10m`: Initial cost, INR for a 10 m member.
- `initial_mild_10m`: Initial cost, INR for a 10 m member.
- `lcc_stainless_10m`: Life-cycle cost, INR for a 10 m member.
- `lcc_mild_10m`: Life-cycle cost, INR for a 10 m member.

### duplex_sweep.csv
The duplex (1.4462) plate price swept from 320 to 700 INR/kg in steps of 20 for the headline requirements, both
families, inland and coastal (coastal against painted and galvanised E250), 50 years, 10 %, base prices for all
other inputs. Columns:

- `case`: Load case.
- `level`: Load level.
- `family`: Section family.
- `environment`: inland or coastal.
- `mild_protection`: paint or galvanised.
- `stainless_material`: Grade whose price is swept (1.4462).
- `stainless_section`: Its section (independent of price).
- `duplex_price_inr_per_kg`: Swept plate price, 320 to 700 step 20.
- `initial_ratio`: Initial cost, stainless over mild steel.
- `lcc_ratio_50y`: Life-cycle cost ratio at 50 years, 10 %, base prices for everything else.
- `break_even_year_50y`: Break-even year within 50 years (0 = from the start, none).
- `equal_lcc_price_inr_per_kg`: Duplex price at which the 50-year LCC equals mild steel (linear interpolation), or 'none in range'.
- `equal_lcc_note`: Why none: 'stainless cheaper across the range' or 'stainless dearer across the range'.

### sensitivity.csv
Tornado data (the `figures.SensitivityRow` structure) of the pairs of the headline requirements: one row per
parameter, LCC ratio stainless / mild at the low setting, the base case and the high setting. Base case: base
prices, 10 %, 50 years, coastal, painted E250 at 720 INR/m2. The repaint basis row compares the ISSDA
5,500 INR/t of steel (converted to INR/m2 by the mass over the area of the mild steel section) with the
1,000 INR/m2 top of the range; the protection row compares galvanised with painted (base). Columns:

- `case`: Load case.
- `level`: Load level.
- `family`: Section family.
- `stainless_material`: Stainless grade of the pair.
- `stainless_section`: Section of the stainless design.
- `mild_section`: Section of the E250 design.
- `parameter`: Parameter varied.
- `low_label`: Low setting.
- `high_label`: High setting.
- `ratio_low`: LCC ratio stainless / mild at the low setting.
- `ratio_base`: LCC ratio at the base case.
- `ratio_high`: LCC ratio at the high setting.

### results.json
Everything the figures need: `meta`, `sizes` (the rows of `sizes.csv`), `mass_points` (the fields of
`figures.MassPoint` per family and method), `saving_points` (`figures.SavingPoint`), `cost_figures` (cumulative
curves, break-even years and initial cost breakdowns of the headline requirements, per family),
`envelopes` (N-M capacity envelopes of the headline compression requirements), `duplex_sweep`, `sensitivity`
(`primary` pair and `pairs`), `cost_headline` (the headline rows of `cost.csv` at base prices and 10 %) and
`fallback_counts`. `study.figure_inputs(results)` rebuilds the `figures` data objects from it.
