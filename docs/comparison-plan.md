# Plan: mild steel (IS 800) against stainless steel (EN 1993-1-4), for the same requirements

Status: decided 2026-11-29, building. Built after the CSM clauses, before the website redesign.

## 0. Decisions (user, 2026-11-29)

- **Output is for the ISSC paper and the talk deck, not the website.** A Python study (`src/stainless_csm/comparison/`,
  run as a script) writes tables and figures to `docs/comparison/`. No API routes, no UI.
- **Cross-section level first.** Member buckling (IS 800 and EN 1993-1-4, 8.3) is phase 2; every result is
  labelled "cross-section level: short or fully restrained members".
- **Stainless sections are the same SP 6(1) shapes** (I, channel, equal angle) made of stainless steel, so the
  comparison is like for like. A thickness-scaled variant answers "same load, less steel".
- **Cost data is gathered, not typed.** Indian rates (material, fabrication, protection, maintenance, discount
  rate) are collected from cited sources with date and retrieval link in `docs/comparison/cost-data.md`.
  The study uses low / base / high values and reports sensitivity; nothing is hidden in code.
- **Class 4 of the normal method waits for EN 1993-1-5:2024** (k_σ, ψ, 6.4.1). Classes 1 to 3 do not need it.
- Standing rule kept: every number cites its source; values the standards do not give are inputs of the study
  file, never silent defaults.

**Update 2026-11-30 (user): the mild steel against stainless comparison is not shown.** The study is built and kept
(`docs/comparison/results/`), but the paper, deck and report show the normal method against the CSM only. See
`docs/handoff.md`.

## 1. Why

The project's purpose (`docs/ui-redesign-plan.md`, section 0) is to show why stainless steel is worth
using. The most convincing evidence is a full design comparison for the same job: the same loads give a
mild-steel design and a stainless design, compared on section, weight and cost over the life of the
structure.

## 2. What is compared

For one set of requirements (design actions N_Ed, M_Ed, and later member length and restraints):

| Design | Standard | Method |
|---|---|---|
| Mild steel (e.g. E250 / Fe 410) | IS 800 (the edition the user supplies) | Classification and resistances of IS 800 |
| Stainless, normal method | EN 1993-1-4:2025, 7.5 and 8.2 | Classification, Class 4 effective widths (8.2.2(5) ρ, EN 1993-1-5 distribution) |
| Stainless, CSM | EN 1993-1-4:2025, Annex B | The engine as built |

Results side by side: the lightest section that carries the load in each design, its mass per metre,
the resistance and the reserve, and the clause behind every number.

## 3. Stages

1. **Stainless normal method (EN 1993-1-4, 7.5 and 8.2).** Classification of each plate (Tables 7.2 to
   7.4), the section class, tension, compression (A or A_eff), bending (W_pl, W_el or W_eff). Also gives
   M_c,Rd for B.18 and an answer for Class 4 sections the CSM refuses. Needs EN 1993-1-5 for the
   effective-width distribution.
2. **Mild steel to IS 800.** Classification and cross-section resistances with IS 800's own limits and
   partial factors. Needs the IS 800 PDF; section dimensions from IS 808 / SP 6(1) tables if a section
   catalogue is wanted.
3. **Sizing** (also brings back the old Explore "stocky vs slender" view, redesigned as a Compare view, as decided in the UI build plan). For each design, the lightest section from a list (catalogue sections for mild steel; for
   stainless the same shapes or a scaled family) that meets the load. Reuses the thickness-scaling search.
4. **Cost.** Initial cost = mass × price + fabrication + protection (paint or galvanising for mild steel,
   none for stainless). Life-cycle cost adds maintenance (repainting every N years) over the design life,
   discounted. Output: initial and life-cycle cost of each design and the break-even year.
   **Every price, interval, life and rate is a typed input with a source and date; nothing is built in.**
5. **Member buckling (phase 2).** Flexural and lateral–torsional buckling on both sides (IS 800, and
   EN 1993-1-4, 8.3), since real members are usually sized by buckling. Until then the comparison is
   labelled "cross-section level: short or fully restrained members".

## 4. Credibility rules

- Each standard's own partial factors and limits are used and named; the comparison says so.
- Cross-section-only results carry the label above; they do not claim member design.
- Durability, corrosion and maintenance advantages are cited text or typed inputs, not computed claims.
- The "comparison" pages are marked as outside the CSM scope.

## 5. Documents

Available in the user's Downloads (2026-11-29; licensed copies, never committed to the repo):
- **IS 800:2026** (Fourth Revision, October 2026, 198 pages, text layer). No stainless-steel design rules.
  Useful beyond design: clause 23 "Sustainable Steel Construction" (embodied carbon, life cycle) for the
  story.
- **SP 6(1):1964** (ISI Handbook for Structural Engineers, Part 1: Structural Steel Sections, reaffirmed
  2003): the section catalogue used for sizing (user's choice, 2026-11-29). Public.Resource.org RTI
  release, freely shareable. OCR text layer with errors, so Section A tables I–VI (beams, channels, equal
  and unequal angles, bulb angles, tee bars) are transcribed from the text, checked against the page
  images and by consistency tests, into `src/stainless_csm/data/sp6_1_sections.json`.
- IS 808:1989 is also in Downloads (a licensed scan without text); not used.

## 6. Needed from the user

- IS 800 PDF (the edition to use; the user mentioned IS 800:2026). Only IS 800:2007 is known without the
  document.
- EN 1993-1-5:2024 PDF (effective widths) and, if wanted later, EN 1993-1-1:2022.
- Section tables for mild steel (IS 808 or SP 6(1)) if catalogue sizing is wanted.
- Decision: cross-section level first, member buckling later (recommended), or both from the start.
