# Plan: finish the CSM engine (backend only; the website comes later)

Written 2026-11-30. Scope: EN 1993-1-4:2025 Annex B and the clauses that use the CSM. Rules as always: every value
not in the standard is a typed input or a cited source; every number names its clause; one commit per step; time
and tokens in `docs/clause-timing.md`.

## What is left in the engine

| # | Item | Size | Model |
|---|---|---|---|
| 1 | Audit: what Annex B and 7.x still contain that is not built (biaxial formulas, other sections, 9.2) | small | Opus reads the standard against the coverage table |
| 2 | **Finite strip, B.5.2(2)** (`buckling/`, `plan.md` 4g): spike, solver wrapper, strip model of the five templates, signature curve, cFSM mode shares, sigma_cr,cs rule, `finite_strip` route for B.5, B.6.2, B.6.3, `POST /api/v1/buckling` | large, three steps | Opus spike and rule, Sonnet engine, Haiku API boilerplate |
| 3 | **Serviceability deflection, clause 9.2** (Formulae 9.1, 9.2, Table 9.1, which 7.4.3.5 already loads) | small | Sonnet |
| 4 | **Biaxial bending (N, My, Mz)**: only if the audit finds a clause for it; otherwise it is outside Annex B and is decided separately (stage equilibrium solver exists) | medium or none | decided after the audit |
| 5 | **Review items** marked unsure: flat widths of the channel web and T-section flange (by analogy), the stress at C1 eps_u from the hardening line, the M_el and M_pl citation, the yield strain of the elastic-perfectly-plastic comparison, two working lines with a wrong substitution | small | Opus decides, Haiku edits |
| 6 | **Independent checks** (as done for IS 800): a fresh agent computes B.6.2, B.6.3 and B.6.4 cases by hand from the standard without reading the engine, then compares. Today only SCI Example 15 validates the engine | three small steps | Sonnet, high effort |
| 7 | Glossary, input help, README and plan rows for each new item | small each | Haiku |
| 8 | Full test suite, merge `annex-b-complete` into `main` | small | Opus |

## Order and estimates (from clause-timing.md: 8 to 23 minutes per clause step)

1. Audit (Opus, about 20 minutes of reading).
2. Review items (item 5) and deflection (item 3): quick wins, one commit each.
3. Finite strip: spike (stop and report if pyCUFSM fails), engine, service and API. Roughly three agent runs.
4. Independent checks (item 6), then fixes for anything they find.
5. Biaxial, if the audit says it is in the standard.
6. Docs rows, full suite, merge.

## Decisions needed from you

- Finite strip: go ahead with pyCUFSM as decided on 2026-10-21 (spike first)? Needs `pycufsm==0.2.0`, numpy and SciPy
  as dependencies and its licence line in the README.
- Biaxial bending: build only if the standard has a clause for it (recommended).
- Member buckling (EN 1993-1-4 8.3) is not part of the CSM engine; it stays a separate optional phase.
