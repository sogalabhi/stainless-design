# Cost inputs used and their sources

Every number of the cost results comes from `src/stainless_csm/data/comparison_cost_inputs.json`, which cites `docs/comparison/cost-data.md` by source id (S1 ...). Inputs of category 'price' follow the low, base and high price set; the others stay at their value unless a run overrides them (the duplex sweep overrides `price_1_4462`, the sensitivity run overrides `paint_repaint_m2`). Percent inputs are in percent.

## Inputs

| Input id | Low | Base | High | Unit | Kind | Source | Note |
|---|---|---|---|---|---|---|---|
| `design_life` | 50 | 50 | 100 | years | sourced | S15 | 50 years, IS 875 Part 3 building class (S15); 100 years for bridges as in the ISSDA manual (S12). |
| `discount_rate` | 7.3 | 10 | 12 | % | sourced | S12 | Base 10% as used by the ISSDA bridge LCC (S12). Low 7.3% is the 10-year G-Sec yield, 7.29% on 27 Nov 2026 (S14); high 12% is IRC:SP:30 (S13). Nominal rates. |
| `esc_om` | 3 | 3 | 3 | %/yr | sourced | S12 | ISSDA ch. 12: escalation of O&M and inspection 3% per year. |
| `esc_painting` | 8 | 8 | 8 | %/yr | sourced | S12 | ISSDA ch. 12: escalation of the steel painting cost 8% per year. |
| `fab_erect_mild` | 18 | 22 | 25 | INR/kg | sourced | S8 | Labour only, fabrication and erection with one primer coat, 18-22-25 INR/kg. Added to the material price. The all-in vendor rate of 100 INR/kg (fab_erect_mild_all_in_reference) already contains the material and is not added. |
| `fab_multiplier_stainless` | 1.3 | 1.5 | 2.0 | ratio | assumption | S9 | No Indian source. Base-case table: 1.5 times mild steel labour. Basis cited: stainless welding labour 30-50% more plus pickling and passivation 15-25% (generic, US/global, vendor blogs). Applied to fab_erect_mild for every stainless grade; 1.5 x 22 = 33 INR/kg, where the base-case table says 'about 35'. |
| `galv_first_maintenance_coastal` | 10 | 15 | 20 | years | derived | S18 | 85 micron at the C5 loss rate of 4.2-8.4 micron/year (ISO 9223) gives 10-20 years; base 15 is the midpoint. cost-data.md gives 20-40 years for C4 only, so C5 is derived here, not quoted. |
| `galvanising_kg` | 18 | 25 | 35 | INR/kg | sourced | S10 | Hot-dip galvanising job work, coating only; cluster of listings, Connect2India average 25. |
| `inspection_interval_mild` | 5 | 5 | 5 | years | sourced | S12 | ISSDA ch. 12, every 5 years, first at year 5. |
| `inspection_interval_stainless` | 10 | 10 | 10 | years | sourced | S12 | ISSDA ch. 12, every 10 years, first at year 10. |
| `inspection_pct_mild` | 5 | 5 | 5 | % of initial cost | sourced | S12 | ISSDA ch. 12: inspection and repair of painted carbon steel, 5% of construction cost every 5 years. Applied also to galvanised mild steel (assumption: no separate figure exists). |
| `inspection_pct_stainless` | 3 | 3 | 3 | % of initial cost | sourced | S12 | ISSDA ch. 12: inspection and minor repair of stainless, 3% of construction cost every 10 years; no washing credit (S16 advises assuming no cleaning). |
| `issda_repaint_per_t` | 5500 | 5500 | 5500 | INR/t | sourced | S12 | ISSDA ch. 12: repaint cost at year-0 prices, escalating 8% per year. |
| `om_pct` | 1 | 1 | 1 | % of initial cost per year | sourced | S12 | ISSDA ch. 12: annual O&M, both materials, 1% of construction cost. |
| `paint_initial_m2` | 500 | 720 | 1000 | INR/m2 | sourced | S11 | Blast cleaning plus industrial paint on structure, Chennai listing 720 INR/m2; high from Vadodara PEB 95 INR/sq ft (about 1,020); the low end 500 is the researcher's rounding of 45 INR/sq ft listings, not a stated price. Single dated vendor listing, paint specification not stated. |
| `paint_repaint_m2` | 500 | 720 | 1000 | INR/m2 | sourced | S11 | cost-data.md section 5: repaint cost per m2 in India (structural, applied on site) 500-720-1000, 'as item 4 listings'. Year-0 prices; escalates at esc_painting. |
| `price_1_4162` | 370 | 450 | 550 | INR/kg | sourced | S6 | Vendor midpoint of 'lean duplex (2101 LDX)' 370-550 INR/kg; the page does not say 1.4162. cost-data.md flags it as the weakest data point (1.7-2.6 times the 304 mill benchmark); replace with a mill quote. |
| `price_1_4301` | 195 | 230 | 260 | INR/kg | assumption | S4 | Base-case table: BigMint 304 HR coil 213 INR/kg (S4) plus a plate extra that no source quantifies, set to 230; low 195 and high 260 from the dealer range of S5 (304 plate 2B, 180-260). |
| `price_1_4404` | 295 | 445 | 445 | INR/kg | sourced | S4 | BigMint 316 HR coil 445 INR/kg, Nov 2026, the only dated mill-level figure; low 295 from the dealer range of S5 (316/316L plate, 280-360), which cost-data.md says looks stale. |
| `price_1_4462` | 320 | 480 | 700 | INR/kg | sourced | S6 | Mid of vendor ranges: Sachiya 320-480 (S5), duplexsteel.in 450 (S7), Sanghvi 480-700 (S6); base 480 as in the base-case table. |
| `price_mild_e250` | 48 | 67 | 77 | INR/kg | sourced | S1 | BigMint plate assessment Nov 2026, 67,700 INR/t, base 67 as in the base-case table. Low 48 from heavy-section ex-works (S2, 47,200-47,800 INR/t), high 77 from JPC retail (S3, 76,940-78,830 INR/t). GST basis differs between the three and is not stated. |
| `repaint_first_year_coastal` | 8 | 15 | 25 | years | sourced | S12 | ISSDA manual ch. 12 (coastal Indian bridge, painted E350, IRC:24 coating system 4): first repaint at year 15; range 8-25 from the base-case table. |
| `repaint_first_year_inland` | 10 | 18 | 25 | years | assumption | S17 | Base-case table: inland C3 repaint interval 15-20 years, sensitivity 10-25, 'taken from ISO 12944 class ranges (vendor reading); flag as an assumption'. The midpoint 17.5 is rounded to 18 whole years. |
| `repaint_interval_coastal` | 5 | 5 | 5 | years | sourced | S12 | ISSDA manual ch. 12: then every 5 years (two coats of aluminium paint). The ISSDA repaint cost for this cycle is 5,500 INR/t (issda_repaint_per_t), much less than a full system at paint_repaint_m2; see the module docstring. |
| `repaint_interval_inland` | 10 | 18 | 25 | years | assumption | S17 | Interval after the first inland repaint: no source gives one, taken equal to the first repaint year (same 15-20 year class range). |

