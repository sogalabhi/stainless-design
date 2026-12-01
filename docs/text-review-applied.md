# Text review: what was applied

Source: docs/text-review.md (35 findings). Nothing is committed. Each claim was checked against the standard text or the code before the edit.

| Id | Result | Note |
|---|---|---|
| T01 | applied | HelpPage.tsx: "It is off until you switch it on." Also fixed in docs/ui-v2-spec.md, ui-redesign-plan.md, ui-build-plan.md, ui-requirements.md. README and demo script were already right |
| T02 | applied | Checked: E and ν in 5.1.5(1), Ω = 15 in the NOTE of 7.4.3.5. HelpPage.tsx, Overview.tsx and README reworded |
| T03 | applied | build_paper.py 3.2(a) |
| T04 | needs the author | Claim is right (both plate branches are B.6; B.7 is the CHS curve), but the string is in apps/web/src/views/SlendernessView.tsx (line 16, comments 20 and 117), which another agent is editing. Change "(B.7)" to "(B.6)" there |
| T05 | applied | Checked B.6.3.1: no bracing requirement. explain/content.ts rewritten |
| T06 | applied | Template and report: "Case C, tension, is kept in the data but not drawn." |
| T07 | applied | Report section 6 and 7 describe the checks (17; 30 + 3 refusals; 41 + 3 refusals; no engine bug; one Class 4 hand error corrected; Formula 7.9 reading kept) |
| T08 | applied | Paper 5.1 cites the SCI tables [10] and says EN 1993-1-5:2024 was not available. Same in input_help.json, symbols.json, InputFields.tsx, Modules.tsx, examples.ts, README, report |
| T09 | applied | examples.ts label without the paper path; internal pointer kept as a code comment |
| T10 | applied | Abstract and 5.2: check against SCI Example 15, normal method against Examples 2, 3, 7 to 14 |
| T11 | applied | Both Help pages: "Compare with your own copies of IS 800 and EN 1993-1-4 before quoting ... No IS 800 number is calculated here." Test HelpPage.test.tsx updated |
| T12 | applied | Modules.tsx |
| T13 | applied | symbols.json (and web fixture copy); README symbols table unchanged and test_symbols green |
| T14 | applied | input_help.json area: "Type it, or leave it to be computed ..." |
| T15 | applied | input_help.json cStem; "the PDF" also removed from symbols.json (alpha) and README |
| T16 | applied | README "Not implemented" paragraph |
| T17 | applied | README paragraph replaced |
| T18 | applied | README status column now "implemented" (engine and API only where the website has no fields: 7.4.3.5, 9.1 and 9.2); dates and phases removed; old-UI sections replaced by a short description of the current workspace; layout and known limits updated |
| T19 | applied | BucklingBending.tsx heading "Structural steel (IS 800) against this tool". README comparison text removed with the old UI section. The Help topic "Why not IS 800" stays |
| T20 | applied | WhyNotIs800.tsx |
| T21 | applied | examples.ts source labels name the clause, the SCI example or "example only"; examples.test.ts updated |
| T22 | applied | Report limits: SCI Design Manual (4th ed.), Annex B refers to EN 1993-1-5:2024, 6.4.1 |
| T23 | skipped | The site does not show the SC210 label (it shows the Table 5.1 footnote b note, "250 used"). grades.json keeps strength_class because the code uses it; note: en_normal.py adds the footnote a (180 N/mm²) message to every SC210 grade, which is wrong for 1.4003 (footnote b). Author to decide |
| T24 | applied | k_σ removed from the "same in both editions" list in paper 5.2 and in the report |
| T25 | applied | Engine run for section A: Table 1, Table 2 and the text now 664.1, 564.5, 50.31, 543.8, 37.10, 42.12, A = 2848.42 mm². Sections B and C values already equal the engine (386.0 / 65.13; refused / 48.51) |
| T26 | needs the author | Engine and API offer the equilibrium method (CaseInputs.tsx); the Help sentence is about an inclined axis. Not verified; listed in the paper TODO |
| T27 | needs the author | "IS 800:2026" in study-spec.md cannot be confirmed here |
| T28 | applied in part | Question text now "How much compression ..."; the plain-language tab names Pull and Squeeze are the designed Explain names and are kept (tests assert them) |
| T29 | skipped | Low; style only |
| T30 | skipped | Low; 20 glossary entries, not trivial |
| T31 | skipped | Low; the comparison label needs a design decision |
| T32 | applied | Paper abstract, 3.3 and conclusions: "except the finite strip mode split" |
| T33 | applied | Paper 6.2: "The planned module follows ..." |
| T34 | needs the author | Licence AFL-3.0 and author name of the pyCUFSM port: check the package page |
| T35 | needs the author | References [1], [2], [6], [8], [11]: check against publisher pages |

Also done: README symbols table kept; paper built to 7 pages (docx and pdf copied to docs/paper); report rebuilt from its template with new sections 9 (how the numbers were checked) and 10 (use of AI tools); docs/paper/TODO-before-submission.md updated, including the unverified items of section 3 of the review.
