# Plan: finish the CSM engine (backend only; the website comes later)

Written 2026-11-30. Scope: EN 1993-1-4:2025 Annex B and the clauses that use the CSM. Rules as always: every value
not in the standard is a typed input or a cited source; every number names its clause; one commit per step; time
and tokens in `docs/clause-timing.md`.

## What is left in the engine (first draft; the order below supersedes it)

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

## Order (revised 2026-11-30 after the audit, `docs/csm-audit.md`)

Gaps are G1 finite strip, G2 angle equilibrium axis, G3 f_ya/f_ua (5.1.2.3), G4 9.2 deflection, G5 M_c,Rd for B.18,
G6 W_el per fibre, G7 E = 191 000 and L_b,cs note. G8 (N+M for channel, T, angle) is not in the standard: no work.
Biaxial bending is already in the standard and built for RHS and I (B.23, B.24); CHS resultant is a labelled choice.

| Step | What | Why this place |
|---|---|---|
| 0 | Audit: done (9b52468) | |
| 1 | Quick wins G4, G6, G7 and the N = 0 biaxial test | small, independent; running |
| 2 | Finite strip spike (pyCUFSM go / no-go), new files only | a go/no-go decision, so do it early; it touches no engine file the others edit |
| 3 | Review items: flat widths (channel web, T flange), C1 eps_u stress reading, M_el/M_pl citation, EPP yield strain, two wrong working lines | these may change numbers that feed lambda_p,cs, so settle them before the finite strip route and before any independent check |
| 4 | G5 (M_c,Rd from 8.2.4 reusing comparison/en_normal.py) and G3 (cold-formed f_ya, f_ua) | independent of 5 and 6 |
| 5 | G2 equilibrium axis for angles | after 3, because it uses the same neutral-axis code |
| 6 | Finite strip engine and API (G1) | needs the spike result and the settled flat widths |
| 7 | Independent checks, three runs (B.6.1/B.6.2, B.6.3, B.6.4 and 7.4.3.5), then fixes for anything found | last, so they test the final code once |
| 8 | Regenerate openapi.json and schema.d.ts, full suite, merge to main (push only if asked) | |

Each step: engine, trace, service, route, tests, glossary, input help, README and plan rows, one commit, time and tokens
logged. Estimate from clause-timing.md: 8 to 23 minutes per step; about 3 to 4 hours of agent time in all.

## Decision on the finite strip (user, 2026-11-30): option A

The spike (`docs/pycufsm-spike.md`) passed every signature-curve target but pyCUFSM 0.2.0's cFSM mode split failed
(errors at three-strip junctions, no distortional modes, errors for T and angle, garbage for the closed tube). So the
finite strip route is built on the **signature curve only**: sigma_cr,cs is the first local minimum, identified by its
half-wavelength against the plate widths (rule tested on the spike sections). **No G/D/L/O shares and no mode
pictures for now**; the limit is stated in the results. Own cFSM or a patched pyCUFSM stay as a later option.
Pins: `pycufsm==0.2.0`, `numpy<2.4`.

## Decisions needed from you

- Finite strip: go ahead with pyCUFSM as decided on 2026-10-21 (spike first)? Needs `pycufsm==0.2.0`, numpy and SciPy
  as dependencies and its licence line in the README.
- Biaxial bending: build only if the standard has a clause for it (recommended).
- Member buckling (EN 1993-1-4 8.3) is not part of the CSM engine; it stays a separate optional phase.