## Sources

- S1: BigMint, India HR plate prices (HR plate E250 Br, 20-40 mm, Delhi/Mumbai), week ended 17 Nov 2026. BigMint, Nov 2026. Reliability B. https://www.bigmint.co/insights/detail/india-hr-plate-prices-rise-w-o-w-across-key-regions-on-mill-led-hike-810498
- S4: BigMint, India leading stainless steel producer cuts coil prices second time in Nov26 (304 HR coil 213, 316 HR coil 445 INR/kg). BigMint, 25 Nov 2026. Reliability B. https://www.bigmint.co/insights/detail/india-leading-stainless-steel-producer-cuts-coil-prices-second-time-in-nov26-812639
- S6: Sanghvi, duplex steel price per kg (duplex 2205 480-700, lean duplex 2101 370-550, 2304). Sanghvi Enterprises, 2026, no date on page. Reliability C. https://www.sanghvient.com/duplex-steel-price-per-kg.html
- S8: iscodehub, structural steel fabrication rate analysis (labour-only fabrication and erection one primer coat 18-25 INR/kg; supply+fabricate+erect 85-110 INR/kg). iscodehub, 2025-26. Reliability C. https://www.iscodehub.com/rate-analysis/structural-steel-fabrication-rate-analysis
- S9: Northern Manufacturing, why stainless steel fabrication costs more (welding labour 30-50% more, pickling/passivation 15-25%; US/global basis, not Indian). Northern Manufacturing, not stated. Reliability C. https://northernmfg.com/why-stainless-steel-fabrication-costs-more/
- S10: Hot-dip galvanising job work 15-35 INR/kg: IndiaMART and TradeIndia listings, Nirmal Overseas guide, Connect2India average 25. IndiaMART / TradeIndia / Nirmal Overseas / Connect2India, 2025-26. Reliability C. https://nirmaloverseas.com/blog/hot-dip-galvanizing-india-process-benefits-plant-selection/
- S11: Blast cleaning and industrial paint on structure, 500-1,000 INR/m2 (IndiaMART listings, Chennai 720 INR/m2; Vadodara PEB 95 INR/sq ft). IndiaMART listings, 2025-26. Reliability C. https://www.indiamart.com
- S12: ISSDA Stainless Steel Bridge Design Manual, chapter 12 (30 m two-lane composite bridge, Q1 2023 Indian rates, 10% discount rate, IRC:24 Annex D coating system 4). Indian Stainless Steel Development Association (author Dr N. Bandyopadhyay), Q1 2023. Reliability B. https://www.stainlessindia.org/UploadPdf/e951e41b-7cf2-45a8-8281-6d237ac882f8.pdf
- S15: IS 875 (Part 3) 1987, wind loads (design life of buildings 50 years). Bureau of Indian Standards, 1987. Reliability A. https://archive.org/download/gov.in.is.875.3.1987/is.875.3.1987.pdf
- S17: Huili Coating, ISO 12944 C3 C4 C5 corrosion categories (durability class limits; first maintenance of C4/C5 systems 8-25 years). Huili Coating (vendor blog), Jan 2026. Reliability C. https://huilicoating.com/iso-12944-c3-c4-c5-corrosion-categories/
- S18: Galvanising thickness and zinc loss as summarised in cost-data.md section 4: IS 4759 / ISO 1461 about 85 micron for sections over 6 mm; ISO 9223 zinc loss C3 0.7-2.1, C4 2.1-4.2, C5 4.2-8.4 micron/year; about 40 years or more in C3 (ArcelorMittal), 20-40 years in C4 (secondary web sources, not read from the standards). secondary web sources via cost-data.md, 2025-26. Reliability C. see docs/comparison/cost-data.md section 4

The source lines with their dates and reliability keys are those of `docs/comparison/cost-data.md`.

