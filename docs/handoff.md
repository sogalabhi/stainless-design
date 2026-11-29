# Hand-off (2026-11-29, end of session)

Read this first in a new session. Then `git log --oneline -15` on branch `annex-b-complete`.

## Where things stand

- **Branch `annex-b-complete`** (not merged to `main`, not pushed). One commit per step; times, tokens and
  tool calls per step in `docs/clause-timing.md`.
- **Backend: every CSM clause of EN 1993-1-4:2025 is built except the finite strip route.**
  - B.4–B.6 (tension, compression, bending incl. B.18 and B.6.3.3, combined B.6.4.1–B.6.4.3), B.1–B.3 (scope,
    summary, decision paths), custom-section detection, login for the hosted demo.
  - Validated against SCI Design Manual Example 15 (`tests/test_validation_sci.py`).
  - SP 6(1) section tables in `src/stainless_csm/data/sp6_1_sections.json` (for the later comparison).
  - **7.4.3.5** (CSM strain limits for plastic zone analysis) was started by an agent at the end of this
    session. If it is not committed: check `git status`; its work sits uncommitted in the tree. Then the
    follow-up below.
  - **Deferred by the user:** B.5.2(2) finite strip (spec in `plan.md` section 4g).
- **Website:** UI M0 done (web tests green for code that survives). The redesign is next.
- **Tests:** about 1,257 engine tests + 449 web tests pass.

## Next steps, in order

1. **Finish 7.4.3.5:** review and commit; then a **Haiku** agent adds its glossary entries
   (`src/stainless_csm/data/symbols.json`, then `uv run python -m stainless_csm.symbols`), input help
   (`input_help.json` + `tests/test_input_help.py` DOCK_KEYS), the README coverage row and the `plan.md` rows,
   from the 7.4.3.5 agent's list of new symbols and fields.
2. **Mild steel vs stainless comparison** (`docs/comparison-plan.md`), **before the UI** (user, 2026-11-29). Needs the
   EN 1993-1-5 PDF in ~/Downloads (for Class 4 effective widths of the stainless normal method); IS 800:2026 and
   SP 6(1) are already there. Decide with the user first: cross-section level first (member buckling later,
   recommended), and the cost inputs (prices, coating, maintenance interval, design life, discount rate: all typed).
3. **UI M1–M6** per `docs/ui-build-plan.md` (Sonnet builds, Opus plans and reviews; stop for the user's
   review after M3). **Open question for the user first:** is the visual reference the AI-generated design
   the user is getting from `docs/ui-requirements.md`, or our mock `docs/prototypes/workspace-mock.html`
   (which still has an engineering error: it shows M_csm,c,Rd as F·z/γ_M0)?
4. Paper (`docs/paper/`, on hold) and the ISSC talk deck (`docs/presentation-plan.md`).

## Plans and decisions (all in the repo)

| File | What |
|---|---|
| `plan.md` | Annex B plan; section 8 readings of the standard; section 9 decisions |
| `docs/ui-redesign-plan.md` | why the website is redesigned; the story; explaining clauses |
| `docs/ui-build-plan.md` | how: architecture, milestones M0–M6, skills to use, "not AI-looking" rules |
| `docs/ui-requirements.md` | standalone UI brief (screens, every field, states, sample data) for any designer or AI |
| `docs/comparison-plan.md` | mild steel (IS 800:2026) against stainless; SP 6(1) catalogue |
| `docs/presentation-plan.md` | ISSC 2027 talk deck plan (.pptx, live demo) |
| `docs/clause-timing.md` | time, tokens, tool calls per step |
| `docs/paper/` | ISSC 2027 paper (untracked; on hold) |

## Working rules (the user's)

- Sonnet agents build; Opus plans and reviews; Haiku for mechanical edits; medium effort for routine steps.
- Tight briefs: exact files only, never generated files (`apps/web/openapi.json`, `src/api/schema.d.ts`),
  targeted tests while working, the full suite once.
- Every step logs start/end; record each agent's tokens and tool calls from its completion notice.
- Standing rule: values not in EN 1993-1-4 are typed inputs, never defaulted; every number cites its source.
- Never commit the standards' PDFs (EN, IS, SCI, SP 6(1)) or `submissionGuidelines.docx`.
