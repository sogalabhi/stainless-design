# SP 6(1):1964 section tables (reference data)

`src/stainless_csm/data/sp6_1_sections.json` holds the nominal dimensions, mass and
sectional properties from Section A, Tables I to VI of *SP 6(1):1964, ISI Handbook for
Structural Engineers, Part 1: Structural Steel Sections* (2nd revised edition, reaffirmed
2003). The values are nominal, exactly as printed, and are reference data for the
mild-steel comparison. They are not part of EN 1993-1-4.

## What is transcribed

| Table | Content | Rows |
|---|---|---|
| I | Beams: ISJB 4, ISLB 17, ISMB 14, ISWB 13, ISHB 17 | 65 |
| II | Channels: ISJC 5, ISLC 11, ISMC 11 | 27 |
| III | Equal angles, 19 sizes 20x20 to 200x200 | 72 |
| IV | Unequal angles, 18 sizes 30x20 to 200x150 | 65 |
| V | Bulb angles ISBA 100 to 300 | 19 |
| VI | Tee bars ISNT 8, ISHT 4, ISST 4, ISLT 3, ISJT 4 | 23 |

Every printed dimension and property column is included, with its unit in `header.tables`.
Not transcribed: the connection details (h1, h2, b1, C, g, g1, rivet size) on the facing
pages. The angle root and toe radii are printed once per size group and are repeated on
every row of the group. Designations repeat in the handbook (ISHB 150 three times, two
ISWB 600, two ISBA per size): rows keep the printed order and differ in `w`. The two ISWB
600 rows are both printed as "ISWB 600".

## How it was made and checked

1. `pdftotext` (the PDF has a noisy OCR layer) with word coordinates was used for a first
   draft, assigning words to columns by position and normalising the usual OCR confusions
   (I/l for 1, O for 0, S for 5, comma or dash for the decimal point, split thousands).
   Decimal places were restored from the fixed format of each column.
2. Every table page was rendered at 260 dpi and compared with the draft, strip by strip
   (all columns, all rows). Values that disagreed, or were absent in the OCR, were
   corrected from the image; doubtful ones were enlarged further.
   Roughly 150 cell values needed correction (including the OCR's frequent 0/8 and 3/8
   swaps and dropped decimal points); no row was dropped or added.
3. `tests/test_sp6_1_data.py` checks mass = 0.785 a (1.5 %), r = sqrt(I/a) for every printed
   pair (1 % plus rounding), Z = I / extreme-fibre distance (1.5 %, tee Zyy 2.5 %),
   centroid + extreme fibre = leg length for angles and bulb angles, Iuu + Ivv = Ixx + Iyy,
   geometry sanity, monotone order inside series, and hard-coded row counts. The tolerances
   are explained in the test file. These checks catch most digit errors, but not a 0 to 8
   confusion in a low-order digit, so the visual comparison in step 2 is what covers those.

## Uncertain values (null in the JSON)

- Table III, ISA 4040, t=3.0, `cxx`: smudged in the scan (1.08 would fit 4.00 - 2.92).
- Table III, ISA 110110, t=8.0, `Ixy`: smudged, looks like 115.1; not accepted.
- Table IV, ISA 200150, t=18.0, `tan_alpha`: blank in the print.

## Suspected misprints in the handbook (kept as printed, exempt in the test)

- Table I, ISHB 150 (w=30.6 and 34.6): Zyy 60.2 and 63.2, but Iyy/(b/2) gives 61.4 and 66.0.
- Table I, ISHB 400 (w=82.2): Zxx 1444.2, Ixx/(h/2) gives 1441.2.
- Table IV, ISA 6040 t=8: Iyy printed 8.0; ryy, Zyy and the invariant imply about 8.8.
- Table IV, ISA 10065 t=8: cyy 1.55 + eyy 4.93 = 6.48 (6.50 expected).
- Table V, ISBA 175 (w=23.3): Iuu printed 1288.0; ruu and the invariant imply about 1228.
- Table V, ISBA 300 (w=47.5): cxx 15.02 + exx 15.02 = 30.04 (30.00 expected).

Values that look odd but are consistent as printed: ISLB 225 has a smaller Iyy than ISLB 200.

## Licence note

The data were transcribed from the Public.Resource.org RTI release of the handbook,
which is freely shareable. The PDF and the page images are not part of the repository.
