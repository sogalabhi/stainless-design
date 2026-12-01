# Demo video: script and shot list

For recording a screen capture with your own voice, to show the professor everything that was built. About 12 minutes in 13 parts. Read the lines in your own words; they are short on purpose. Every number quoted here is the value the program gives for the first example (Rolled I 200×100×5.6×8.5, 1.4301). Check each against the screen before you say it.

## Before recording

- Run it locally so no password is asked: `bash -c 'trap "kill 0" EXIT; .venv/bin/stainless-csm-api & cd apps/web && npm run build && npx vite preview --port 4173'`, then open http://localhost:4173. (The hosted copy needs the password set in Vercel first.)
- Browser window 1440 × 900, bookmarks bar hidden, zoom 100 %, Explain off (it is the default), clean storage (open DevTools, Application, clear site data) so Home shows no projects.
- Screen recorder at 1080p or higher, microphone check, quiet room. Record each part as its own clip; re-take only the part you stumble on.
- Keep the cursor slow. Pause one second after each click before you speak.

## Parts

| # | Part | Time | What to do on screen | What to say (own words) |
|---|---|---|---|---|
| 1 | Why this exists | 0:45 | Home page, scroll the right column: "Why stainless steel", "Why the continuous strength method" | Stainless steel has no sharp yield point and hardens strongly. Annex B of EN 1993-1-4:2025, the CSM, uses that. The standard is short but hard to follow, so this tool shows every step. The curve and the table here are calculated live by the engine for one section; nothing on this page is typed in. |
| 2 | Projects and examples | 0:45 | Point at the examples list. Open the "Where the values come from" line of one. Click "Open a copy" on the Rolled I. Show the project menu (rename, duplicate, export, delete). | Examples open as a copy, and every value shows its source. A project saves in the browser and can be exported and imported as a file. |
| 3 | Inputs, nothing pre-filled | 1:15 | Create a new empty project: fields show a dash. Pick a grade (Table 5.1 fills f_y, f_u, family), show "Strengths used" and the cold-formed option. Show the "?" help on one field. | Nothing is assumed. E, ν, γ_M0, Ω and k_σ come from you. A grade fills its strengths from Table 5.1 and they stay editable. Cold-formed sections can use the enhanced strengths of 5.1.2.3. Every input has a help text that says where it comes from. |
| 4 | Section and geometry window | 1:15 | Shape list (I, channel, T, angle, RHS, CHS). Open the section window: dimensions, flat widths c (red bands), centroid, plastic axis, shear centre; tick "Show" boxes. Then the properties table and "Edit as nodes and links". | Six shapes of Annex B from typed dimensions, drawn to scale. The red bands are the flat widths used in B.5; the value comes from the engine. Section properties are reference values; they enter a calculation only when I click Use. A drawn custom section is read automatically and its shape and symmetry are detected. |
| 5 | Tension | 1:15 | Open the Rolled I example, tab Tension. Result header, comparison bar, "How the rule was chosen". Strain · stress view: drag the load slider; point at hatching. Hover the Material view. | The headline is the CSM resistance with its clause; the bar compares it with the traditional A·f_y/γ_M0. The slider loads the section from zero to the strain limit; the hatched part is strength from strain hardening that traditional design ignores. Hovering the curve reads the stress and how many times the traditional stress it is. |
| 6 | Compression and slenderness | 1:15 | Tab Compression. Show the "How far it may strain" view: base curve, 0.68 and 1.60 lines, the cap, the dot. Then open Slender welded I from Home to show a smaller gain. Mention refusal above 1.60. | How far a section may strain depends on how slender its plates are. A stocky section reaches the cap; a slender one barely passes yield; above 1.60 the method does not apply and the tool says so. |
| 7 | Bending | 1:30 | Tab Bending: forces column with F_c, F_t, d_c, d_t and lever arm; drag the slider; open 3D and turn it. Open the unequal-flange example: neutral axis not at mid-depth (B.6.3.3). Show B.18 note. | The stress block gives two forces; the distance of each from the neutral axis and the lever arm are shown. For a section that is not symmetric about the axis, the neutral axis comes from equilibrium (B.6.3.3). Between λ_LT 0.2 and 0.4 the interpolation of B.18 uses M_c,Rd from 8.2.4, computed from the classification of the section. |
| 8 | Combined loading | 1:00 | Tab Combined with the RHS, the I and the CHS examples: interaction charts, the design point inside or outside, criterion value. Hover a curve. | B.6.4 is the one place with a verdict, and it is the Annex B criterion alone. The charts show the resistance curves and the load point; member buckling is not included. |
| 9 | The working | 1:00 | Open the bottom drawer: Decision path, Key values (click a row: it lights the quantity on the Material view), Full working (formula, numbers, source for each line). | Nothing is hidden. The decision path shows which rule was taken and why; the full working lists every step with the formula, the numbers and the clause. |
| 10 | Explain switch | 0:30 | Switch Explain on: tab names change to Pull, Squeeze, Bending, Squeeze + bending; why-lines appear. Switch off again. | For beginners the Explain switch gives plain names and a reason for each step. For experts it stays off. |
| 11 | Overview and print | 0:45 | Overview tab: inputs, resistances, scope checks, notes, working. Press Print and show the A4 preview. | One page report for the project, printable to PDF. |
| 12 | Help and limits | 0:45 | Help: topics, the concept diagrams, "What is not built". Resize the inputs column and drawer, hide the inputs. | Help explains overall buckling, local buckling and plastic bending with diagrams, and lists what is not built: finite strip σ_cr,cs, the mode split, the equilibrium axis for angles (a mid-distance approximation is used), member buckling and shear. |
| 13 | How the numbers were checked | 1:00 | Show the SCI Example 15 example (SHS 80×80×3.75) or the README test section. | The engine reproduces SCI Design Manual Example 15 (10.33 against 10.31 kN·m printed). The normal-method module reproduces Examples 2, 3 and 7 to 14. Separate runs derived B.5 to B.6.4 and 7.4.3.5 by hand from the standard and agreed to better than 1e-4 with two explained exceptions. There are over 2 400 automated tests. An AI assistant wrote most of the code; I set the scope and rules and reviewed the results. |

Closing (15 s): what it is for, where the code is, what is next (finite strip, member design, torsion).

## Features checklist: do not skip these

- Home: story with live figures, examples with sources, import and export
- Material: Table 5.1 grades, typed values, cold-formed f_ya and f_ua
- Six section shapes, geometry window, flat widths, properties with Use buttons, custom nodes and links with shape detection
- Per-field help and the waiting list of missing inputs
- Tension, compression, bending, combined; B.18 with M_c,Rd from 8.2.4; B.6.3.3 neutral axis; B.21 to B.29
- Result header with comparison bar and gain
- Views: strain·stress with forces, d_c, d_t and lever arm, 3D cut, Material curve, Slenderness curve, Interaction charts; hover on the charts; one load slider drives all
- Drawer: decision path, key values (click to highlight), full working
- Explain switch, Overview with print, Help with concept diagrams and the not-built list
- Resizable and hideable panels
- Checks: SCI Example 15, independent hand checks, automated tests
- Not built, stated plainly: finite strip, G/D/L/O split, angle equilibrium axis, member buckling, shear

## After recording

Join the clips in any editor (Kdenlive, DaVinci Resolve, or `ffmpeg -f concat`), add the title and part names as captions, and export 1080p mp4. If you want, I can record a silent screen capture of each part with the click path above (headless browser), so you only need to add your voice over it.
