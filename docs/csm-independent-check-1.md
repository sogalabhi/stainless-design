# Independent hand check 1: CSM slenderness, tension and compression (EN 1993-1-4:2025 Annex B)

Scope: B.5 (cross-section slenderness lambda_p,cs from B.8 to B.11, base curves B.6 and B.7), B.6.1
(tension, B.12 to B.14), B.6.2 (compression, B.15 to B.17), the material model of B.4 (B.4, B.5, Table B.1)
and the B.3(3) substitution of the average yield and ultimate strengths of cold-formed sections
(5.1.2.3, Tables 5.3 and 5.4). Section shapes: welded I, SHS, CHS, channel, T, equal angle. Grades:
1.4301 (austenitic), 1.4462 (duplex), 1.4003 (ferritic). Bending (B.6.3) and combined loading (B.6.4)
are not in this check.

Method. Step 1 was done from the text of EN 1993-1-4:2025 (the extracted text, and page images where the
text was garbled: Tables 5.3, 7.2, 7.3, 7.4 and Formulae B.6, B.7) and the plain section dimensions only,
with a scratch script of plain arithmetic (python, no imports from `stainless_csm`). Nothing under
`src/stainless_csm/` was opened, and no test that calls the engine was opened, until every Step 1 number
was written into this file. Step 2 (second half of this file) calls the engine and compares, including
the intermediate values of the engine's trace. The test file `tests/test_independent_csm_axial.py`
hard-codes the Step 1 numbers.

Units: mm, N, MPa; resistances in kN. gamma_M0 = 1.10 (8.1 Note), E = 200 000 MPa and nu = 0.30 (5.1.5(1)),
Omega = 15 (7.4.3.5 Note, "The value of Omega is 15 unless the National Annex gives a different value").

## 0. Readings and ambiguities (Step 1)

| # | Point | Reading used |
|---|---|---|
| R1 | Which sigma_cr,cs. B.5.2(2) allows numerical methods or analytical expressions in [9]; B.5.2(3) allows the plate value "conservatively". | The hand values use B.5.2(3) only: sigma_cr,cs = min over plates of sigma_cr,p from B.9 (simply supported plates, no plate-to-plate restraint). A numerical (finite strip) value would be higher for every case where two plates interact (I, channel, T), so the hand lambda is an upper bound on the full-section lambda. The engine may legitimately differ. |
| R2 | k_sigma. B.9 refers to EN 1993-1-5:2024, 6.4.1, which is not in the extracted text. | Classical values for uniform compression (psi = 1): internal element 4.0; outstand with the free edge at the tip 0.43. These are the values of EN 1993-1-5:2006 Tables 4.1 and 4.2 and are what the 2024 edition is understood to keep; they could not be checked against the 2024 text. Table 7.3 and 8.2.2(5) also point to "k_sigma, see EN 1993-1-5". |
| R3 | b_bar (flat width). B.9 refers to 8.2.2(5): "c for internal or outstand flat elements (except angles); c for webs and flanges of rectangular hollow sections, taken as h - 3t or b - 3t; h for equal-leg and unequal-leg angles". c is defined in the figures of Tables 7.2 to 7.4. | Welded or press-braked style sections with no root radius: I web c = h - 2 tf (clear of the flanges); I and T flange outstand c = (b - tw)/2; channel web c = h - 2 tf, channel flange outstand c = b - tw (web face to tip); T stem outstand c = h - tf; SHS wall c = B - 3t (also for cold-formed, with its real corner radius); angle b_bar = h = the full leg length 100 (not clear of the heel). For rolled sections c would be clear of the root radius; no radii are used here and the engine gets the same plain dimensions. |
| R4 | Angle. 8.2.2(5) gives h (full leg) for angles, but the Table 7.4 figure shows an angle with one leg h and one leg b. | Equal legs, so no choice is needed: b_bar = h = 100, k_sigma = 0.43 (outstand, tip free), thickness t. |
| R5 | T-section stem. The stem is an outstand element with free tip, stress uniform in pure compression. | k_sigma = 0.43, c = h - tf. The flange is an outstand each side of the stem (c = (b - tw)/2). |
| R6 | Gross area. | Sharp corners everywhere (no corner radius in A), including the cold-formed SHS: A = 4 t (B - t). With radii (internal r = 2t = 8, external 12) the cold-formed area would be 1467.3 mm2, 4.5 % smaller; the standard says "gross cross-sectional area" and does not say which. |
| R7 | Ferritic strength. Table 5.1 lists 1.4003 in the SC210 column (fy 210, fu 500) but footnote b says "fy = 250 N/mm2 to 280 N/mm2, depending on the product form, and fu = 450 N/mm2". | Footnote b governs the grade: fy = 250, fu = 450 (the lower bound of the range). Table B.1 ferritic: C1 = 0.40, C2 = 0.45, C3 = 0.60. |
| R8 | B.5 cap in compression. B.6 reads "0.25/lambda^3.6 <= min(Omega, C1 eps_u/eps_y)" for lambda <= 0.68. | Read as: eps_csm/eps_y = min(0.25/lambda^3.6, Omega, C1 eps_u/eps_y). No cap is stated for the branch 0.68 < lambda <= 1.60 (the value there is at most about 1.0). |
| R9 | B.14 cap in tension. | min(15 ; C1 eps_u/eps_y): the 15 is a constant in the formula, not Omega (the two are equal here only because Omega = 15). |
| R10 | B.15/B.16 switch. | eps_csm/eps_y < 1: N = (eps_csm/eps_y) A fy/gamma_M0 (B.15). >= 1: N = A f_csm/gamma_M0 with f_csm from B.17 (B.16). |
| R11 | eps_u. B.5 defines eps_u = C3 (1 - fy/fu). Table 5.3 defines eps_u = 1 - fy/fu (austenitic and duplex) or 0.6 (1 - fy/fu) (ferritic), "but eps_u <= eps_f" where eps_f is the elongation after fracture. | The B.5 formula is used for the CSM (equal to the Table 5.3 form for these grades, since C3 = 1 and 0.6). The Table 5.3 cap eps_u <= eps_f is not applied (no product-standard elongation is given; the symbol eps_f is also used in the same table for the flat-face forming strain, a symbol clash). |
| R12 | Cold-formed: which strengths enter B.4 to B.6. | B.3(3): f_ya replaces f_y and f_ua replaces f_u "in this Annex", so eps_y = fya/E, eps_u = C3 (1 - fya/fua), E_sh from B.4 with fya, fua, lambda_p,cs from fya, and Table 5.3 uses the basic fy, fu of the material. |
| R13 | Slenderness above the limit. B.2: "applies to ... sections that satisfy the relative cross-section slenderness limits specified in B.5" (1.60 flat, 0.60 CHS). | The engine must not return a CSM resistance for compression when lambda > limit. B.2 is silent on whether tension (which does not use lambda) is also excluded; the hand tension value is given anyway. |
| R14 | 7.4.3.5(3) reduces the upper flat limit to 1.00 (bi-linear model, plastic zone method). | That is the plastic zone method only; Annex B itself says 1.60. Case C6 (lambda about 1.05) separates the two readings. |
| R15 | Rolled sections (added with case C17). Tables 7.2 and 7.3 draw c for rolled I-sections to the fillet toe. | c_w = h - 2 tf - 2 r and c_f = (b - tw - 2 r)/2. The figures were read as images; the text gives no formula. |

## 1. Inputs

