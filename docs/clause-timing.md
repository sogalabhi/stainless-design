# Time and tokens per step

Backend steps: engine, trace, API, tests, symbols, input help, README and plan rows. UI steps are marked "UI".
Tokens and tool calls are the totals each agent run reported; "+" means a run was interrupted and only the resumed part was reported.
Times are local (IST). Each clause is one commit on the branch `annex-b-complete`.

| Clause | Content | Start | End | Minutes | Tokens | Tool calls | Commit | Notes |
|---|---|---|---|---|---|---|---|---|
| B.6.3.1(2) | Formula B.18, interpolation for 0.2 < λ_LT ≤ 0.4 | 2026-11-28 17:34:49 | not recorded | – | – | – | e4e4938 | The session ended before the agent reported, and file times were reset afterwards, so the end time is lost |
| B.6.3.3 | Bending about an axis that is not one of symmetry | 2026-11-29 20:10:23 | 2026-11-29 20:23:05 | 12.7 | 221,563 | 68 | c796d3c |  |
| Detection | Custom-section type and symmetry (for B.6.3.3, B.6.4, Table B.2, B.2 scope) | 2026-11-29 20:26:04 | 2026-11-29 20:38:51 | 12.8 | 216,508 | 56 | 025d103 |  |
| Login | Shared-password login for the hosted demo (not a clause) | 2026-11-29 20:26:05 | 2026-11-29 20:31:26 | 5.4 | 81,027 | 37 | 400bf39 | Built in a separate worktree; merged with a fix for control characters in the redirect |
| B.6.4.1 | Combined loading, rectangular hollow sections (B.21–B.24) | 2026-11-29 20:43:35 | 2026-11-29 20:53:51 | 10.3 | 201,324 | 52 | 3c72e06 |  |
| B.6.4.2 | Combined loading, I-sections (B.25–B.27, B.23, B.24) | 2026-11-29 20:57:45 | 2026-11-29 21:10:05 | 12.3 | 187,367+ | 17+ | 2e1bd17 | interrupted by a session restart; active time about 12 min |
| SP 6(1) data | Section tables I–VI, 271 rows (reference data for the mild-steel comparison) | 2026-11-29 20:44:23 | 2026-11-29 21:01:30 | 17.1 | 300,130 | 132 | 9fed423 | Built in a separate worktree; included the switch from IS 808 |
| B.6.4.3 | Combined loading, circular hollow sections (B.28, B.29) | 2026-11-29 21:12:18 | 2026-11-29 21:35:30 | 20 | 158,886+ | 2+ | 7c4a4eb | interrupted by a usage limit; active time about 20 min |
| B.1–B.3 | Scope check, summary of resistances, decision path | 2026-11-29 21:39:24 | 2026-11-29 22:02:48 | 23.4 | 301,103 | 98 | 20c92ef |  |
| UI M0 | Web tests green for surviving code; legacy old-tab tests excluded | 2026-11-29 21:59:06 | 2026-11-29 22:05:00 | 5.9 | 49,025 | 13 | 16fbc42 | Built in a separate worktree, scope cut twice |
| UI mock 1 | Quick static mock of the final UI | 2026-11-29 22:05:16 | 2026-11-29 22:06:12 | 0.9 | 47,942 | 3 | – | docs/prototypes/workspace-mock.html, not committed |
| UI mock 2 | Richer mock (2×2 views, visual results, richer home) | 2026-11-29 22:10:14 | 2026-11-29 22:13:57 | 3.7 | 86,838 | 5 | – | same file; has the F·z/γ_M0 error noted in review |
| 7.4.3.5 | CSM strain limits for plastic zone analysis (7.7–7.12) | 2026-11-29 22:20:44 | 2026-11-29 22:29:13 | 8.5 | 115,889 | 34 | (this commit) |  |
