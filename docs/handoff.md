# Hand-off (2026-11-30, mid-session, usage limit near)

Read this first in a new session. Then `git log --oneline -25` on branch `annex-b-complete` (not merged, not pushed).

## STATUS 2026-11-30 evening (agents stopped, session limit reached): finishing the CSM engine

Plan and order: `docs/csm-completion-plan.md` (revised order table). Audit: `docs/csm-audit.md`. Last commit `c9e2d9c`.

| Step | State |
|---|---|
| 0 Audit | done (9b52468). All printed Annex B formulas built; gaps G1 to G7 (G8 is outside the standard) |
| 1 G4 9.2 deflection, G6 W_el per fibre, G7 E=191 000 note and L_b,cs averaging, N=0 biaxial tests | done (f9ea69e) |
| 2 pyCUFSM spike | done (9b2392d): signature curve passes every target; cFSM mode split FAILS. **User chose option A**: signature curve only, no G/D/L/O shares |
| 6a Finite strip engine (`src/stainless_csm/buckling/`) | done (6d6f089): sigma_cr,cs = first local-scale minimum, local scale = half-wavelength up to 3 x the largest plate width; not yet wired into services/API |
| 3 Review items | done (c9e2d9c); open questions in `docs/csm-review-items.md`, defaults taken (no change) |
| 4 **G5** M_c,Rd from 8.2.4 for B.18 (move classification and effective widths from `comparison/en_normal.py` into the main package, keep the comparison tests green) and **G3** cold-formed f_ya, f_ua (5.1.2.3 Tables 5.3, 5.4) | **NOT DONE**: agent abbfee4774d7e6dc7 was stopped by the limit; it left no tracked changes. Restart from the brief in this session's history (see csm-completion-plan.md) |
| 5 **G2** equilibrium axis for angles (B.6.3.3(3)) | not started |
| 6b Wire the finite strip into services and API (`SigmaCrSource.FINITE_STRIP` in `csm/slenderness.py`, a `finite_strip` route for B.5, B.6.2, B.6.3; map `buckling.LoadCase` to `BendingAxis`) | done 2026-12-31: `geometry.sigma_cr_method` / `strip_case`, `slenderness.signature` in the responses; web: Section step choice, Signature curve chart. No separate `POST /api/v1/buckling` (the curve rides on the B.5 responses) |
| 7 Independent checks, three runs (B.6.1/B.6.2, B.6.3, B.6.4 + 7.4.3.5), then fixes. Fresh agent works from the standard WITHOUT opening the engine, as done for IS 800 (`docs/comparison/is800-independent-check.md`). Also test the T-section compression minimum (318 mm) which may be flexural-torsional | not started |
| 8 Regenerate `apps/web/openapi.json` and `src/api/schema.d.ts` (`src/stainless_csm/api/export_openapi.py`, then the web typegen), full suite, merge to main (push only if asked) | not started; generated files are stale since 7.4.3.5/deflection/G6/G7 |

### The ISSC paper update (agent a92287edcde5ebcbf, stopped; docs/paper is untracked, may be half edited)
The user asked: remove the clause-coverage table and state Annex B is implemented as a whole (it will be true after
steps 4 to 7); assume the web UI is done; rewrite "Planned development" as "Future work" (mode split of the finite
strip, CSM member design 8.3, desktop version, EN 1993-1-5:2024 verification); add a short normal-method against CSM
results subsection (best-of and pure CSM, count of fall-backs); validation text with SCI Examples 15 and 2, 3, 7-14;
no mild steel and no cost results; write `docs/paper/TODO-before-submission.md`. Check `git status docs/paper` and the
built docx/pdf before restarting; the build is `docs/paper/build_paper.py` with the template `submissionGuidelines.docx`
(root, untracked, never commit).