| Case | Shape | Dimensions (mm) | Grade | fy, fu (MPa) | What it tests |
|---|---|---|---|---|---|
| C1 | welded I | h 300, b 150, tf 10, tw 6 | 1.4301 | 210, 500 | web governs, k = 4 vs 0.43, B.15 branch (lambda 0.795) |
| C2 | SHS | 100 x 100 x 6 | 1.4301 | 210, 500 | Omega = 15 governs the strain cap, B.16 |
| C3 | SHS | 150 x 150 x 6 | 1.4301 | 210, 500 | no cap governs, lambda < 0.68, B.16 |
| C4 | SHS | 200 x 200 x 4 | 1.4301 | 210, 500 | 0.68 < lambda < 1.60, B.15 |
| C5 | SHS | 100 x 100 x 10 | 1.4462 | 450, 650 | C1 eps_u/eps_y = 13.675 governs over Omega = 15 (compression and tension) |
| C6 | SHS | 180 x 180 x 4 | 1.4462 | 450, 650 | lambda 1.05, strain ratio below 1 for a duplex |
| C7 | CHS | d 100, t 2 | 1.4301 | 210, 500 | B.7 first branch (lambda_c <= 0.30), Omega governs |
| C8 | CHS | d 219, t 2 | 1.4462 | 450, 650 | B.7 second branch (0.30 < lambda_c <= 0.60) |
| C9 | CHS | d 300, t 1 | 1.4462 | 450, 650 | lambda_c above 0.60, refuse |
| C10 | welded channel | h 200, b 75, tf 8, tw 6 | 1.4462 | 450, 650 | flange and web plates, duplex |
| C11 | welded T | h 110, b 120, tf 8, tw 6 | 1.4301 | 210, 500 | stem outstand governs |
| C12 | equal angle | 100 x 100 x 6 | 1.4301 | 210, 500 | b_bar = h |
| C13 | SHS | 120 x 120 x 4 | 1.4003 | 250, 450 | ferritic, C1 = 0.40, C2 = 0.45, C3 = 0.60 |
| C14 | welded I | h 400, b 300, tf 3, tw 3 | 1.4301 | 210, 500 | lambda 2.57 above 1.60, refuse |
| C15 | SHS | 400 x 400 x 3 | 1.4301 | 210, 500 | lambda 2.22 above 1.60, refuse |
| C16 | cold-formed SHS | 100 x 100 x 4, r = 2t = 8 | 1.4301 | 210, 500 basic; fya, fua from 5.1.2.3 | enhanced strengths, B.3(3) |

Gross properties of the I, channel and T for completeness (A is used; W is not needed for axial loading):
C1 A = 2 b tf + (h - 2 tf) tw = 3000 + 1680 = 4680 mm2, I_y = (150 x 300^3 - 144 x 280^3)/12 = 7.4075e7 mm4,
W_el,y = 493 833 mm3, W_pl,y = 150 x 10 x 290 + 6 x 280^2/4 = 552 600 mm3. The other sections' areas
are in the case tables below (SHS A = 4 t (B - t), CHS A = pi/4 (d^2 - (d - 2t)^2), channel
2 b tf + (h - 2 tf) tw, T b tf + (h - tf) tw, angle t (2 L - t)).

## 2. Step 1: hand numbers

Formulae used for every case:

- eps_y = fy/E; eps_u = C3 (1 - fy/fu) (B.5); E_sh = (fu - fy)/(C2 eps_u - eps_y) (B.4).
- sigma_cr,p = k pi^2 E t^2 / (12 (1 - nu^2) b_bar^2) (B.9); CHS: sigma_cr,c = E/sqrt(3 (1 - nu^2)) x 2t/d (B.11).
- lambda = sqrt(fy/sigma_cr) (B.8, B.10), sigma_cr = least sigma_cr,p of the plates (B.5.2(3)).
- Flat: lambda <= 0.68: eps_csm/eps_y = 0.25/lambda^3.6 limited by min(Omega, C1 eps_u/eps_y); 0.68 < lambda <= 1.60:
  (1 - 0.222/lambda^1.05)/lambda^1.05 (B.6). CHS: lambda <= 0.30: 4.44e-3/lambda^4.5 limited likewise; 0.30 < lambda <= 0.60:
  (1 - 0.224/lambda^0.342)/lambda^0.342 (B.7).
- Compression: B.15 if ratio < 1, else f_csm = fy + E_sh eps_y (ratio - 1) (B.17) and N = A f_csm/gamma_M0 (B.16).
- Tension: ratio = min(15, C1 eps_u/eps_y) (B.14), f_csm,t as B.17/B.13, N = A f_csm,t/gamma_M0 (B.12).

### Case C1: I (welded) {'h': 300, 'b': 150, 'tf': 10, 'tw': 6}, grade 1.4301

