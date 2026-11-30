# Hand-off (2026-11-30, mid-session, usage limit near)

Read this first in a new session. Then `git log --oneline -25` on branch `annex-b-complete` (not merged, not pushed).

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

- **Backend:** every CSM clause of EN 1993-1-4:2025 is built except the finite strip route (deferred). 7.4.3.5 is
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
