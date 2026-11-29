# Presentation plan: content only (no slides yet)

Status: plan for review, 2026-11-29. The real deck is made after the content is agreed.

**Audience and format (user, 2026-11-29):** the ISSC 2027 talk (researchers and practising engineers,
about 15 minutes, 14 slides plus backups); a **.pptx file**; a **live demo** on slides 8 and 9, with still
screenshots on those slides as the fallback.

**The message in one line:** stainless steel is stronger than traditional design gives it credit for; the
Continuous Strength Method recovers that strength safely, and our tool makes the method easy to use,
check and see. Open source is the bonus.

**Rules:** every number on a slide comes from the engine (with its clause) or a cited source; one idea per
slide; figures from the app, large; little text.

## Slides

| # | Slide | Content | Visual |
|---|---|---|---|
| 1 | Title | Project title, authors (Abhijith Sogal, J. Vijaya Vengadesh Kumar), NITK Surathkal, venue and date | Clean title with one app image |
| 2 | Why we did this | Stainless steel is used less than it could be: unfamiliar rules, long calculations, conservative designs. Our aim: remove the entry barrier | Three short barriers, one line each |
| 3 | The material is different | No yield plateau; it keeps getting stronger as it strains (B.4 model) | True-scale B.4 curve against the flat elastic–perfectly plastic line, gap shaded |
| 4 | Traditional design wastes it | Capping at yield ignores the hardening. For our example section: +22 % in tension, +19 % in bending above M_pl | Big numbers beside the shaded gap |
| 5 | The CSM gives it back, safely | Slenderness → strain limit (base curve) → stress from the curve → resistance; now Annex B of EN 1993-1-4:2025 | One flow diagram linking the base curve and the material curve |
| 6 | Why it is still hard to use | A long chain of steps, inputs from outside the annex, spreadsheets that hide the reasoning, closed software | The chain of steps drawn as a long path |
| 7 | Our tool | One workspace: inputs, the section, results, the full working with clauses | Screenshot of the workspace |
| 8 | See the section strain | The Section Stage: strain, stress, hardening and forces from zero to the strain limit | Short animation or GIF of the slider |
| 9 | See the member | The 3D cut: the member deforms, arrows press and pull | 3D screenshot or clip |
| 10 | Stocky against slender | Sections A, B, C: gains for stocky, protection for slender (B.15, B.19), refusal when too slender | Table 3 as a bar chart |
| 11 | Same load, less steel | The thinnest section that carries the load with the CSM against the yield-based reference: X % less material (needs the planned feature, or is dropped) | Two section outlines side by side with the saving |
| 12 | Why you can trust it | No hidden defaults, every step cites its clause or source, 950+ automated tests, textbook checks | The working panel with sources highlighted |
| 13 | Complete CSM coverage | Every CSM clause of EN 1993-1-4:2025 (Annex B and 7.4.3.5) | Coverage table, all done |
| 14 | Open source: the cherry on top | Free to use, open to inspect, easy to extend; the code is written for newcomers; invitation to contribute | GitHub link and QR code |
| 15 | Try it | The demo link (login for the hosted version, or clone and run locally), contact e-mails | QR code to the demo |

**Backups:** the formulas (B.4, B.6, B.15–B.20), the architecture diagram, the roadmap (website
redesign, PDF report, torsion and lateral–torsional slenderness after Rajagopalan, desktop app), and the
B.6.3.3 neutral axis for unsymmetric sections.

## Depends on

- Slides 7 to 9 and 12 look best with the redesigned workspace; with today's site they use the current
  screenshots.
- Slide 11 needs the "same load, less steel" feature (planned after the clauses), or it is dropped.
- Slide 13 is true once every clause is in.

## To decide

- Whether slide 11 stays (it needs the "same load, less steel" feature).
- When to build the deck: after the website redesign, so the screenshots and the live demo show the final
  workspace.