### Normal method against CSM report (for paper and deck)
Results exist in `docs/comparison/results/`. To do after the engine is finished: regenerate figures (the cost and
mild steel ones dropped), add new figures: signature curve with the plate-route value (B.9 139.5 against finite strip
209.2 N/mm2 for the 300x200x4x6 I-section), CSM interaction curve against the 8.2.9 normal-method envelope, secant
modulus against stress (9.1, 9.2); validation page; limits (finite strip has no mode split).

### Environment notes
`pycufsm==0.2.0` needs `numpy<2.4` (pinned). The `markdown` package was removed from the venv by `uv sync`; reinstall
with `uv pip install markdown` before building HTML reports. matplotlib is in the `study` extra.

## DECISION (user, 2026-11-30, later): what is shown

**The mild steel against stainless comparison is NOT shown** (paper, deck, report). The results say stainless is not
cheaper in general, and the cost basis decides the answer. The code, data and results stay in the repo
(`docs/comparison/results/`, cost data), marked "not for presentation".
**What is shown: the normal method against the CSM** (EN 1993-1-4:2025, 8.2 against Annex B), for the same sections
and loads: mass and resistance saving, where it comes from (strain hardening, stocky sections), where it vanishes
(slender sections, the 24 of 160 fall-back rows, pure CSM heavier than the normal method in some duplex cases).
So remaining work 1 to 4 below changes: the report and figures cover normal vs CSM only (mass vs load with the CSM
dotted lines, saving vs slenderness, class sketches, N-M envelopes, one worked calculation per method, the fall-back
note, limits). Drop the cost figures, the mild-steel curves, and the duplex price sweep from the report. A mild steel
comparison may return later as a separate topic; do not delete anything.

## Where things stand

- **Backend:** every CSM clause of EN 1993-1-4:2025 is built, the finite strip route of B.5.2(2) included (no G/D/L/O split). 7.4.3.5 is
  committed with its glossary, input help and README rows. About 1,300 engine tests, 450 web tests.
- **Comparison, mild steel (IS 800:2026) against stainless (EN 1993-1-4:2025)** is for the paper and the deck only:
  no UI, no API. Decisions in `docs/comparison-plan.md` section 0, full spec in `docs/comparison/study-spec.md`.
  Cross-section level only (member buckling is phase 2).

### Built and committed (all in `src/stainless_csm/comparison/`, tests in `tests/test_comparison_*.py`)

| Module | What | Check |
|---|---|---|
| `sections.py` | SP 6(1) rolled I, channel, angle; IS 4923 SHS/RHS (data in `data/is4923_sections.json`) | data consistency tests |
| `is800.py` | IS 800:2026 classification, resistances, combined | independent hand check, nine cases (`docs/comparison/is800-independent-check.md`) |
| `en_normal.py` | EN 1993-1-4:2025 7.5, 8.2 incl. Class 4; N+M by EN 1993-1-1:2022 8.2.9 | SCI Design Manual Examples 2, 3, 7-14 (`docs/comparison/sci-validation.pdf`) |
| `csm_design.py` | CSM through the engine; "better of CSM and normal method" with the fall-back flagged | engine validated earlier against SCI Example 15 |
| `design.py` | `Requirement`, `evaluate`, catalogue and plate-box searches, N-M envelopes | hand sanity |
| `cost.py` + `data/comparison_cost_inputs.json` | initial and life-cycle cost, break-even | ISSDA Bridge Manual ch. 12 example (within 1 to 2 %) |
| `figures.py` | eleven figures (PNG + SVG) | smoke tests, viewed |

Cost data with sources: `docs/comparison/cost-data.md` and `.pdf` (sent to the professor). Duplex prices are vendor
ranges only, no mill quote (the user will not request quotes): report duplex as a price sweep.

### In progress when this note was written (uncommitted)

- `src/stainless_csm/comparison/study.py` (agent a99ddade12661dd06, Sonnet, resume it with SendMessage): the run
  script. `python -m stainless_csm.comparison.study` should write `docs/comparison/results/` (sizes, mass summary,
  cost, duplex sweep, sensitivity, `results.json`, README). It had no tests and no results yet. It started before the
  8.2.9 commit, so rerun it once on the committed code. Check `git status` first.

