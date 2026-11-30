# Study specification: mild steel (IS 800:2026) against stainless steel (EN 1993-1-4:2025)

Fixed 2026-11-30 with the user. Cross-section level only (short or fully restrained members); member buckling is
phase 2. Output is for the ISSC paper and the talk deck: tables, figures and a report, produced by scripts.
Every number in the results cites its clause or its row in `cost-data.md`.

## 1. Requirement and designs

One requirement (load case and level) gives one design per material. Each design picks its own lightest section;
sections are not the same across materials.

| Design | Standard | Material |
|---|---|---|
| Mild steel | IS 800:2026 | E250 (Fe 410), fy by thickness band from Table 1 |
| Stainless, normal method | EN 1993-1-4:2025, 7.5 and 8.2 | 1.4301, 1.4404 (fy 210), 1.4162 and 1.4462 (fy 450, Table 5.1 as in grades.json), gamma_M0 = 1.10, welded or fabricated sections: `fy` from the grade table, not the hot-rolled footnote value |
| Stainless, CSM | EN 1993-1-4:2025, Annex B | same grades, via the existing engine; only where B.2 scope holds, otherwise the normal-method result is used and the row says so |

## 2. Load cases (cross-section level)

| Case | Action | Levels |
|---|---|---|
| A | axial compression N_Ed | 200, 500, 1000, 1500, 2000 kN |
| B | major-axis bending M_Ed | 25, 50, 100, 200, 300 kN m |
| C | axial tension N_Ed | 200, 500, 1000, 1500, 2000 kN |
| D | combined: N_Ed with M_Ed = 0.1 m x N_Ed, major axis | N_Ed = 200, 500, 1000, 1500, 2000 kN |

Loads are design values (already factored); no load factors are applied by the study.

## 3. Section families

1. **Catalogue**: SP 6(1) rolled I (ISJB, ISLB, ISMB, ISWB, ISHB) and IS 4923 square and rectangular hollow
   sections. The same catalogue is searched for every material. Where no catalogue section passes, the row says
   "no catalogue section".
2. **Fabricated box from plate** (free thickness): a square or rectangular box D x B x t, D from 100 to 600 mm in
   10 mm steps, B/D in {0.5, 0.75, 1.0}, t from 3 to 25 mm in 1 mm steps (plate), lightest that passes, for each
   material. This is the "less steel" case and is used for stainless as the usual fabricated form.
   Geometric properties from the thin-walled formulas stated in the code (sharp corners; method stated in the
   write-up).

Excluded: channels and angles (not used for these cases), bulb angles, tees.

## 4. Grades for the cost cases

- Inland (ISO 12944 C3): mild steel painted; stainless 1.4301; also 1.4162 and 1.4462 at their own price.
- Coastal (ISO 12944 C5): mild steel painted (shorter interval) and, as a second variant, hot-dip galvanised;
  stainless 1.4404; also 1.4162 and 1.4462.

## 5. Cost model (all inputs from `docs/comparison/cost-data.md`, stored in `cost_inputs.json` with source ids)

- Initial cost = mass per metre x (material price + fabrication and erection) + protection (mild: paint per m2
  using the external surface area per metre from the section; or galvanising per kg).
- Life-cycle cost = initial + present value of maintenance over the design life (repaint intervals, inspection),
  discounted, with the escalation rates of the ISSDA example.
- Scenarios: low / base / high price set; discount rate 7.3 %, 10 %, 12 %; design life 50 and 100 years;
  environment inland and coastal.
- Outputs per requirement: initial cost, life-cycle cost, break-even year (first year the cumulative cost of
  stainless drops below mild steel, or "none within the life").
- Reconciliation: reproduce the NPV/initial cost ratios of the ISSDA Bridge Manual example (1.16 stainless,
  1.34 carbon steel at 50 years) with its own inputs in a test, within a stated tolerance.
- Cost of mass is per metre of member; results are per metre and per 10 m member.

## 6. Results to produce

- Per requirement and design: section, class, mass/m, resistance, utilisation, governing clause, surface area/m.
- Mass ratio stainless/mild per case and level; the CSM saving against the normal method.
- Initial and life-cycle cost, break-even years, sensitivity (price set, discount rate, life, environment).
- Figures (matplotlib, PNG 200 dpi and SVG, in `docs/comparison/figures/`): section sketches coloured by class;
  effective-width diagram of a Class 4 case; N-M capacity envelopes; mass against load; cost against time with
  break-even; sensitivity bars; class map against grade.
- Report: `docs/comparison/report.md`, `report.html` (figures embedded) and `report.pdf`, with worked-calculation
  traces for one example per design.

## 7. Limits stated in the report

Cross-section level only; combined N + M uses a linear interaction chosen by this study because EN 1993-1-1 is not
available; k_sigma from the SCI manual (2006 tables); IS 800 and EN flat widths per each standard's own rules;
catalogue plastic moduli of rolled I-sections from an idealised geometry; cost inputs gathered and dated, duplex
prices and the stainless fabrication multiplier are assumptions; not a design for construction.