A = 4680.00 mm2. Material: fy 210.00, fu 500.00, eps_y = 0.001050, eps_u = C3(1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238.

| Plate | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa |
|---|---|---|---|---|---|
| flange | 0.43 | 72 | 10 | 7.200 | 1499.38 |
| web | 4 | 280 | 6 | 46.667 | 332.01 |

sigma_cr = 332.01 MPa; relative slenderness = sqrt(fy/sigma_cr) = **0.79530**.

Tension (B.12 to B.14): eps_csm,t/eps_y = min(15, 55.238) = 15.000; f_csm,t = 256.463 MPa; N_csm,t,Rd = **1091.134 kN** (A fy/gamma_M0 = 893.455 kN).

Compression: raw eps_csm/eps_y = 0.9127, cap no cap in this branch, eps_csm/eps_y = **0.9127**; B.15; N_csm,Rd = **815.499 kN** (A fy/gamma_M0 = 893.455 kN).

### Case C2: SHS {'B': 100, 't': 6}, grade 1.4301

A = 2256.00 mm2. Material: fy 210.00, fu 500.00, eps_y = 0.001050, eps_u = C3(1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238.

| Plate | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa |
|---|---|---|---|---|---|
| wall | 4 | 82 | 6 | 13.667 | 3871.17 |

sigma_cr = 3871.17 MPa; relative slenderness = sqrt(fy/sigma_cr) = **0.23291**.

Tension (B.12 to B.14): eps_csm,t/eps_y = min(15, 55.238) = 15.000; f_csm,t = 256.463 MPa; N_csm,t,Rd = **525.983 kN** (A fy/gamma_M0 = 430.691 kN).

Compression: raw eps_csm/eps_y = 47.4308, cap min(Omega=15, C1 eps_u/eps_y) = 15.000, eps_csm/eps_y = **15.0000**; B.16; f_csm = 256.463 MPa; N_csm,Rd = **525.983 kN** (A fy/gamma_M0 = 430.691 kN).

### Case C3: SHS {'B': 150, 't': 6}, grade 1.4301

A = 3456.00 mm2. Material: fy 210.00, fu 500.00, eps_y = 0.001050, eps_u = C3(1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238.

| Plate | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa |
|---|---|---|---|---|---|
| wall | 4 | 132 | 6 | 22.000 | 1493.90 |

sigma_cr = 1493.90 MPa; relative slenderness = sqrt(fy/sigma_cr) = **0.37493**.

Tension (B.12 to B.14): eps_csm,t/eps_y = min(15, 55.238) = 15.000; f_csm,t = 256.463 MPa; N_csm,t,Rd = **805.761 kN** (A fy/gamma_M0 = 659.782 kN).

Compression: raw eps_csm/eps_y = 8.5452, cap min(Omega=15, C1 eps_u/eps_y) = 15.000, eps_csm/eps_y = **8.5452**; B.16; f_csm = 235.041 MPa; N_csm,Rd = **738.457 kN** (A fy/gamma_M0 = 659.782 kN).

### Case C4: SHS {'B': 200, 't': 4}, grade 1.4301

A = 3136.00 mm2. Material: fy 210.00, fu 500.00, eps_y = 0.001050, eps_u = C3(1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238.

| Plate | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa |
|---|---|---|---|---|---|
| wall | 4 | 188 | 4 | 47.000 | 327.32 |

sigma_cr = 327.32 MPa; relative slenderness = sqrt(fy/sigma_cr) = **0.80098**.

Tension (B.12 to B.14): eps_csm,t/eps_y = min(15, 55.238) = 15.000; f_csm,t = 256.463 MPa; N_csm,t,Rd = **731.153 kN** (A fy/gamma_M0 = 598.691 kN).

Compression: raw eps_csm/eps_y = 0.9086, cap no cap in this branch, eps_csm/eps_y = **0.9086**; B.15; N_csm,Rd = **543.974 kN** (A fy/gamma_M0 = 598.691 kN).

### Case C5: SHS {'B': 100, 't': 10}, grade 1.4462

A = 3600.00 mm2. Material: fy 450.00, fu 650.00, eps_y = 0.002250, eps_u = C3(1 - fy/fu) = 0.30769 (B.5), E_sh = 4257.06 MPa (B.4), C1 eps_u/eps_y = 13.675.

| Plate | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa |
|---|---|---|---|---|---|
| wall | 4 | 70 | 10 | 7.000 | 14756.08 |

sigma_cr = 14756.08 MPa; relative slenderness = sqrt(fy/sigma_cr) = **0.17463**.

Tension (B.12 to B.14): eps_csm,t/eps_y = min(15, 13.675) = 13.675; f_csm,t = 571.408 MPa; N_csm,t,Rd = **1870.063 kN** (A fy/gamma_M0 = 1472.727 kN).

Compression: raw eps_csm/eps_y = 133.7535, cap min(Omega=15, C1 eps_u/eps_y) = 13.675, eps_csm/eps_y = **13.6752**; B.16; f_csm = 571.408 MPa; N_csm,Rd = **1870.063 kN** (A fy/gamma_M0 = 1472.727 kN).

### Case C6: SHS {'B': 180, 't': 4}, grade 1.4462

A = 2816.00 mm2. Material: fy 450.00, fu 650.00, eps_y = 0.002250, eps_u = C3(1 - fy/fu) = 0.30769 (B.5), E_sh = 4257.06 MPa (B.4), C1 eps_u/eps_y = 13.675.

| Plate | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa |
|---|---|---|---|---|---|
| wall | 4 | 168 | 4 | 42.000 | 409.89 |

sigma_cr = 409.89 MPa; relative slenderness = sqrt(fy/sigma_cr) = **1.04778**.

Tension (B.12 to B.14): eps_csm,t/eps_y = min(15, 13.675) = 13.675; f_csm,t = 571.408 MPa; N_csm,t,Rd = **1462.805 kN** (A fy/gamma_M0 = 1152.000 kN).

Compression: raw eps_csm/eps_y = 0.7509, cap no cap in this branch, eps_csm/eps_y = **0.7509**; B.15; N_csm,Rd = **865.035 kN** (A fy/gamma_M0 = 1152.000 kN).

### Case C7: CHS {'d': 100, 't': 2}, grade 1.4301

A = 615.75 mm2. Material: fy 210.00, fu 500.00, eps_y = 0.001050, eps_u = C3(1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238.

| Plate | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa |
|---|---|---|---|---|---|
| CHS (B.11) | - | d = 100 | 2 | d/t = 50.00 | 4841.82 |

sigma_cr = 4841.82 MPa; relative slenderness = sqrt(fy/sigma_cr) = **0.20826**.

Tension (B.12 to B.14): eps_csm,t/eps_y = min(15, 55.238) = 15.000; f_csm,t = 256.463 MPa; N_csm,t,Rd = **143.562 kN** (A fy/gamma_M0 = 117.553 kN).

Compression: raw eps_csm/eps_y = 5.1720, cap min(Omega=15, C1 eps_u/eps_y) = 15.000, eps_csm/eps_y = **5.1720**; B.16; f_csm = 223.846 MPa; N_csm,Rd = **125.303 kN** (A fy/gamma_M0 = 117.553 kN).

### Case C8: CHS {'d': 219, 't': 2}, grade 1.4462

A = 1363.45 mm2. Material: fy 450.00, fu 650.00, eps_y = 0.002250, eps_u = C3(1 - fy/fu) = 0.30769 (B.5), E_sh = 4257.06 MPa (B.4), C1 eps_u/eps_y = 13.675.

| Plate | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa |
|---|---|---|---|---|---|
| CHS (B.11) | - | d = 219 | 2 | d/t = 109.50 | 2210.88 |

sigma_cr = 2210.88 MPa; relative slenderness = sqrt(fy/sigma_cr) = **0.45115**.

Tension (B.12 to B.14): eps_csm,t/eps_y = min(15, 13.675) = 13.675; f_csm,t = 571.408 MPa; N_csm,t,Rd = **708.261 kN** (A fy/gamma_M0 = 557.775 kN).

Compression: raw eps_csm/eps_y = 0.9268, cap no cap in this branch, eps_csm/eps_y = **0.9268**; B.15; N_csm,Rd = **516.933 kN** (A fy/gamma_M0 = 557.775 kN).

### Case C9: CHS {'d': 300, 't': 1}, grade 1.4462

A = 939.34 mm2. Material: fy 450.00, fu 650.00, eps_y = 0.002250, eps_u = C3(1 - fy/fu) = 0.30769 (B.5), E_sh = 4257.06 MPa (B.4), C1 eps_u/eps_y = 13.675.

| Plate | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa |
|---|---|---|---|---|---|
| CHS (B.11) | - | d = 300 | 1 | d/t = 300.00 | 806.97 |

sigma_cr = 806.97 MPa; relative slenderness = sqrt(fy/sigma_cr) = **0.74675**.

Tension (B.12 to B.14): eps_csm,t/eps_y = min(15, 13.675) = 13.675; f_csm,t = 571.408 MPa; N_csm,t,Rd = **487.949 kN** (A fy/gamma_M0 = 384.274 kN).

Compression: slenderness 0.7468 exceeds 0.60 (B.7): CSM not applicable; the engine must refuse.

### Case C10: Channel (welded) {'h': 200, 'b': 75, 'tf': 8, 'tw': 6}, grade 1.4462

A = 2304.00 mm2. Material: fy 450.00, fu 650.00, eps_y = 0.002250, eps_u = C3(1 - fy/fu) = 0.30769 (B.5), E_sh = 4257.06 MPa (B.4), C1 eps_u/eps_y = 13.675.

| Plate | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa |
|---|---|---|---|---|---|
| flange | 0.43 | 69 | 8 | 8.625 | 1044.86 |
| web | 4 | 184 | 6 | 30.667 | 768.84 |

sigma_cr = 768.84 MPa; relative slenderness = sqrt(fy/sigma_cr) = **0.76505**.

Tension (B.12 to B.14): eps_csm,t/eps_y = min(15, 13.675) = 13.675; f_csm,t = 571.408 MPa; N_csm,t,Rd = **1196.840 kN** (A fy/gamma_M0 = 942.545 kN).

Compression: raw eps_csm/eps_y = 0.9351, cap no cap in this branch, eps_csm/eps_y = **0.9351**; B.15; N_csm,Rd = **881.411 kN** (A fy/gamma_M0 = 942.545 kN).

### Case C11: T (welded) {'h': 110, 'b': 120, 'tf': 8, 'tw': 6}, grade 1.4301

A = 1572.00 mm2. Material: fy 210.00, fu 500.00, eps_y = 0.001050, eps_u = C3(1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238.

| Plate | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa |
|---|---|---|---|---|---|
| flange | 0.43 | 57 | 8 | 7.125 | 1531.11 |
| stem | 0.43 | 102 | 6 | 17.000 | 268.95 |

sigma_cr = 268.95 MPa; relative slenderness = sqrt(fy/sigma_cr) = **0.88363**.

Tension (B.12 to B.14): eps_csm,t/eps_y = min(15, 55.238) = 15.000; f_csm,t = 256.463 MPa; N_csm,t,Rd = **366.509 kN** (A fy/gamma_M0 = 300.109 kN).

Compression: raw eps_csm/eps_y = 0.8509, cap no cap in this branch, eps_csm/eps_y = **0.8509**; B.15; N_csm,Rd = **255.349 kN** (A fy/gamma_M0 = 300.109 kN).

### Case C12: Equal angle {'L': 100, 't': 6}, grade 1.4301

A = 1164.00 mm2. Material: fy 210.00, fu 500.00, eps_y = 0.001050, eps_u = C3(1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238.

| Plate | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa |
|---|---|---|---|---|---|
| leg | 0.43 | 100 | 6 | 16.667 | 279.82 |

sigma_cr = 279.82 MPa; relative slenderness = sqrt(fy/sigma_cr) = **0.86630**.

Tension (B.12 to B.14): eps_csm,t/eps_y = min(15, 55.238) = 15.000; f_csm,t = 256.463 MPa; N_csm,t,Rd = **271.385 kN** (A fy/gamma_M0 = 222.218 kN).

Compression: raw eps_csm/eps_y = 0.8626, cap no cap in this branch, eps_csm/eps_y = **0.8626**; B.15; N_csm,Rd = **191.676 kN** (A fy/gamma_M0 = 222.218 kN).

### Case C13: SHS {'B': 120, 't': 4}, grade 1.4003

A = 1856.00 mm2. Material: fy 250.00, fu 450.00, eps_y = 0.001250, eps_u = C3(1 - fy/fu) = 0.26667 (B.5), E_sh = 1684.21 MPa (B.4), C1 eps_u/eps_y = 85.333.

| Plate | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa |
|---|---|---|---|---|---|
| wall | 4 | 108 | 4 | 27.000 | 991.84 |

sigma_cr = 991.84 MPa; relative slenderness = sqrt(fy/sigma_cr) = **0.50205**.

Tension (B.12 to B.14): eps_csm,t/eps_y = min(15, 85.333) = 15.000; f_csm,t = 279.474 MPa; N_csm,t,Rd = **471.548 kN** (A fy/gamma_M0 = 421.818 kN).

Compression: raw eps_csm/eps_y = 2.9870, cap min(Omega=15, C1 eps_u/eps_y) = 15.000, eps_csm/eps_y = **2.9870**; B.16; f_csm = 254.183 MPa; N_csm,Rd = **428.876 kN** (A fy/gamma_M0 = 421.818 kN).

### Case C14: I (welded) slender {'h': 400, 'b': 300, 'tf': 3, 'tw': 3}, grade 1.4301

A = 2982.00 mm2. Material: fy 210.00, fu 500.00, eps_y = 0.001050, eps_u = C3(1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238.

| Plate | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa |
|---|---|---|---|---|---|
| flange | 0.43 | 148.5 | 3 | 49.500 | 31.72 |
| web | 4 | 394 | 3 | 131.333 | 41.92 |

sigma_cr = 31.72 MPa; relative slenderness = sqrt(fy/sigma_cr) = **2.57292**.

Tension (B.12 to B.14): eps_csm,t/eps_y = min(15, 55.238) = 15.000; f_csm,t = 256.463 MPa; N_csm,t,Rd = **695.248 kN** (A fy/gamma_M0 = 569.291 kN).

Compression: slenderness 2.5729 exceeds 1.60 (B.6): CSM not applicable; the engine must refuse.

### Case C15: SHS {'B': 400, 't': 3}, grade 1.4301

A = 4764.00 mm2. Material: fy 210.00, fu 500.00, eps_y = 0.001050, eps_u = C3(1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238.

| Plate | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa |
|---|---|---|---|---|---|
| wall | 4 | 391 | 3 | 130.333 | 42.57 |

sigma_cr = 42.57 MPa; relative slenderness = sqrt(fy/sigma_cr) = **2.22117**.

Tension (B.12 to B.14): eps_csm,t/eps_y = min(15, 55.238) = 15.000; f_csm,t = 256.463 MPa; N_csm,t,Rd = **1110.719 kN** (A fy/gamma_M0 = 909.491 kN).

Compression: slenderness 2.2212 exceeds 1.60 (B.6): CSM not applicable; the engine must refuse.

### Case C16: SHS cold-formed {'B': 100, 't': 4, 'r': 8}, grade 1.4301

A = 1536.00 mm2. Material: fy 288.60, fu 618.04, eps_y = 0.001443, eps_u = C3(1 - fy/fu) = 0.53305 (B.5), E_sh = 3929.26 MPa (B.4), C1 eps_u/eps_y = 36.940.

| Plate | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa |
|---|---|---|---|---|---|
| wall | 4 | 88 | 4 | 22.000 | 1493.90 |

sigma_cr = 1493.90 MPa; relative slenderness = sqrt(fy/sigma_cr) = **0.43953**.

Tension (B.12 to B.14): eps_csm,t/eps_y = min(15, 36.940) = 15.000; f_csm,t = 367.976 MPa; N_csm,t,Rd = **513.829 kN** (A fy/gamma_M0 = 402.988 kN).

Compression: raw eps_csm/eps_y = 4.8216, cap min(Omega=15, C1 eps_u/eps_y) = 15.000, eps_csm/eps_y = **4.8216**; B.16; f_csm = 310.266 MPa; N_csm,Rd = **433.244 kN** (A fy/gamma_M0 = 402.988 kN).

Cold-formed enhancement (Tables 5.3 and 5.4): np = 0.165305, epo = 0.00305, eu = 0.58, ec = 0.1, ef = 0.0371694, fyc = 319.409, fyf = 273.402, Ac = 507.327, A = 1536, fya = 288.598, fua = 618.045

### Additional hand numbers (computed after the 16 cases above, before the engine was called on them)

Case C17, rolled I (IPE 200 like, 1.4301): h 200, b 100, tw 5.6, tf 8.5, root radius r 12. A = 2 b tf + (h - 2 tf) tw
= 1700 + 1024.8 = 2724.8 mm2 (no fillet area). Reading R15: for a rolled section c is measured to the fillet toe
(Table 7.2 and 7.3 figures): c_w = h - 2 tf - 2 r = 159.0, c_f = (b - tw - 2 r)/2 = 35.2. sigma_cr,p flange (k 0.43)
= 4532.40 MPa, web (k 4) = 896.91 MPa; sigma_cr,cs = 896.91; lambda = 0.483877; eps_csm/eps_y = 0.25/lambda^3.6 = 3.41109
(Omega 15 does not govern); B.16 with f_csm = 218.002 MPa; N_csm,Rd = **540.011 kN**; tension 635.283 kN.

Base curve at the branch limits (imposing lambda through sigma_cr,cs = fy/lambda^2): flat, 1.4301: lambda 0.68 gives
1.002093 (f_csm 210.00695), 0.6801 gives 1.000162, 1.00 gives 0.778 (B.15), 1.60 gives 0.527746 (B.15), 0.32 gives raw
15.1147 limited to 15; 1.4462 flat: 0.30 gives raw 19.07 limited to C1 eps_u/eps_y = 13.6752, 0.33 gives 13.5298 (below
the cap). CHS, 1.4301: lambda_c 0.30 gives 1.000777, 0.3001 gives 0.999030 (B.15), 0.45 gives 0.927250, 0.60 gives
0.873210; 1.4462: 0.20 gives 6.20509, 0.10 gives raw 140.4 limited to 13.6752. Above the limits (flat 1.6001, CHS 0.6001)
the engine must refuse.

Omega = 20: C2 ratio min(47.43, 20, 55.24) = 20, f_csm = 273.0572, N = 560.016 kN; C5 duplex unchanged (13.675 governs,
1870.063 kN). Omega = 5: C2 ratio 5, f_csm = 223.2752, N = 457.917 kN; tension is unchanged because B.14 has the
constant 15 (R9).

Cold-formed C16 with an elongation after fracture of 0.40 (Table 5.3 cap eps_u <= eps_f applied): eps_u = 0.40,
n_p = 0.177900, f_yc = 333.890, f_yf = 282.430, f_ya = 299.427, f_ua = 627.769. With the rounded-corner area
1467.33 mm2 instead of 1536 the area-weighted f_ya would be 289.309 (0.25 % higher than 288.598): the standard's
"gross cross-sectional area" is read as the sharp-corner A.

## 3. Step 2: the engine

How it was called. `services.run_compression`, `run_deformation_capacity` and `run_tension` with a material built from
the Table 5.1 designation (E = 200 000), omega 15, nu 0.3, gamma_M0 1.1. Two routes for the section: (a) `GeometryKind.PLATES`
(typed flat widths and k_sigma) or `GeometryKind.CHS`, which is exactly the hand method; (b) `GeometryKind.TEMPLATE`
(the engine derives c from the dimensions; welded I, channel and T with weld leg s = 0 so that c has no weld/root
deduction, rolled I with r = 12 for C17; the T stem flat width is typed as the engine requires). The strain limit
and strength values are read from `DeformationResult` (raw_ratio, cap, strain_ratio), `CompressionResult`
(design_stress, resistance, formula) and `TensionResult`; the plate stresses from `SlendernessResult.plates`.

Result: all 17 cases agree with the hand numbers on every intermediate and final quantity, route (a) and route (b), to
better than 1e-12 relative (arithmetic noise); the three slender cases and the CHS case above 0.60 are refused by the
compression run with `NotApplicableError` (message: "relative slenderness ... is above the limit 1.6 for sections of
flat plates (B.5.1)" or "0.6 for circular hollow sections"); `run_deformation_capacity` reports them without raising
(zone not allowed, no strain ratio). The branch-limit, Omega 5 and 20 and the two cold-formed variants also match.
The complete table (hand, engine, difference) for route (a):

| Case | Quantity | Hand | Engine | Difference % |
|---|---|---|---|---|
| C1 | f_y (MPa) | 210 | 210 | +0.0e+00 |
| C1 | f_u (MPa) | 500 | 500 | +0.0e+00 |
| C1 | eps_u | 0.58 | 0.58 | +0.0e+00 |
| C1 | E_sh (MPa) | 3160.76 | 3160.76 | +0.0e+00 |
| C1 | sigma_cr,p flange (MPa) | 1499.38 | 1499.38 | +1.5e-14 |
| C1 | sigma_cr,p web (MPa) | 332.012 | 332.012 | +0.0e+00 |
| C1 | sigma_cr,cs (MPa) | 332.012 | 332.012 | +0.0e+00 |
| C1 | lambda | 0.795303 | 0.795303 | +0.0e+00 |
| C1 | eps_csm/eps_y raw | 0.912748 | 0.912748 | +0.0e+00 |
| C1 | eps_csm/eps_y | 0.912748 | 0.912748 | +0.0e+00 |
| C1 | formula | B.15 | B.15 | - |
| C1 | N_csm,Rd compression (kN) | 815.499 | 815.499 | +0.0e+00 |
| C1 | eps_csm,t/eps_y | 15 | 15 | +0.0e+00 |
| C1 | f_csm,t (MPa) | 256.463 | 256.463 | +0.0e+00 |
| C1 | N_csm,t,Rd (kN) | 1091.13 | 1091.13 | +0.0e+00 |
| C2 | f_y (MPa) | 210 | 210 | +0.0e+00 |
| C2 | f_u (MPa) | 500 | 500 | +0.0e+00 |
| C2 | eps_u | 0.58 | 0.58 | +0.0e+00 |
| C2 | E_sh (MPa) | 3160.76 | 3160.76 | +0.0e+00 |
| C2 | sigma_cr,p wall (MPa) | 3871.17 | 3871.17 | +0.0e+00 |
| C2 | sigma_cr,cs (MPa) | 3871.17 | 3871.17 | +0.0e+00 |
| C2 | lambda | 0.23291 | 0.23291 | +0.0e+00 |
| C2 | eps_csm/eps_y raw | 47.4308 | 47.4308 | +0.0e+00 |
| C2 | eps_csm/eps_y | 15 | 15 | +0.0e+00 |
| C2 | f_csm (MPa) | 256.463 | 256.463 | +0.0e+00 |
| C2 | formula | B.16 | B.16 | - |
| C2 | N_csm,Rd compression (kN) | 525.983 | 525.983 | +0.0e+00 |
| C2 | eps_csm,t/eps_y | 15 | 15 | +0.0e+00 |
| C2 | f_csm,t (MPa) | 256.463 | 256.463 | +0.0e+00 |
| C2 | N_csm,t,Rd (kN) | 525.983 | 525.983 | +0.0e+00 |
| C3 | f_y (MPa) | 210 | 210 | +0.0e+00 |
| C3 | f_u (MPa) | 500 | 500 | +0.0e+00 |
| C3 | eps_u | 0.58 | 0.58 | +0.0e+00 |
| C3 | E_sh (MPa) | 3160.76 | 3160.76 | +0.0e+00 |
| C3 | sigma_cr,p wall (MPa) | 1493.9 | 1493.9 | +1.5e-14 |
| C3 | sigma_cr,cs (MPa) | 1493.9 | 1493.9 | +1.5e-14 |
| C3 | lambda | 0.374929 | 0.374929 | +0.0e+00 |
| C3 | eps_csm/eps_y raw | 8.54524 | 8.54524 | +0.0e+00 |
| C3 | eps_csm/eps_y | 8.54524 | 8.54524 | +0.0e+00 |
| C3 | f_csm (MPa) | 235.041 | 235.041 | +0.0e+00 |
| C3 | formula | B.16 | B.16 | - |
| C3 | N_csm,Rd compression (kN) | 738.457 | 738.457 | +0.0e+00 |
| C3 | eps_csm,t/eps_y | 15 | 15 | +0.0e+00 |
| C3 | f_csm,t (MPa) | 256.463 | 256.463 | +0.0e+00 |
| C3 | N_csm,t,Rd (kN) | 805.761 | 805.761 | +0.0e+00 |
| C4 | f_y (MPa) | 210 | 210 | +0.0e+00 |
| C4 | f_u (MPa) | 500 | 500 | +0.0e+00 |
| C4 | eps_u | 0.58 | 0.58 | +0.0e+00 |
| C4 | E_sh (MPa) | 3160.76 | 3160.76 | +0.0e+00 |
| C4 | sigma_cr,p wall (MPa) | 327.319 | 327.319 | +0.0e+00 |
| C4 | sigma_cr,cs (MPa) | 327.319 | 327.319 | +0.0e+00 |
| C4 | lambda | 0.800984 | 0.800984 | +0.0e+00 |
| C4 | eps_csm/eps_y raw | 0.908606 | 0.908606 | +0.0e+00 |
| C4 | eps_csm/eps_y | 0.908606 | 0.908606 | +0.0e+00 |
| C4 | formula | B.15 | B.15 | - |
| C4 | N_csm,Rd compression (kN) | 543.974 | 543.974 | +0.0e+00 |
| C4 | eps_csm,t/eps_y | 15 | 15 | +0.0e+00 |
| C4 | f_csm,t (MPa) | 256.463 | 256.463 | +0.0e+00 |
| C4 | N_csm,t,Rd (kN) | 731.153 | 731.153 | +0.0e+00 |
| C5 | f_y (MPa) | 450 | 450 | +0.0e+00 |
| C5 | f_u (MPa) | 650 | 650 | +0.0e+00 |
| C5 | eps_u | 0.307692 | 0.307692 | +0.0e+00 |
| C5 | E_sh (MPa) | 4257.06 | 4257.06 | +0.0e+00 |
| C5 | sigma_cr,p wall (MPa) | 14756.1 | 14756.1 | +0.0e+00 |
| C5 | sigma_cr,cs (MPa) | 14756.1 | 14756.1 | +0.0e+00 |
| C5 | lambda | 0.174631 | 0.174631 | +0.0e+00 |
| C5 | eps_csm/eps_y raw | 133.754 | 133.754 | +0.0e+00 |
| C5 | eps_csm/eps_y | 13.6752 | 13.6752 | +0.0e+00 |
| C5 | f_csm (MPa) | 571.408 | 571.408 | +0.0e+00 |
| C5 | formula | B.16 | B.16 | - |
| C5 | N_csm,Rd compression (kN) | 1870.06 | 1870.06 | +0.0e+00 |
| C5 | eps_csm,t/eps_y | 13.6752 | 13.6752 | +0.0e+00 |
| C5 | f_csm,t (MPa) | 571.408 | 571.408 | +0.0e+00 |
| C5 | N_csm,t,Rd (kN) | 1870.06 | 1870.06 | +0.0e+00 |
| C6 | f_y (MPa) | 450 | 450 | +0.0e+00 |
| C6 | f_u (MPa) | 650 | 650 | +0.0e+00 |
| C6 | eps_u | 0.307692 | 0.307692 | +0.0e+00 |
| C6 | E_sh (MPa) | 4257.06 | 4257.06 | +0.0e+00 |
| C6 | sigma_cr,p wall (MPa) | 409.891 | 409.891 | +0.0e+00 |
| C6 | sigma_cr,cs (MPa) | 409.891 | 409.891 | +0.0e+00 |
| C6 | lambda | 1.04778 | 1.04778 | +0.0e+00 |
| C6 | eps_csm/eps_y raw | 0.750899 | 0.750899 | +0.0e+00 |
| C6 | eps_csm/eps_y | 0.750899 | 0.750899 | +0.0e+00 |
| C6 | formula | B.15 | B.15 | - |
| C6 | N_csm,Rd compression (kN) | 865.035 | 865.035 | +0.0e+00 |
| C6 | eps_csm,t/eps_y | 13.6752 | 13.6752 | +0.0e+00 |
| C6 | f_csm,t (MPa) | 571.408 | 571.408 | +0.0e+00 |
| C6 | N_csm,t,Rd (kN) | 1462.8 | 1462.8 | +0.0e+00 |
| C7 | f_y (MPa) | 210 | 210 | +0.0e+00 |
| C7 | f_u (MPa) | 500 | 500 | +0.0e+00 |
| C7 | eps_u | 0.58 | 0.58 | +0.0e+00 |
| C7 | E_sh (MPa) | 3160.76 | 3160.76 | +0.0e+00 |
| C7 | sigma_cr,cs (MPa) | 4841.82 | 4841.82 | +0.0e+00 |
| C7 | lambda | 0.20826 | 0.20826 | +0.0e+00 |
| C7 | eps_csm/eps_y raw | 5.17201 | 5.17201 | +0.0e+00 |
| C7 | eps_csm/eps_y | 5.17201 | 5.17201 | +0.0e+00 |
| C7 | f_csm (MPa) | 223.846 | 223.846 | +0.0e+00 |
| C7 | formula | B.16 | B.16 | - |
| C7 | N_csm,Rd compression (kN) | 125.303 | 125.303 | -1.7e-08 |
| C7 | eps_csm,t/eps_y | 15 | 15 | +0.0e+00 |
| C7 | f_csm,t (MPa) | 256.463 | 256.463 | +0.0e+00 |
| C7 | N_csm,t,Rd (kN) | 143.562 | 143.562 | +0.0e+00 |
| C8 | f_y (MPa) | 450 | 450 | +0.0e+00 |
| C8 | f_u (MPa) | 650 | 650 | +0.0e+00 |
| C8 | eps_u | 0.307692 | 0.307692 | +0.0e+00 |
| C8 | E_sh (MPa) | 4257.06 | 4257.06 | +0.0e+00 |
| C8 | sigma_cr,cs (MPa) | 2210.88 | 2210.88 | +0.0e+00 |
| C8 | lambda | 0.451153 | 0.451153 | +0.0e+00 |
| C8 | eps_csm/eps_y raw | 0.926777 | 0.926777 | +0.0e+00 |
| C8 | eps_csm/eps_y | 0.926777 | 0.926777 | +0.0e+00 |
| C8 | formula | B.15 | B.15 | - |
| C8 | N_csm,Rd compression (kN) | 516.933 | 516.933 | -1.2e-07 |
| C8 | eps_csm,t/eps_y | 13.6752 | 13.6752 | +0.0e+00 |
| C8 | f_csm,t (MPa) | 571.408 | 571.408 | +0.0e+00 |
| C8 | N_csm,t,Rd (kN) | 708.261 | 708.261 | +0.0e+00 |
| C9 | f_y (MPa) | 450 | 450 | +0.0e+00 |
| C9 | f_u (MPa) | 650 | 650 | +0.0e+00 |
| C9 | eps_u | 0.307692 | 0.307692 | +0.0e+00 |
| C9 | E_sh (MPa) | 4257.06 | 4257.06 | +0.0e+00 |
| C9 | sigma_cr,cs (MPa) | 806.97 | 806.97 | +0.0e+00 |
| C9 | lambda | 0.746754 | 0.746754 | +0.0e+00 |
| C9 | compression | refuse | refused (NotApplicableError) | - |
| C9 | eps_csm,t/eps_y | 13.6752 | 13.6752 | +0.0e+00 |
| C9 | f_csm,t (MPa) | 571.408 | 571.408 | +0.0e+00 |
| C9 | N_csm,t,Rd (kN) | 487.949 | 487.949 | +0.0e+00 |
| C10 | f_y (MPa) | 450 | 450 | +0.0e+00 |
| C10 | f_u (MPa) | 650 | 650 | +0.0e+00 |
| C10 | eps_u | 0.307692 | 0.307692 | +0.0e+00 |
| C10 | E_sh (MPa) | 4257.06 | 4257.06 | +0.0e+00 |
| C10 | sigma_cr,p flange (MPa) | 1044.86 | 1044.86 | +0.0e+00 |
| C10 | sigma_cr,p web (MPa) | 768.836 | 768.836 | +0.0e+00 |
| C10 | sigma_cr,cs (MPa) | 768.836 | 768.836 | +0.0e+00 |
| C10 | lambda | 0.765049 | 0.765049 | +0.0e+00 |
| C10 | eps_csm/eps_y raw | 0.935139 | 0.935139 | +0.0e+00 |
| C10 | eps_csm/eps_y | 0.935139 | 0.935139 | +0.0e+00 |
| C10 | formula | B.15 | B.15 | - |
| C10 | N_csm,Rd compression (kN) | 881.411 | 881.411 | +0.0e+00 |
| C10 | eps_csm,t/eps_y | 13.6752 | 13.6752 | +0.0e+00 |
| C10 | f_csm,t (MPa) | 571.408 | 571.408 | +0.0e+00 |
| C10 | N_csm,t,Rd (kN) | 1196.84 | 1196.84 | +0.0e+00 |
| C11 | f_y (MPa) | 210 | 210 | +0.0e+00 |
| C11 | f_u (MPa) | 500 | 500 | +0.0e+00 |
| C11 | eps_u | 0.58 | 0.58 | +0.0e+00 |
| C11 | E_sh (MPa) | 3160.76 | 3160.76 | +0.0e+00 |
| C11 | sigma_cr,p flange (MPa) | 1531.11 | 1531.11 | -1.5e-14 |
| C11 | sigma_cr,p stem (MPa) | 268.954 | 268.954 | +2.1e-14 |
| C11 | sigma_cr,cs (MPa) | 268.954 | 268.954 | +2.1e-14 |
| C11 | lambda | 0.883631 | 0.883631 | -1.3e-14 |
| C11 | eps_csm/eps_y raw | 0.850855 | 0.850855 | +1.3e-14 |
| C11 | eps_csm/eps_y | 0.850855 | 0.850855 | +1.3e-14 |
| C11 | formula | B.15 | B.15 | - |
| C11 | N_csm,Rd compression (kN) | 255.349 | 255.349 | +2.2e-14 |
| C11 | eps_csm,t/eps_y | 15 | 15 | +0.0e+00 |
| C11 | f_csm,t (MPa) | 256.463 | 256.463 | +0.0e+00 |
| C11 | N_csm,t,Rd (kN) | 366.509 | 366.509 | +0.0e+00 |
| C12 | f_y (MPa) | 210 | 210 | +0.0e+00 |
| C12 | f_u (MPa) | 500 | 500 | +0.0e+00 |
| C12 | eps_u | 0.58 | 0.58 | +0.0e+00 |
| C12 | E_sh (MPa) | 3160.76 | 3160.76 | +0.0e+00 |
| C12 | sigma_cr,p leg (MPa) | 279.82 | 279.82 | +2.0e-14 |
| C12 | sigma_cr,cs (MPa) | 279.82 | 279.82 | +2.0e-14 |
| C12 | lambda | 0.866305 | 0.866305 | -1.3e-14 |
| C12 | eps_csm/eps_y raw | 0.862556 | 0.862556 | -1.3e-14 |
| C12 | eps_csm/eps_y | 0.862556 | 0.862556 | -1.3e-14 |
| C12 | formula | B.15 | B.15 | - |
| C12 | N_csm,Rd compression (kN) | 191.676 | 191.676 | -1.5e-14 |
| C12 | eps_csm,t/eps_y | 15 | 15 | +0.0e+00 |
| C12 | f_csm,t (MPa) | 256.463 | 256.463 | +0.0e+00 |
| C12 | N_csm,t,Rd (kN) | 271.385 | 271.385 | +0.0e+00 |
| C13 | f_y (MPa) | 250 | 250 | +0.0e+00 |
| C13 | f_u (MPa) | 450 | 450 | +0.0e+00 |
| C13 | eps_u | 0.266667 | 0.266667 | +0.0e+00 |
| C13 | E_sh (MPa) | 1684.21 | 1684.21 | +0.0e+00 |
| C13 | sigma_cr,p wall (MPa) | 991.835 | 991.835 | -1.1e-14 |
| C13 | sigma_cr,cs (MPa) | 991.835 | 991.835 | -1.1e-14 |
| C13 | lambda | 0.502054 | 0.502054 | +0.0e+00 |
| C13 | eps_csm/eps_y raw | 2.98703 | 2.98703 | +0.0e+00 |
| C13 | eps_csm/eps_y | 2.98703 | 2.98703 | +0.0e+00 |
| C13 | f_csm (MPa) | 254.183 | 254.183 | +0.0e+00 |
| C13 | formula | B.16 | B.16 | - |
| C13 | N_csm,Rd compression (kN) | 428.876 | 428.876 | +0.0e+00 |
| C13 | eps_csm,t/eps_y | 15 | 15 | +0.0e+00 |
| C13 | f_csm,t (MPa) | 279.474 | 279.474 | +0.0e+00 |
| C13 | N_csm,t,Rd (kN) | 471.548 | 471.548 | +0.0e+00 |
| C14 | f_y (MPa) | 210 | 210 | +0.0e+00 |
| C14 | f_u (MPa) | 500 | 500 | +0.0e+00 |
| C14 | eps_u | 0.58 | 0.58 | +0.0e+00 |
| C14 | E_sh (MPa) | 3160.76 | 3160.76 | +0.0e+00 |
| C14 | sigma_cr,p flange (MPa) | 31.7223 | 31.7223 | +0.0e+00 |
| C14 | sigma_cr,p web (MPa) | 41.9196 | 41.9196 | +0.0e+00 |
| C14 | sigma_cr,cs (MPa) | 31.7223 | 31.7223 | +0.0e+00 |
| C14 | lambda | 2.57292 | 2.57292 | +0.0e+00 |
| C14 | compression | refuse | refused (NotApplicableError) | - |
| C14 | eps_csm,t/eps_y | 15 | 15 | +0.0e+00 |
| C14 | f_csm,t (MPa) | 256.463 | 256.463 | +0.0e+00 |
| C14 | N_csm,t,Rd (kN) | 695.248 | 695.248 | +0.0e+00 |
| C15 | f_y (MPa) | 210 | 210 | +0.0e+00 |
| C15 | f_u (MPa) | 500 | 500 | +0.0e+00 |
| C15 | eps_u | 0.58 | 0.58 | +0.0e+00 |
| C15 | E_sh (MPa) | 3160.76 | 3160.76 | +0.0e+00 |
| C15 | sigma_cr,p wall (MPa) | 42.5653 | 42.5653 | +0.0e+00 |
| C15 | sigma_cr,cs (MPa) | 42.5653 | 42.5653 | +0.0e+00 |
| C15 | lambda | 2.22117 | 2.22117 | +0.0e+00 |
| C15 | compression | refuse | refused (NotApplicableError) | - |
| C15 | eps_csm,t/eps_y | 15 | 15 | +0.0e+00 |
| C15 | f_csm,t (MPa) | 256.463 | 256.463 | +0.0e+00 |
| C15 | N_csm,t,Rd (kN) | 1110.72 | 1110.72 | +0.0e+00 |
| C16 | f_y (MPa) | 288.598 | 288.598 | +0.0e+00 |
| C16 | f_u (MPa) | 618.045 | 618.045 | +0.0e+00 |
| C16 | eps_u | 0.533047 | 0.533047 | +0.0e+00 |
| C16 | E_sh (MPa) | 3929.26 | 3929.26 | +0.0e+00 |
| C16 | sigma_cr,cs (MPa) | 1493.9 | 1493.9 | +1.5e-14 |
| C16 | lambda | 0.439527 | 0.439527 | +0.0e+00 |
| C16 | eps_csm/eps_y raw | 4.8216 | 4.8216 | +0.0e+00 |
| C16 | eps_csm/eps_y | 4.8216 | 4.8216 | +0.0e+00 |
| C16 | f_csm (MPa) | 310.266 | 310.266 | +0.0e+00 |
| C16 | formula | B.16 | B.16 | - |
| C16 | N_csm,Rd compression (kN) | 433.244 | 433.244 | +0.0e+00 |
| C16 | eps_csm,t/eps_y | 15 | 15 | +0.0e+00 |
| C16 | f_csm,t (MPa) | 367.976 | 367.976 | +0.0e+00 |
| C16 | N_csm,t,Rd (kN) | 513.829 | 513.829 | +0.0e+00 |
| C17 | f_y (MPa) | 210 | 210 | +0.0e+00 |
| C17 | f_u (MPa) | 500 | 500 | +0.0e+00 |
| C17 | eps_u | 0.58 | 0.58 | +0.0e+00 |
| C17 | E_sh (MPa) | 3160.76 | 3160.76 | +0.0e+00 |
| C17 | sigma_cr,p flange (MPa) | 4532.4 | 4532.4 | +0.0e+00 |
| C17 | sigma_cr,p web (MPa) | 896.91 | 896.91 | +0.0e+00 |
| C17 | sigma_cr,cs (MPa) | 896.91 | 896.91 | +0.0e+00 |
| C17 | lambda | 0.483877 | 0.483877 | +0.0e+00 |
| C17 | eps_csm/eps_y raw | 3.41109 | 3.41109 | +0.0e+00 |
| C17 | eps_csm/eps_y | 3.41109 | 3.41109 | +0.0e+00 |
| C17 | f_csm (MPa) | 218.002 | 218.002 | +0.0e+00 |
| C17 | formula | B.16 | B.16 | - |
| C17 | N_csm,Rd compression (kN) | 540.011 | 540.011 | +0.0e+00 |
| C17 | eps_csm,t/eps_y | 15 | 15 | +0.0e+00 |
| C17 | f_csm,t (MPa) | 256.463 | 256.463 | +0.0e+00 |
| C17 | N_csm,t,Rd (kN) | 635.283 | 635.283 | +0.0e+00 |

## 4. Discrepancies

None above tolerance. No test is marked xfail. Observations, none of them a numerical disagreement:

1. Tension of a slender section is not refused. B.2 says the annex "applies to ... sections that satisfy the
   relative cross-section slenderness limits specified in B.5", but B.6.1 uses no slenderness. `run_tension` only
   takes the area and adds the note "B.2 requires the B.5 cross-section slenderness limits; they were not checked
   because only the area was given." (C14, C15, C9 return 695.2, 1110.7 and 487.9 kN). Reading R13: the engine is
   defensible (the note tells the user), but a stricter reading of B.2 would refuse when a section is described.
   Not decided here.
2. For 0.68 < lambda <= 1.60 the engine reports `capacity.cap = 15` (Omega) although B.6 prints no cap on that
   branch. It has no effect (the ratio there is at most 1.002). The test does not assert the cap on that branch.
3. The cold-formed material needs the elongation after fracture as an input; the Table 5.3 cap eps_u <= eps_f is then
   applied. With 1.0 (no cap) the engine reproduces the hand f_ya 288.598 and f_ua 618.045; with 0.40 it reproduces
   299.427 and 627.769. Consistent with the standard; the elongation is not given in the standard for 1.4301, so it
   is a user input, as the engine does.
4. The engine takes the gross area as a typed number for press braked and cold-formed RHS; the hand reading R6 is the
   sharp-corner area. A rounded-corner area changes f_ya by 0.25 %.
5. B.5.2(2) numerical sigma_cr,cs (finite strip) was not exercised: the hand route is the conservative plate route
   B.5.2(3), which is what `run_deformation_capacity` implements ("source" PLATE_B9). The k_sigma values 4.0 and
   0.43 come from EN 1993-1-5 (not available in the extracted text, see R2); the engine takes k_sigma as an input and
   its own tests use the same values, so the engine and this check share that assumption.
6. 7.4.3.5(3) lowers the flat upper limit to 1.00 for the plastic zone method with a bi-linear model. Annex B itself
   uses 1.60, and `run_compression` accepts C6 (lambda 1.048). Read as correct (R14).

## 5. The T-section note in docs/handoff.md

`docs/handoff.md` line 19 (item 7, independent checks) says: "Also test the T-section compression minimum (318 mm)
which may be flexural-torsional". A grep of `docs/` for "318", "flexural-torsional", "torsional-flexural" and "T-section"
finds only that sentence (plus unrelated matches: a W_el value 194318 in `docs/ui-requirements.md`, an SVG coordinate, and
`docs/csm-review-items.md` and `docs/csm-audit.md`, which discuss the T-section flat widths and the absence of N + M rules, not 318 mm).
Where the 318 mm comes from (a section depth in a sizing run, a member length, a minimum over a catalogue) could not
be found in `docs/`; I cannot say what quantity it refers to.

What the standard says. Annex B is a cross-section method (B.3: the CSM resistances N_csm,Rd replace the cross-section
resistances of 8.2). B.2 limits it to T-sections that satisfy the B.5 slenderness limits "and the relative member
slenderness limits specified in 8.3.2.1(3) and 8.3.3.1(3)", i.e. buckling may be ignored only when the relative
slenderness is at or below lambda_0 (flexural, 8.3.2.1(3)) or 0.4 (lateral-torsional, 8.3.3.1(3); B.6.3.1 itself uses 0.2). Nothing in Annex B or
in 7.4 is specific to T-sections regarding flexural-torsional buckling: 7.4.3.5(1) restricts the plastic zone strain limits to
doubly symmetric I-sections and RHS; 8.3.2.1(2) lists N_cr,TF "elastic torsional-flexural buckling about the major axis" for any
section, and 8.3.2.2 gives chi_TF with the minor-axis coefficients of Table 8.3 ("other open sections" row,
alpha 0.76, lambda_0 0.2 for a T). A T-section is monosymmetric, so a short stocky column can have N_cr,TF below N_cr,z
and flexural-torsional buckling can govern the member; that is a member check of 8.3.2.2 with gross-section N_cr,TF, which
neither this check nor the engine's `run_compression` performs (the engine says so in its own note: "Member buckling
(8.3) is outside Annex B and is not checked"). The cross-section result for the T (C11, 255.349 kN, lambda 0.884 from the
stem) agrees with the hand value; whether the member resistance is flexural-torsional is outside the scope of this
check.