## Remaining, in order

1. Finish and review the run script; one clean full run; commit code and results.
2. Review the numbers for engineering sense (mass ratio against the strength ratio 250/450 = 0.56 for duplex, CSM gain
   against the normal method, break-even years inland and coastal, the 20 of 160 fall-back rows). Do not claim
   anything before this.
3. Regenerate the figures (`python -m stainless_csm.comparison.figures`, about 90 s) into `docs/comparison/figures/`
   (not yet committed; 4.8 MB).
4. Report: `docs/comparison/report.md`, `report.html` (figures embedded), `report.pdf` (wkhtmltopdf), with one worked
   calculation per design (use the traces), the CSM fall-back note, the limits below, and `method.md`.
   Build the PDF with wkhtmltopdf as in `docs/comparison/cost-data.html` (see `/tmp` scratch script idea: markdown
   module is installed in the venv).
5. Log time and tokens for every comparison step in `docs/clause-timing.md` (not yet done; use the commit times).
6. Full test suite once.
7. Then: phase 2 member buckling (EN 1993-1-4 8.3 and EN 1993-1-1:2022 8.3.3 in Downloads, IS 800 member clauses), UI
   (`docs/ui-build-plan.md`), paper (`docs/paper/`), deck (`docs/presentation-plan.md`).

## Decisions made this session (user)

- Same requirement for every material; each design picks its own lightest section (catalogue and a plate-box search).
- CSM fall-back: option C. Sizing uses the better of CSM and the normal method; pure CSM is reported next to it,
  with a column marking each fall-back row and a count.
- Case C (tension) equals case A at cross-section level; keep in the CSV, drop from the figures.
- Both environments (inland, coastal), 50 and 100 years, three discount rates, low/base/high prices.
- 1.4301 and 1.4404 give the same sections (fy 210); only the price differs. 1.4162 and 1.4462 likewise (fy 450).

## Limits to state in the report

Cross-section level only; k_sigma from the SCI manual (2006 tables), EN 1993-1-5 not available; IS 800 Table 2 has no
internal-flange row for hollow sections (web row borrowed, a reading); catalogue W_pl of rolled sections is from an
idealised geometry (area within 4 %); the stainless fabrication multiplier (1.5 x labour) and duplex prices are
assumptions or vendor ranges; the coastal repaint cost basis and the galvanised life (15 years, derived) swing the
coastal result; shear interaction, channel N+M and minor-axis N+M are not implemented; the 2025 welded rho is stricter
than the 2006 one so welded stainless Class 4 results are heavier than a 2006 calculation would give.

## Plans and decisions (all in the repo)

| File | What |
|---|---|
| `plan.md` | Annex B plan; section 8 readings; section 9 decisions |
| `docs/comparison-plan.md`, `docs/comparison/study-spec.md` | the comparison: decisions and spec |
| `docs/ui-redesign-plan.md`, `docs/ui-build-plan.md`, `docs/ui-requirements.md` | website redesign (after the comparison) |
| `docs/presentation-plan.md` | ISSC 2027 talk deck |
| `docs/clause-timing.md` | time, tokens, tool calls per step (comparison steps still to add) |
| `docs/paper/` | ISSC 2027 paper (untracked; on hold) |

## Working rules (the user's)

- Sonnet agents build, Opus plans and reviews, Haiku for mechanical edits; medium or high effort as stated per task.
- Tight briefs, never generated files (`apps/web/openapi.json`, `src/api/schema.d.ts`), targeted tests while working.
- Standing rule: values not in the standards are typed inputs or cited data, never silent defaults; every number cites
  its source.
- Never commit the standards' PDFs (EN, IS, SCI, SP 6(1), IS 4923) or `submissionGuidelines.docx`.
- The user's 5-hour usage limit was nearly used up on 2026-11-30 around 12:45: spawn agents sparingly.
