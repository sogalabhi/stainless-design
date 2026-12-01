# Independent hand check 2: CSM bending (EN 1993-1-4:2025 Annex B.6.3)

Scope: B.6.3.1 (applicability by the relative slenderness for lateral torsional buckling, limits 0.2 and 0.4,
interpolation Formula B.18 with M_c,Rd from 8.2.4, which needs the 8.2 classification and, for Class 4, the
effective section of 8.2.2(5)), B.6.3.2 (bending about an axis of symmetry, Formulae B.19 and B.20, M_el, M_pl,
alpha from Table B.2, both axes) and B.6.3.3 (axis that is not an axis of symmetry: outer-fibre tensile strain,
neutral axis from cross-section equilibrium, and the mid-distance approximation of (3)). The strain limit
eps_csm itself (B.4 to B.7, B.9 to B.11) was checked in check 1 and is recomputed here only as an input to the
bending formulae. Shapes: welded I (both axes, also unequal flanges), RHS (both axes), CHS, welded channel (both
axes), welded T (both axes). Grades: 1.4301 (austenitic), 1.4462 (duplex), 1.4003 (ferritic). Combined loading
(B.6.4) is not in this check.

Method. Step 1 was done from the text of EN 1993-1-4:2025 (the extracted text, and page images where the text
was garbled: Formulae B.6, B.19, B.20, Tables 7.2 and 7.3) and the plain section dimensions only, with a scratch
script of plain arithmetic (python, no imports from `stainless_csm`; a bisection for the equilibrium neutral
axis, cross-checked against a 4000-slice numerical integration). Nothing under `src/stainless_csm/` was opened,
and no test that calls the engine was opened, until every Step 1 number was written into this file. Step 2
(second half of this file) calls the engine and compares, including the intermediate values of the engine's
trace. The test file `tests/test_independent_csm_bending.py` hard-codes the Step 1 numbers.

Units: mm, N, MPa; moments in kNm. gamma_M0 = 1.10 (8.1 Note), E = 200 000 MPa and nu = 0.30 (5.1.5(1)),
Omega = 15 (7.4.3.5 Note). All sections have sharp corners (no root or corner radius enters A, I, W or the
flat widths), as in check 1. Class limits use eps = sqrt(235/fy) (5.2), not sqrt(250/fy).

## 0. Readings and ambiguities (Step 1)

| # | Point | Reading used |
|---|---|---|
| R1 | k_sigma. B.9 and 8.2.2(5) refer to EN 1993-1-5:2024, 6.4.1, which is not in the extracted text. | ASSUMED (EN 1993-1-5:2006 values, as in check 1): internal plate in uniform compression 4.0, outstand in uniform compression 0.43, internal plate in pure bending (psi = -1) 23.9. For stress-gradient outstands (minor-axis bending of I and T, channel flanges) the uniform-compression 0.43 is used: conservative, since the gradient value is higher. The engine takes k_sigma as an input, so the same numbers are passed. |
| R2 | sigma_cr,cs. B.5.2(3). | Conservative plate value only: sigma_cr,cs = least sigma_cr,p (largest lambda_p) among the compressed plates. A finite strip value would be higher for interacting plates, so the hand lambda is an upper bound; the engine may differ if it uses a numerical sigma_cr,cs. |
| R3 | Which plates count in bending. | Plates wholly or mainly in compression: I major: compression flange outstand and the web (psi = -1, b_bar = clear web height, k = 23.9, which is what 8.2.2(5) and B.9 give with b_bar = c); I minor: the compressed flange outstands (k = 0.43), the web lies on the neutral axis and is not a compression plate; RHS major: compression flange (k = 4, c = b - 3t) and webs (k = 23.9, c = h - 3t); RHS minor: the full-height compressed wall (k = 4, c = h - 3t) and the flat walls in bending (k = 23.9, c = b - 3t); channel and T about the non-symmetric axis: only the plate that contains the compression extreme fibre (the other plates are only partly compressed; a bound with k as for uniform compression is printed to show that it would not govern). |
| R4 | Class (Tables 7.2 to 7.4). | Welded I, channel and T: column "Welded (excluding laser welded)"; cold-formed RHS: "Other". Internal part in bending: 72 eps, 76 eps, then 87 eps (welded) or 99 eps (other). Internal part in compression: 33 eps, 35 eps, 35.4 eps or 37 eps. Outstand in pure compression: 9 eps, 10 eps, 11.5 eps or 14 eps; minor-axis flanges are classified with the same limits (the plastic stress block on a compressed outstand is uniform, alpha_c = 1; the gradient column for Class 3 gives a higher limit, 17 eps sqrt(k), but no case here falls between the two). CHS: 50 eps^2, 70 eps^2, 280 eps^2 (bending). Section class = worst plate. Only the symmetric cases need a class (for M_c,Rd). |
| R5 | M_c,Rd (8.2.4). | Class 1 or 2: W_pl fy / gamma_M0; Class 3: W_el fy / gamma_M0; Class 4: W_eff fy / gamma_M0. The CSM uses the gross W_el and W_pl also for Class 4. |
| R6 | Effective section of Class 4 (8.2.2(5)). | rho from 8.1 and 8.2 (welded) or 8.3 and 8.4 (other) with lambda_p from (8.5) = (b_bar/t)/(27.7 eps sqrt(k)) (this differs from B.9 by 0.15 % because 27.7 is rounded; B.9 is used for the CSM lambda_p,cs). Outstand flange: effective width rho c adjacent to the web, the lost width is at the free tip. Internal compression flange (psi = 1): the lost width (1 - rho) c is taken from the middle (b_e1 = b_e2). Web in bending: b_c = c/2, b_eff = rho b_c, b_e1 = 0.4 b_eff, b_e2 = 0.6 b_eff (EN 1993-1-5 Table 4.1, psi = -1), psi from the gross web with the effective flange (EN 1993-1-5:2006 4.4(3), not in the text; the flanges are not reduced where the web is Class 4, so psi stays -1 exactly). W_eff = I_eff / (largest fibre distance from the effective centroid); in every Class 4 case here that fibre is the compression fibre. |
| R7 | B.6.3.1(1) reads "determined from B.6.3.1 or B.6.3.2", a loop. | Read as B.6.3.2 (axis of symmetry) or B.6.3.3 (other axis). |
| R8 | B.18 when M_csm,c,Rd <= M_c,Rd. | Only "if M_csm,c,Rd is greater than M_c,Rd" is interpolated. When it is not, the hand value is M_c,Rd for 0.2 < lambda_LT <= 0.4 (the CSM may only replace M_c,Rd, B.3(1) "may be replaced"). For lambda_LT <= 0.2 the hand value is the literal M_csm,c,Rd of B.6.3.1(1), even where it is below M_c,Rd (cases S3, S4, S10, S13, S14: the engine may return max(M_csm, M_c,Rd) instead). For lambda_LT > 0.4 CSM does not apply and M_c,Rd is the cross-section resistance. lambda_LT is an input to the hand calculation; the engine's way of getting it (M_cr) is dealt with in Step 2. |
| R9 | B.6.3.3 procedure. | (a) eps_csm from B.5.1 is the strain at the compression fibre; (b) eps_csm,t = eps_csm y_t/y_c with the elastic neutral axis (centroid); eps_csm,max = max(eps_csm, eps_csm,t); (c) if eps_csm,max/eps_y <= 1 stop, B.19 with eps_csm,max; (d) otherwise move the neutral axis to the equilibrium position (zero axial force with the bilinear model of Figure B.1, same curve in tension and compression, strain linear, eps_csm at the compression fibre; E_sh branch continued without a stress limit f_u) or to the mid-distance (x_el + x_pl)/2, recompute eps_csm,t = eps_csm (H - x)/x and eps_csm,max, then B.19 or B.20 by eps_csm,max/eps_y with W_el relative to the fibre that yields first on the elastic axis (largest distance from the centroid), W_pl and alpha from Table B.2. Where a recalculated tensile strain exceeds the material caps (min(15, C1 eps_u/eps_y) of B.14, or C1 eps_u/eps_y) the standard's text states no cap; the literal reading (no cap) is the Step 1 number and the capped alternatives are printed beside it. |
| R10 | Table B.2 mapping. | Axis of symmetry: I major/minor, RHS, CHS, channel major (axis y-y, web vertical), T about the stem axis (the "minor" row, 1.2), I unequal flanges are not in Table B.2: alpha 2.0 (I major) assumed. Not an axis of symmetry: channel minor (h/b >= 2: 1.0, < 2: 1.5), T major (h/b < 1: 1.0, >= 1: 1.5). |
| R11 | Orientation of the moment. | For the mono-symmetric sections both signs are hand-calculated (the compression fibre at the flange or at the other side). |

## 1. Inputs

| Case | Shape and dimensions (mm) | Axis | Grade | fy, fu (MPa) | What it tests |
|---|---|---|---|---|---|
| S1 | welded I {'h': 300, 'b': 150, 'tf': 16, 'tw': 8} | major | 1.4301 | 210, 500 | Omega = 15 governs the strain cap, class 1 |
| S2 | welded I {'h': 300, 'b': 180, 'tf': 24, 'tw': 12} | major | 1.4462 | 450, 650 | C1 eps_u/eps_y = 13.675 governs the strain cap (below Omega) |
| S3 | welded I {'h': 400, 'b': 300, 'tf': 6, 'tw': 6} | major | 1.4301 | 210, 500 | 0.68 < lambda <= 1.60, class 4 flange governs, B.19 |
| S4 | welded I {'h': 600, 'b': 200, 'tf': 20, 'tw': 4} | major | 1.4301 | 210, 500 | web governs lambda_p,cs, class 4 web, flange class 1 |
| S5 | welded I {'h': 400, 'b': 200, 'tf': 10, 'tw': 8} | major | 1.4462 | 450, 650 | duplex, 0.68 < lambda <= 1.60, class 4 flange |
| S6 | welded I {'h': 300, 'b': 150, 'tf': 14, 'tw': 8} | minor | 1.4462 | 450, 650 | minor axis, alpha = 1.2; compressed flange halves treated as uniform-compression outstands (k = 0.43, conservative) |
| S7 | RHS (cold-formed) {'B': 100, 'H': 200, 't': 4} | major | 1.4301 | 210, 500 | flange governs (k = 4), lambda about 0.375 |
| S8 | RHS (cold-formed) {'B': 100, 'H': 360, 't': 4} | major | 1.4301 | 210, 500 | web governs lambda, class 3 web (87), M_c,Rd = W_el fy / gamma |
| S9 | RHS (cold-formed) {'B': 100, 'H': 200, 't': 5} | minor | 1.4462 | 450, 650 | minor axis: the full-height wall is in uniform compression and governs, class 4 |
| S10 | RHS (cold-formed) {'B': 200, 'H': 300, 't': 3} | major | 1.4301 | 210, 500 | class 4 flange, 0.68 < lambda <= 1.60 |
| S11 | welded channel {'h': 200, 'b': 75, 'tf': 10, 'tw': 6} | major | 1.4462 | 450, 650 | channel about the axis of symmetry, alpha = 2.0 |
| S12 | welded T {'h': 70, 'b': 150, 'tf': 6, 'tw': 6} | minor (axis of symmetry) | 1.4301 | 210, 500 | T about its axis of symmetry, alpha = 1.2; flange halves as outstands k = 0.43 |
| S13 | CHS {'d': 300, 't': 1.2} | any | 1.4301 | 210, 500 | B.7 second branch (0.30 < lambda_c <= 0.60), class 3 (d/t = 250 <= 280 eps^2) |
| S14 | CHS {'d': 100, 't': 3} | any | 1.4462 | 450, 650 | B.7 first branch (lambda_c <= 0.30), strain cap governs |
| S15 | welded I {'h': 300, 'b': 150, 'tf': 12, 'tw': 8} | major | 1.4003 | 250, 450 | ferritic, C1 = 0.40, C2 = 0.45, C3 = 0.60 |
| R1 | welded I {'h': 400, 'b': 300, 'tf': 4, 'tw': 4} | major | 1.4301 | 210, 500 | lambda_p,cs above 1.60: refuse |
| R2 | RHS (cold-formed) {'B': 400, 'H': 400, 't': 3} | major | 1.4301 | 210, 500 | lambda_p,cs above 1.60: refuse |
| R3 | CHS {'d': 300, 't': 1} | any | 1.4462 | 450, 650 | lambda_c,cs above 0.60: refuse |
| A1 | welded unequal-flange I (top 150x14, bottom 100x10, web 8, h 300) | major | 1.4301 | 210, 500 | compression: large flange in compression |
| A2 | welded unequal-flange I (top 150x14, bottom 100x10, web 8, h 300) | major | 1.4301 | 210, 500 | compression: small flange in compression |
| A3 | welded unequal-flange I (top 150x14, bottom 100x10, web 8, h 300) | major | 1.4462 | 450, 650 | compression: large flange in compression |
| A4 | welded unequal-flange I (top 150x14, bottom 100x10, web 8, h 300) | major | 1.4462 | 450, 650 | compression: small flange in compression |
| A5 | welded T (h 70, b 150, tf 6, tw 6) | major (not an axis of symmetry), h/b = 0.47 | 1.4301 | 210, 500 | compression: flange in compression |
| A6 | welded T (h 70, b 150, tf 6, tw 6) | major (not an axis of symmetry), h/b = 0.47 | 1.4301 | 210, 500 | compression: stem tip in compression |
| A7 | welded T (h 70, b 150, tf 6, tw 6) | major (not an axis of symmetry), h/b = 0.47 | 1.4462 | 450, 650 | compression: flange in compression |
| A8 | welded T (h 70, b 150, tf 6, tw 6) | major (not an axis of symmetry), h/b = 0.47 | 1.4462 | 450, 650 | compression: stem tip in compression |
| A9 | welded T (h 100, b 90, tf 8, tw 8) | major (not an axis of symmetry), h/b = 1.11 | 1.4301 | 210, 500 | compression: flange in compression |
| A10 | welded T (h 100, b 90, tf 8, tw 8) | major (not an axis of symmetry), h/b = 1.11 | 1.4301 | 210, 500 | compression: stem tip in compression |
| A11 | welded channel (h 200, b 75, tf 10, tw 6) | minor (not an axis of symmetry), h/b = 2.67 | 1.4462 | 450, 650 | compression: back (web) in compression |
| A12 | welded channel (h 200, b 75, tf 10, tw 6) | minor (not an axis of symmetry), h/b = 2.67 | 1.4462 | 450, 650 | compression: flange tips in compression |
| A13 | welded channel (h 150, b 100, tf 10, tw 8) | minor (not an axis of symmetry), h/b = 1.5 | 1.4301 | 210, 500 | compression: back (web) in compression |
| A14 | welded channel (h 150, b 100, tf 10, tw 8) | minor (not an axis of symmetry), h/b = 1.5 | 1.4301 | 210, 500 | compression: flange tips in compression |
| A15 | welded T (h 70, b 100, tf 10, tw 8) | major (not an axis of symmetry), h/b = 0.7 | 1.4301 | 210, 500 | compression: flange in compression |

Every symmetric case (S1 to S15) is evaluated at lambda_LT = 0.1, 0.3 and 0.5 (the three regimes of B.6.3.1).
The asymmetric cases (A1 to A15) are evaluated at lambda_LT = 0.1 (B.6.3.3 section resistance).

## 2. Step 1: hand numbers

Formulae used for every case:

- eps_y = fy/E; eps_u = C3 (1 - fy/fu) (B.5); E_sh = (fu - fy)/(C2 eps_u - eps_y) (B.4).
- sigma_cr,p = k pi^2 E t^2 / (12 (1 - nu^2) b_bar^2) (B.9); CHS: sigma_cr,c = E/sqrt(3 (1 - nu^2)) x 2t/d (B.11); lambda = sqrt(fy/sigma_cr) (B.8, B.10).
- eps_csm/eps_y: flat (B.6) lambda <= 0.68: 0.25/lambda^3.6 limited by min(Omega, C1 eps_u/eps_y); 0.68 < lambda <= 1.60: (1 - 0.222/lambda^1.05)/lambda^1.05; CHS (B.7) lambda <= 0.30: 4.44e-3/lambda^4.5 limited likewise; 0.30 < lambda <= 0.60: (1 - 0.224/lambda^0.342)/lambda^0.342.
- B.19 (r < 1): M = r W_el fy/gamma_M0; B.20 (r >= 1): M = W_pl fy/gamma_M0 [1 + (E_sh/E)(W_el/W_pl)(r - 1) - (1 - W_el/W_pl)/r^alpha], r = eps_csm/eps_y (or eps_csm,max/eps_y in B.6.3.3).
- B.18: M_int = M_c,Rd + (M_csm - M_c,Rd)(0.4 - lambda_LT)/0.2.

### Case S1: welded I, major axis, grade 1.4301, {'h': 300, 'b': 150, 'tf': 16, 'tw': 8}

What it tests: Omega = 15 governs the strain cap, class 1.

A = 6944.00 mm2, I = 1.0972e+08 mm4, W_el = 731481.0 mm3, W_pl = 825248.0 mm3 (sharp corners). Material: fy 210, fu 500, eps_y = 0.001050, eps_u = C3 (1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238, eps = sqrt(235/fy) = 1.0579.

| Plate | kind | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa | lambda_p | class (limits) |
|---|---|---|---|---|---|---|---|---|
| compression flange (outstand) | outstand_comp | 0.43 | 71 | 16 | 4.438 | 3947.29 | 0.23065 | 1 (9.5 / 10.6 / 12.2) |
| web (internal, bending) | internal_bending | 23.9 | 268 | 8 | 33.500 | 3849.60 | 0.23356 | 1 (76.2 / 80.4 / 92.0) |

Governing plate (largest lambda_p, B.5.2(3)): web (internal, bending); lambda_p,cs = **0.23356**; section class (least favourable plate) **1**.

Strain limit: raw B.6 = 46.9562; cap min(Omega = 15, C1 eps_u/eps_y = 55.238) = 15.000; eps_csm/eps_y = **15.0000**; B.20.

alpha = 2.0 (Table B.2). M_csm,c,Rd = **188.3650 kNm** (B.20).

M_c,Rd (8.2.4, class 1/2: W_pl fy / gamma_M0) = **157.5473 kNm**.

| lambda_LT | rule | M_Rd kNm |
|---|---|---|
| 0.1 | lamLT <= 0.2: M_csm,c,Rd | 188.3650 |
| 0.3 | 0.2 < lamLT <= 0.4, M_csm > M_c,Rd: B.18 | 172.9562 |
| 0.5 | lamLT > 0.4: CSM not applicable, M_c,Rd | 157.5473 |

### Case S2: welded I, major axis, grade 1.4462, {'h': 300, 'b': 180, 'tf': 24, 'tw': 12}

What it tests: C1 eps_u/eps_y = 13.675 governs the strain cap (below Omega).

A = 11664.00 mm2, I = 1.8096e+08 mm4, W_el = 1206385.9 mm3, W_pl = 1382832.0 mm3 (sharp corners). Material: fy 450, fu 650, eps_y = 0.002250, eps_u = C3 (1 - fy/fu) = 0.30769 (B.5), E_sh = 4257.06 MPa (B.4), C1 eps_u/eps_y = 13.675, eps = sqrt(235/fy) = 0.7226.

| Plate | kind | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa | lambda_p | class (limits) |
|---|---|---|---|---|---|---|---|---|
| compression flange (outstand) | outstand_comp | 0.43 | 84 | 24 | 3.500 | 6345.11 | 0.26631 | 1 (6.5 / 7.2 / 8.3) |
| web (internal, bending) | internal_bending | 23.9 | 252 | 12 | 21.000 | 9796.40 | 0.21433 | 1 (52.0 / 54.9 / 62.9) |

Governing plate (largest lambda_p, B.5.2(3)): compression flange (outstand); lambda_p,cs = **0.26631**; section class (least favourable plate) **1**.

Strain limit: raw B.6 = 29.2785; cap min(Omega = 15, C1 eps_u/eps_y = 13.675) = 13.675; eps_csm/eps_y = **13.6752**; B.20.

alpha = 2.0 (Table B.2). M_csm,c,Rd = **698.4680 kNm** (B.20).

M_c,Rd (8.2.4, class 1/2: W_pl fy / gamma_M0) = **565.7040 kNm**.

| lambda_LT | rule | M_Rd kNm |
|---|---|---|
| 0.1 | lamLT <= 0.2: M_csm,c,Rd | 698.4680 |
| 0.3 | 0.2 < lamLT <= 0.4, M_csm > M_c,Rd: B.18 | 632.0860 |
| 0.5 | lamLT > 0.4: CSM not applicable, M_c,Rd | 565.7040 |

### Case S3: welded I, major axis, grade 1.4301, {'h': 400, 'b': 300, 'tf': 6, 'tw': 6}

What it tests: 0.68 < lambda <= 1.60, class 4 flange governs, B.19.

A = 5928.00 mm2, I = 1.6893e+08 mm4, W_el = 844643.7 mm3, W_pl = 935016.0 mm3 (sharp corners). Material: fy 210, fu 500, eps_y = 0.001050, eps_u = C3 (1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238, eps = sqrt(235/fy) = 1.0579.

| Plate | kind | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa | lambda_p | class (limits) |
|---|---|---|---|---|---|---|---|---|
| compression flange (outstand) | outstand_comp | 0.43 | 147 | 6 | 24.500 | 129.49 | 1.27347 | 4 (9.5 / 10.6 / 12.2) |
| web (internal, bending) | internal_bending | 23.9 | 388 | 6 | 64.667 | 1033.10 | 0.45086 | 1 (76.2 / 80.4 / 92.0) |

Governing plate (largest lambda_p, B.5.2(3)): compression flange (outstand); lambda_p,cs = **1.27347**; section class (least favourable plate) **4**.

Strain limit: raw B.6 = 0.6422; cap min(Omega = 15, C1 eps_u/eps_y = 55.238) = 15.000; eps_csm/eps_y = **0.6422**; B.19.

alpha = 2.0 (Table B.2). M_csm,c,Rd = **103.5550 kNm** (B.19).

M_c,Rd (8.2.4, class 4: W_eff,min fy / gamma_M0) = **105.6710 kNm**. Effective section: rho = 0.5076, beff_flange = 155.2, I_eff = 1.294e+08, yt = 233.8, yb = 166.2; W_eff,min = 553515.0 mm3.

| lambda_LT | rule | M_Rd kNm |
|---|---|---|
| 0.1 | lamLT <= 0.2: M_csm,c,Rd | 103.5550 |
| 0.3 | 0.2 < lamLT <= 0.4, M_csm <= M_c,Rd: no interpolation, M_c,Rd | 105.6710 |
| 0.5 | lamLT > 0.4: CSM not applicable, M_c,Rd | 105.6710 |

### Case S4: welded I, major axis, grade 1.4301, {'h': 600, 'b': 200, 'tf': 20, 'tw': 4}

What it tests: web governs lambda_p,cs, class 4 web, flange class 1.

A = 10240.00 mm2, I = 7.3161e+08 mm4, W_el = 2438684.4 mm3, W_pl = 2633600.0 mm3 (sharp corners). Material: fy 210, fu 500, eps_y = 0.001050, eps_u = C3 (1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238, eps = sqrt(235/fy) = 1.0579.

| Plate | kind | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa | lambda_p | class (limits) |
|---|---|---|---|---|---|---|---|---|
| compression flange (outstand) | outstand_comp | 0.43 | 98 | 20 | 4.900 | 3237.30 | 0.25469 | 1 (9.5 / 10.6 / 12.2) |
| web (internal, bending) | internal_bending | 23.9 | 560 | 4 | 140.000 | 220.42 | 0.97608 | 4 (76.2 / 80.4 / 92.0) |

Governing plate (largest lambda_p, B.5.2(3)): web (internal, bending); lambda_p,cs = **0.97608**; section class (least favourable plate) **4**.

Strain limit: raw B.6 = 0.7922; cap min(Omega = 15, C1 eps_u/eps_y = 55.238) = 15.000; eps_csm/eps_y = **0.7922**; B.19.

alpha = 2.0 (Table B.2). M_csm,c,Rd = **368.8076 kNm** (B.19).

M_c,Rd (8.2.4, class 4: W_eff,min fy / gamma_M0) = **450.0575 kNm**. Effective section: rho = 0.6639, beff = 185.9, be1 = 74.36, be2 = 111.5, I_eff = 7.215e+08, yt = 306.1, yb = 293.9; W_eff,min = 2357443.9 mm3.

| lambda_LT | rule | M_Rd kNm |
|---|---|---|
| 0.1 | lamLT <= 0.2: M_csm,c,Rd | 368.8076 |
| 0.3 | 0.2 < lamLT <= 0.4, M_csm <= M_c,Rd: no interpolation, M_c,Rd | 450.0575 |
| 0.5 | lamLT > 0.4: CSM not applicable, M_c,Rd | 450.0575 |

### Case S5: welded I, major axis, grade 1.4462, {'h': 400, 'b': 200, 'tf': 10, 'tw': 8}

What it tests: duplex, 0.68 < lambda <= 1.60, class 4 flange.

A = 7040.00 mm2, I = 1.8871e+08 mm4, W_el = 943573.3 mm3, W_pl = 1068800.0 mm3 (sharp corners). Material: fy 450, fu 650, eps_y = 0.002250, eps_u = C3 (1 - fy/fu) = 0.30769 (B.5), E_sh = 4257.06 MPa (B.4), C1 eps_u/eps_y = 13.675, eps = sqrt(235/fy) = 0.7226.

| Plate | kind | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa | lambda_p | class (limits) |
|---|---|---|---|---|---|---|---|---|
| compression flange (outstand) | outstand_comp | 0.43 | 96 | 10 | 9.600 | 843.40 | 0.73045 | 4 (6.5 / 7.2 / 8.3) |
| web (internal, bending) | internal_bending | 23.9 | 380 | 8 | 47.500 | 1914.78 | 0.48478 | 1 (52.0 / 54.9 / 62.9) |

Governing plate (largest lambda_p, B.5.2(3)): compression flange (outstand); lambda_p,cs = **0.73045**; section class (least favourable plate) **4**.

Strain limit: raw B.6 = 0.9613; cap min(Omega = 15, C1 eps_u/eps_y = 13.675) = 13.675; eps_csm/eps_y = **0.9613**; B.19.

alpha = 2.0 (Table B.2). M_csm,c,Rd = **371.0836 kNm** (B.19).

M_c,Rd (8.2.4, class 4: W_eff,min fy / gamma_M0) = **354.9588 kNm**. Effective section: rho = 0.8769, beff_flange = 176.4, I_eff = 1.794e+08, yt = 206.8, yb = 193.2; W_eff,min = 867677.0 mm3.

| lambda_LT | rule | M_Rd kNm |
|---|---|---|
| 0.1 | lamLT <= 0.2: M_csm,c,Rd | 371.0836 |
| 0.3 | 0.2 < lamLT <= 0.4, M_csm > M_c,Rd: B.18 | 363.0212 |
| 0.5 | lamLT > 0.4: CSM not applicable, M_c,Rd | 354.9588 |

### Case S6: welded I, minor axis, grade 1.4462, {'h': 300, 'b': 150, 'tf': 14, 'tw': 8}

What it tests: minor axis, alpha = 1.2; compressed flange halves treated as uniform-compression outstands (k = 0.43, conservative).

A = 6376.00 mm2, I = 7.8866e+06 mm4, W_el = 105154.7 mm3, W_pl = 161852.0 mm3 (sharp corners). Material: fy 450, fu 650, eps_y = 0.002250, eps_u = C3 (1 - fy/fu) = 0.30769 (B.5), E_sh = 4257.06 MPa (B.4), C1 eps_u/eps_y = 13.675, eps = sqrt(235/fy) = 0.7226.

| Plate | kind | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa | lambda_p | class (limits) |
|---|---|---|---|---|---|---|---|---|
| compressed flange halves (outstand) | outstand_comp | 0.43 | 71 | 14 | 5.071 | 3022.14 | 0.38588 | 1 (6.5 / 7.2 / 8.3) |

Governing plate (largest lambda_p, B.5.2(3)): compressed flange halves (outstand); lambda_p,cs = **0.38588**; section class (least favourable plate) **1**.

Strain limit: raw B.6 = 7.7041; cap min(Omega = 15, C1 eps_u/eps_y = 13.675) = 13.675; eps_csm/eps_y = **7.7041**; B.20.

alpha = 1.2 (Table B.2). M_csm,c,Rd = **70.3495 kNm** (B.20).

M_c,Rd (8.2.4, class 1/2: W_pl fy / gamma_M0) = **66.2122 kNm**.

| lambda_LT | rule | M_Rd kNm |
|---|---|---|
| 0.1 | lamLT <= 0.2: M_csm,c,Rd | 70.3495 |
| 0.3 | 0.2 < lamLT <= 0.4, M_csm > M_c,Rd: B.18 | 68.2808 |
| 0.5 | lamLT > 0.4: CSM not applicable, M_c,Rd | 66.2122 |

### Case S7: RHS (cold-formed), major axis, grade 1.4301, {'B': 100, 'H': 200, 't': 4}

What it tests: flange governs (k = 4), lambda about 0.375.

A = 2336.00 mm2, I = 1.2403e+07 mm4, W_el = 124028.6 mm3, W_pl = 152128.0 mm3 (sharp corners). Material: fy 210, fu 500, eps_y = 0.001050, eps_u = C3 (1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238, eps = sqrt(235/fy) = 1.0579.

| Plate | kind | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa | lambda_p | class (limits) |
|---|---|---|---|---|---|---|---|---|
| compression flange (internal, uniform) | internal_comp | 4.0 | 88 | 4 | 22.000 | 1493.90 | 0.37493 | 1 (34.9 / 37.0 / 39.1) |
| web (internal, bending) | internal_bending | 23.9 | 188 | 4 | 47.000 | 1955.73 | 0.32768 | 1 (76.2 / 80.4 / 104.7) |

Governing plate (largest lambda_p, B.5.2(3)): compression flange (internal, uniform); lambda_p,cs = **0.37493**; section class (least favourable plate) **1**.

Strain limit: raw B.6 = 8.5452; cap min(Omega = 15, C1 eps_u/eps_y = 55.238) = 15.000; eps_csm/eps_y = **8.5452**; B.20.

alpha = 2.0 (Table B.2). M_csm,c,Rd = **31.7926 kNm** (B.20).

M_c,Rd (8.2.4, class 1/2: W_pl fy / gamma_M0) = **29.0426 kNm**.

| lambda_LT | rule | M_Rd kNm |
|---|---|---|
| 0.1 | lamLT <= 0.2: M_csm,c,Rd | 31.7926 |
| 0.3 | 0.2 < lamLT <= 0.4, M_csm > M_c,Rd: B.18 | 30.4176 |
| 0.5 | lamLT > 0.4: CSM not applicable, M_c,Rd | 29.0426 |

### Case S8: RHS (cold-formed), major axis, grade 1.4301, {'B': 100, 'H': 360, 't': 4}

What it tests: web governs lambda, class 3 web (87), M_c,Rd = W_el fy / gamma.

A = 3616.00 mm2, I = 5.4424e+07 mm4, W_el = 302357.8 mm3, W_pl = 390208.0 mm3 (sharp corners). Material: fy 210, fu 500, eps_y = 0.001050, eps_u = C3 (1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238, eps = sqrt(235/fy) = 1.0579.

| Plate | kind | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa | lambda_p | class (limits) |
|---|---|---|---|---|---|---|---|---|
| compression flange (internal, uniform) | internal_comp | 4.0 | 88 | 4 | 22.000 | 1493.90 | 0.37493 | 1 (34.9 / 37.0 / 39.1) |
| web (internal, bending) | internal_bending | 23.9 | 348 | 4 | 87.000 | 570.78 | 0.60656 | 3 (76.2 / 80.4 / 104.7) |

Governing plate (largest lambda_p, B.5.2(3)): web (internal, bending); lambda_p,cs = **0.60656**; section class (least favourable plate) **3**.

Strain limit: raw B.6 = 1.5121; cap min(Omega = 15, C1 eps_u/eps_y = 55.238) = 15.000; eps_csm/eps_y = **1.5121**; B.20.

alpha = 2.0 (Table B.2). M_csm,c,Rd = **67.6264 kNm** (B.20).

M_c,Rd (8.2.4, class 3: W_el fy / gamma_M0) = **57.7229 kNm**.

| lambda_LT | rule | M_Rd kNm |
|---|---|---|
| 0.1 | lamLT <= 0.2: M_csm,c,Rd | 67.6264 |
| 0.3 | 0.2 < lamLT <= 0.4, M_csm > M_c,Rd: B.18 | 62.6746 |
| 0.5 | lamLT > 0.4: CSM not applicable, M_c,Rd | 57.7229 |

### Case S9: RHS (cold-formed), minor axis, grade 1.4462, {'B': 100, 'H': 200, 't': 5}

What it tests: minor axis: the full-height wall is in uniform compression and governs, class 4.

A = 2900.00 mm2, I = 5.1242e+06 mm4, W_el = 102483.3 mm3, W_pl = 115250.0 mm3 (sharp corners). Material: fy 450, fu 650, eps_y = 0.002250, eps_u = C3 (1 - fy/fu) = 0.30769 (B.5), E_sh = 4257.06 MPa (B.4), C1 eps_u/eps_y = 13.675, eps = sqrt(235/fy) = 0.7226.

| Plate | kind | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa | lambda_p | class (limits) |
|---|---|---|---|---|---|---|---|---|
| compression wall, full height (internal, uniform) | internal_comp | 4.0 | 185 | 5 | 37.000 | 528.16 | 0.92305 | 4 (23.8 / 25.3 / 26.7) |
| top and bottom walls (internal, bending) | internal_bending | 23.9 | 85 | 5 | 17.000 | 14948.83 | 0.17350 | 1 (52.0 / 54.9 / 71.5) |

Governing plate (largest lambda_p, B.5.2(3)): compression wall, full height (internal, uniform); lambda_p,cs = **0.92305**; section class (least favourable plate) **4**.

Strain limit: raw B.6 = 0.8251; cap min(Omega = 15, C1 eps_u/eps_y = 13.675) = 13.675; eps_csm/eps_y = **0.8251**; B.19.

alpha = 2.0 (Table B.2). M_csm,c,Rd = **34.5907 kNm** (B.19).

M_c,Rd (8.2.4, class 4: W_eff,min fy / gamma_M0) = **34.1961 kNm**. Effective section: rho = 0.7417, I_eff = 4.536e+06, yt = 45.73, yb = 54.27; W_eff,min = 83590.4 mm3.

| lambda_LT | rule | M_Rd kNm |
|---|---|---|
| 0.1 | lamLT <= 0.2: M_csm,c,Rd | 34.5907 |
| 0.3 | 0.2 < lamLT <= 0.4, M_csm > M_c,Rd: B.18 | 34.3934 |
| 0.5 | lamLT > 0.4: CSM not applicable, M_c,Rd | 34.1961 |

### Case S10: RHS (cold-formed), major axis, grade 1.4301, {'B': 200, 'H': 300, 't': 3}

What it tests: class 4 flange, 0.68 < lambda <= 1.60.

A = 2964.00 mm2, I = 3.9170e+07 mm4, W_el = 261131.3 mm3, W_pl = 307854.0 mm3 (sharp corners). Material: fy 210, fu 500, eps_y = 0.001050, eps_u = C3 (1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238, eps = sqrt(235/fy) = 1.0579.

| Plate | kind | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa | lambda_p | class (limits) |
|---|---|---|---|---|---|---|---|---|
| compression flange (internal, uniform) | internal_comp | 4.0 | 191 | 3 | 63.667 | 178.38 | 1.08502 | 4 (34.9 / 37.0 / 39.1) |
| web (internal, bending) | internal_bending | 23.9 | 291 | 3 | 97.000 | 459.16 | 0.67628 | 3 (76.2 / 80.4 / 104.7) |

Governing plate (largest lambda_p, B.5.2(3)): compression flange (internal, uniform); lambda_p,cs = **1.08502**; section class (least favourable plate) **4**.

Strain limit: raw B.6 = 0.7308; cap min(Omega = 15, C1 eps_u/eps_y = 55.238) = 15.000; eps_csm/eps_y = **0.7308**; B.19.

alpha = 2.0 (Table B.2). M_csm,c,Rd = **36.4345 kNm** (B.19).

M_c,Rd (8.2.4, class 4: W_eff,min fy / gamma_M0) = **40.6942 kNm**. Effective section: rho = 0.6428, I_eff = 3.432e+07, yt = 161, yb = 139; W_eff,min = 213160.1 mm3.

| lambda_LT | rule | M_Rd kNm |
|---|---|---|
| 0.1 | lamLT <= 0.2: M_csm,c,Rd | 36.4345 |
| 0.3 | 0.2 < lamLT <= 0.4, M_csm <= M_c,Rd: no interpolation, M_c,Rd | 40.6942 |
| 0.5 | lamLT > 0.4: CSM not applicable, M_c,Rd | 40.6942 |

### Case S11: welded channel, major axis, grade 1.4462, {'h': 200, 'b': 75, 'tf': 10, 'tw': 6}

What it tests: channel about the axis of symmetry, alpha = 2.0.

A = 2580.00 mm2, I = 1.6466e+07 mm4, W_el = 164660.0 mm3, W_pl = 191100.0 mm3 (sharp corners). Material: fy 450, fu 650, eps_y = 0.002250, eps_u = C3 (1 - fy/fu) = 0.30769 (B.5), E_sh = 4257.06 MPa (B.4), C1 eps_u/eps_y = 13.675, eps = sqrt(235/fy) = 0.7226.

| Plate | kind | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa | lambda_p | class (limits) |
|---|---|---|---|---|---|---|---|---|
| compression flange (outstand, tip free) | outstand_comp | 0.43 | 69 | 10 | 6.900 | 1632.59 | 0.52501 | 2 (6.5 / 7.2 / 8.3) |
| web (internal, bending) | internal_bending | 23.9 | 180 | 6 | 30.000 | 4800.23 | 0.30618 | 1 (52.0 / 54.9 / 62.9) |

Governing plate (largest lambda_p, B.5.2(3)): compression flange (outstand, tip free); lambda_p,cs = **0.52501**; section class (least favourable plate) **2**.

Strain limit: raw B.6 = 2.5429; cap min(Omega = 15, C1 eps_u/eps_y = 13.675) = 13.675; eps_csm/eps_y = **2.5429**; B.20.

alpha = 2.0 (Table B.2). M_csm,c,Rd = **78.7169 kNm** (B.20).

M_c,Rd (8.2.4, class 1/2: W_pl fy / gamma_M0) = **78.1773 kNm**.

| lambda_LT | rule | M_Rd kNm |
|---|---|---|
| 0.1 | lamLT <= 0.2: M_csm,c,Rd | 78.7169 |
| 0.3 | 0.2 < lamLT <= 0.4, M_csm > M_c,Rd: B.18 | 78.4471 |
| 0.5 | lamLT > 0.4: CSM not applicable, M_c,Rd | 78.1773 |

### Case S12: welded T, minor (axis of symmetry) axis, grade 1.4301, {'h': 70, 'b': 150, 'tf': 6, 'tw': 6}

What it tests: T about its axis of symmetry, alpha = 1.2; flange halves as outstands k = 0.43.

A = 1284.00 mm2, I = 1.6887e+06 mm4, W_el = 22515.4 mm3, W_pl = 34326.0 mm3 (sharp corners). Material: fy 210, fu 500, eps_y = 0.001050, eps_u = C3 (1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238, eps = sqrt(235/fy) = 1.0579.

| Plate | kind | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa | lambda_p | class (limits) |
|---|---|---|---|---|---|---|---|---|
| compressed flange half (outstand) | outstand_comp | 0.43 | 72 | 6 | 12.000 | 539.78 | 0.62374 | 3 (9.5 / 10.6 / 12.2) |

Governing plate (largest lambda_p, B.5.2(3)): compressed flange half (outstand); lambda_p,cs = **0.62374**; section class (least favourable plate) **3**.

Strain limit: raw B.6 = 1.3675; cap min(Omega = 15, C1 eps_u/eps_y = 55.238) = 15.000; eps_csm/eps_y = **1.3675**; B.20.

alpha = 1.2 (Table B.2). M_csm,c,Rd = **5.0293 kNm** (B.20).

M_c,Rd (8.2.4, class 3: W_el fy / gamma_M0) = **4.2984 kNm**.

| lambda_LT | rule | M_Rd kNm |
|---|---|---|
| 0.1 | lamLT <= 0.2: M_csm,c,Rd | 5.0293 |
| 0.3 | 0.2 < lamLT <= 0.4, M_csm > M_c,Rd: B.18 | 4.6639 |
| 0.5 | lamLT > 0.4: CSM not applicable, M_c,Rd | 4.2984 |

### Case S13: CHS, any axis, grade 1.4301, {'d': 300, 't': 1.2}

What it tests: B.7 second branch (0.30 < lambda_c <= 0.60), class 3 (d/t = 250 <= 280 eps^2).

A = 1126.45 mm2, I = 1.2572e+07 mm4, W_el = 83810.5 mm3, W_pl = (d^3 - d_i^3)/6 = 107138.3 mm3. Material: fy 210, fu 500, eps_y = 0.001050, eps_u = C3 (1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238, eps = sqrt(235/fy) = 1.0579.

CHS: sigma_cr,c = E/sqrt(3(1-nu^2)) 2t/d = 968.36 MPa (B.11); lambda_c,cs = sqrt(fy/sigma_cr,c) = 0.46568 (B.10); d/t = 250.00, class 3 (Table 7.4, limits 50 eps^2 = 56.0, 70 eps^2 = 78.3, 280 eps^2 = 313.3).

Strain limit: raw B.7 = 0.9209; cap min(Omega = 15, C1 eps_u/eps_y = 55.238) = 15.000; eps_csm/eps_y = **0.9209**; B.19.

alpha = 2.0 (Table B.2). M_csm,c,Rd = **14.7346 kNm** (B.19).

M_c,Rd (8.2.4, class 3: W_el fy / gamma_M0) = **16.0002 kNm**.

| lambda_LT | rule | M_Rd kNm |
|---|---|---|
| 0.1 | lamLT <= 0.2: M_csm,c,Rd | 14.7346 |
| 0.3 | 0.2 < lamLT <= 0.4, M_csm <= M_c,Rd: no interpolation, M_c,Rd | 16.0002 |
| 0.5 | lamLT > 0.4: CSM not applicable, M_c,Rd | 16.0002 |

### Case S14: CHS, any axis, grade 1.4462, {'d': 100, 't': 3}

What it tests: B.7 first branch (lambda_c <= 0.30), strain cap governs.

A = 914.20 mm2, I = 1.0762e+06 mm4, W_el = 21524.9 mm3, W_pl = (d^3 - d_i^3)/6 = 28236.0 mm3. Material: fy 450, fu 650, eps_y = 0.002250, eps_u = C3 (1 - fy/fu) = 0.30769 (B.5), E_sh = 4257.06 MPa (B.4), C1 eps_u/eps_y = 13.675, eps = sqrt(235/fy) = 0.7226.

CHS: sigma_cr,c = E/sqrt(3(1-nu^2)) 2t/d = 7262.73 MPa (B.11); lambda_c,cs = sqrt(fy/sigma_cr,c) = 0.24892 (B.10); d/t = 33.33, class 2 (Table 7.4, limits 50 eps^2 = 26.1, 70 eps^2 = 36.6, 280 eps^2 = 146.2).

Strain limit: raw B.7 = 2.3181; cap min(Omega = 15, C1 eps_u/eps_y = 13.675) = 13.675; eps_csm/eps_y = **2.3181**; B.20.

alpha = 2.0 (Table B.2). M_csm,c,Rd = **11.2872 kNm** (B.20).

M_c,Rd (8.2.4, class 1/2: W_pl fy / gamma_M0) = **11.5511 kNm**.

| lambda_LT | rule | M_Rd kNm |
|---|---|---|
| 0.1 | lamLT <= 0.2: M_csm,c,Rd | 11.2872 |
| 0.3 | 0.2 < lamLT <= 0.4, M_csm <= M_c,Rd: no interpolation, M_c,Rd | 11.5511 |
| 0.5 | lamLT > 0.4: CSM not applicable, M_c,Rd | 11.5511 |

### Case S15: welded I, major axis, grade 1.4003, {'h': 300, 'b': 150, 'tf': 12, 'tw': 8}

What it tests: ferritic, C1 = 0.40, C2 = 0.45, C3 = 0.60.

A = 5808.00 mm2, I = 8.8709e+07 mm4, W_el = 591394.6 mm3, W_pl = 670752.0 mm3 (sharp corners). Material: fy 250, fu 450, eps_y = 0.001250, eps_u = C3 (1 - fy/fu) = 0.26667 (B.5), E_sh = 1684.21 MPa (B.4), C1 eps_u/eps_y = 85.333, eps = sqrt(235/fy) = 0.9695.

| Plate | kind | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa | lambda_p | class (limits) |
|---|---|---|---|---|---|---|---|---|
| compression flange (outstand) | outstand_comp | 0.43 | 71 | 12 | 5.917 | 2220.35 | 0.33555 | 1 (8.7 / 9.7 / 11.1) |
| web (internal, bending) | internal_bending | 23.9 | 276 | 8 | 34.500 | 3629.67 | 0.26244 | 1 (69.8 / 73.7 / 84.3) |

Governing plate (largest lambda_p, B.5.2(3)): compression flange (outstand); lambda_p,cs = **0.33555**; section class (least favourable plate) **1**.

Strain limit: raw B.6 = 12.7411; cap min(Omega = 15, C1 eps_u/eps_y = 85.333) = 15.000; eps_csm/eps_y = **12.7411**; B.20.

alpha = 2.0 (Table B.2). M_csm,c,Rd = **165.6217 kNm** (B.20).

M_c,Rd (8.2.4, class 1/2: W_pl fy / gamma_M0) = **152.4436 kNm**.

| lambda_LT | rule | M_Rd kNm |
|---|---|---|
| 0.1 | lamLT <= 0.2: M_csm,c,Rd | 165.6217 |
| 0.3 | 0.2 < lamLT <= 0.4, M_csm > M_c,Rd: B.18 | 159.0327 |
| 0.5 | lamLT > 0.4: CSM not applicable, M_c,Rd | 152.4436 |

### Case R1: welded I, major axis, grade 1.4301, {'h': 400, 'b': 300, 'tf': 4, 'tw': 4}

What it tests: lambda_p,cs above 1.60: refuse.

A = 3968.00 mm2, I = 1.1417e+08 mm4, W_el = 570857.8 mm3, W_pl = 628864.0 mm3 (sharp corners). Material: fy 210, fu 500, eps_y = 0.001050, eps_u = C3 (1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238, eps = sqrt(235/fy) = 1.0579.

| Plate | kind | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa | lambda_p | class (limits) |
|---|---|---|---|---|---|---|---|---|
| compression flange (outstand) | outstand_comp | 0.43 | 148 | 4 | 37.000 | 56.78 | 1.92320 | 4 (9.5 / 10.6 / 12.2) |
| web (internal, bending) | internal_bending | 23.9 | 392 | 4 | 98.000 | 449.83 | 0.68326 | 4 (76.2 / 80.4 / 92.0) |

Governing plate (largest lambda_p, B.5.2(3)): compression flange (outstand); lambda_p,cs = **1.92320**; section class (least favourable plate) **4**.

lambda is above the limit 1.60 (B.6): no CSM resistance (B.2). The engine must refuse.

### Case R2: RHS (cold-formed), major axis, grade 1.4301, {'B': 400, 'H': 400, 't': 3}

What it tests: lambda_p,cs above 1.60: refuse.

A = 4764.00 mm2, I = 1.2515e+08 mm4, W_el = 625743.5 mm3, W_pl = 709254.0 mm3 (sharp corners). Material: fy 210, fu 500, eps_y = 0.001050, eps_u = C3 (1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238, eps = sqrt(235/fy) = 1.0579.

| Plate | kind | k_sigma | b_bar | t | b_bar/t | sigma_cr,p (B.9) MPa | lambda_p | class (limits) |
|---|---|---|---|---|---|---|---|---|
| compression flange (internal, uniform) | internal_comp | 4.0 | 391 | 3 | 130.333 | 42.57 | 2.22117 | 4 (34.9 / 37.0 / 39.1) |
| web (internal, bending) | internal_bending | 23.9 | 391 | 3 | 130.333 | 254.33 | 0.90868 | 4 (76.2 / 80.4 / 104.7) |

Governing plate (largest lambda_p, B.5.2(3)): compression flange (internal, uniform); lambda_p,cs = **2.22117**; section class (least favourable plate) **4**.

lambda is above the limit 1.60 (B.6): no CSM resistance (B.2). The engine must refuse.

### Case R3: CHS, any axis, grade 1.4462, {'d': 300, 't': 1}

What it tests: lambda_c,cs above 0.60: refuse.

A = 939.34 mm2, I = 1.0497e+07 mm4, W_el = 69982.1 mm3, W_pl = (d^3 - d_i^3)/6 = 89401.3 mm3. Material: fy 450, fu 650, eps_y = 0.002250, eps_u = C3 (1 - fy/fu) = 0.30769 (B.5), E_sh = 4257.06 MPa (B.4), C1 eps_u/eps_y = 13.675, eps = sqrt(235/fy) = 0.7226.

CHS: sigma_cr,c = E/sqrt(3(1-nu^2)) 2t/d = 806.97 MPa (B.11); lambda_c,cs = sqrt(fy/sigma_cr,c) = 0.74675 (B.10); d/t = 300.00, class 4 (Table 7.4, limits 50 eps^2 = 26.1, 70 eps^2 = 36.6, 280 eps^2 = 146.2).

lambda is above the limit 0.60 (B.7): no CSM resistance (B.2). The engine must refuse.

### Case A1: welded unequal-flange I (top 150x14, bottom 100x10, web 8, h 300), major, grade 1.4301, compression: large flange in compression

A = 5308.00 mm2, I = 7.3747e+07 mm4, W_pl = 562039.5 mm3, W_el (fibre that yields first, I/y_max from the elastic axis) = 413319.0 mm3, alpha = 2.0 (Table B.2). Material: fy 210, fu 500, eps_y = 0.001050, eps_u = C3 (1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238, eps = sqrt(235/fy) = 1.0579.

Plate used for lambda_p,cs (plate containing the compression extreme fibre): large compression flange outstand, k_sigma = 0.43 (assumed), b_bar = 71, t = 14, sigma_cr,p = 3022.14 MPa, lambda_p,cs = **0.26360**.
Bound for the excluded plate (web, partly compressed (bound, k = 4 uniform)): lambda = 0.5880.

Strain limit: raw 30.3747, cap 15.000, eps_csm/eps_y = **15.0000**.

Elastic neutral axis: depth below the compression fibre x_el = 121.574 mm (of H = 300.0), plastic axis x_pl = 83.250 mm; eps_csm,t/eps_y (elastic axis, linear strain) = 22.0144; eps_csm,max/eps_y = 22.0144.

| Neutral axis | x mm | eps_csm,t/eps_y | eps_csm,max/eps_y | formula | M_csm,c,Rd kNm |
|---|---|---|---|---|---|
| equilibrium (B.6.3.3(3)) | 100.248 | 29.8885 | 29.8885 | B.20 | 143.2912 |
| mid-distance approximation | 102.412 | 28.9401 | 28.9401 | B.20 | 142.1065 |
| elastic axis only (reference) | 121.574 | 22.0144 | 22.0144 | B.20 with the elastic axis (no recalculation, for reference only) | 133.4453 |

The equilibrium tensile strain exceeds the material caps; the standard's text (B.6.3.3(2)) takes the maximum of eps_csm and eps_csm,t with no cap. Alternative readings (not used): tension strain capped at min(15, C1 eps_u/eps_y), as B.14: eps_csm,max/eps_y = 15.000, M = 124.6306 kNm; tension strain capped at C1 eps_u/eps_y: eps_csm,max/eps_y = 29.888, M = 143.2912 kNm.

### Case A2: welded unequal-flange I (top 150x14, bottom 100x10, web 8, h 300), major, grade 1.4301, compression: small flange in compression

A = 5308.00 mm2, I = 7.3747e+07 mm4, W_pl = 562039.5 mm3, W_el (fibre that yields first, I/y_max from the elastic axis) = 413319.0 mm3, alpha = 2.0 (Table B.2). Material: fy 210, fu 500, eps_y = 0.001050, eps_u = C3 (1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238, eps = sqrt(235/fy) = 1.0579.

Plate used for lambda_p,cs (plate containing the compression extreme fibre): small compression flange outstand, k_sigma = 0.43 (assumed), b_bar = 46, t = 10, sigma_cr,p = 3673.33 MPa, lambda_p,cs = **0.23910**.
Bound for the excluded plate (web, partly compressed (bound, k = 4 uniform)): lambda = 0.5880.

Strain limit: raw 43.1572, cap 15.000, eps_csm/eps_y = **15.0000**.

Elastic neutral axis: depth below the compression fibre x_el = 178.426 mm (of H = 300.0), plastic axis x_pl = 216.750 mm; eps_csm,t/eps_y (elastic axis, linear strain) = 10.2206; eps_csm,max/eps_y = 15.0000.

| Neutral axis | x mm | eps_csm,t/eps_y | eps_csm,max/eps_y | formula | M_csm,c,Rd kNm |
|---|---|---|---|---|---|
| equilibrium (B.6.3.3(3)) | 206.040 | 6.8404 | 15.0000 | B.20 | 124.6306 |
| mid-distance approximation | 197.588 | 7.7747 | 15.0000 | B.20 | 124.6306 |
| elastic axis only (reference) | 178.426 | 10.2206 | 15.0000 | B.20 with the elastic axis (no recalculation, for reference only) | 124.6306 |

### Case A3: welded unequal-flange I (top 150x14, bottom 100x10, web 8, h 300), major, grade 1.4462, compression: large flange in compression

A = 5308.00 mm2, I = 7.3747e+07 mm4, W_pl = 562039.5 mm3, W_el (fibre that yields first, I/y_max from the elastic axis) = 413319.0 mm3, alpha = 2.0 (Table B.2). Material: fy 450, fu 650, eps_y = 0.002250, eps_u = C3 (1 - fy/fu) = 0.30769 (B.5), E_sh = 4257.06 MPa (B.4), C1 eps_u/eps_y = 13.675, eps = sqrt(235/fy) = 0.7226.

Plate used for lambda_p,cs (plate containing the compression extreme fibre): large compression flange outstand, k_sigma = 0.43 (assumed), b_bar = 71, t = 14, sigma_cr,p = 3022.14 MPa, lambda_p,cs = **0.38588**.
Bound for the excluded plate (web, partly compressed (bound, k = 4 uniform)): lambda = 0.8607.

Strain limit: raw 7.7041, cap 13.675, eps_csm/eps_y = **7.7041**.

Elastic neutral axis: depth below the compression fibre x_el = 121.574 mm (of H = 300.0), plastic axis x_pl = 83.250 mm; eps_csm,t/eps_y (elastic axis, linear strain) = 11.3068; eps_csm,max/eps_y = 11.3068.

| Neutral axis | x mm | eps_csm,t/eps_y | eps_csm,max/eps_y | formula | M_csm,c,Rd kNm |
|---|---|---|---|---|---|
| equilibrium (B.6.3.3(3)) | 97.193 | 16.0757 | 16.0757 | B.20 | 283.9476 |
| mid-distance approximation | 102.412 | 14.8639 | 14.8639 | B.20 | 279.5465 |
| elastic axis only (reference) | 121.574 | 11.3068 | 11.3068 | B.20 with the elastic axis (no recalculation, for reference only) | 266.5439 |

The equilibrium tensile strain exceeds the material caps; the standard's text (B.6.3.3(2)) takes the maximum of eps_csm and eps_csm,t with no cap. Alternative readings (not used): tension strain capped at min(15, C1 eps_u/eps_y), as B.14: eps_csm,max/eps_y = 13.675, M = 275.2184 kNm; tension strain capped at C1 eps_u/eps_y: eps_csm,max/eps_y = 13.675, M = 275.2184 kNm.

### Case A4: welded unequal-flange I (top 150x14, bottom 100x10, web 8, h 300), major, grade 1.4462, compression: small flange in compression

A = 5308.00 mm2, I = 7.3747e+07 mm4, W_pl = 562039.5 mm3, W_el (fibre that yields first, I/y_max from the elastic axis) = 413319.0 mm3, alpha = 2.0 (Table B.2). Material: fy 450, fu 650, eps_y = 0.002250, eps_u = C3 (1 - fy/fu) = 0.30769 (B.5), E_sh = 4257.06 MPa (B.4), C1 eps_u/eps_y = 13.675, eps = sqrt(235/fy) = 0.7226.

Plate used for lambda_p,cs (plate containing the compression extreme fibre): small compression flange outstand, k_sigma = 0.43 (assumed), b_bar = 46, t = 10, sigma_cr,p = 3673.33 MPa, lambda_p,cs = **0.35001**.
Bound for the excluded plate (web, partly compressed (bound, k = 4 uniform)): lambda = 0.8607.

Strain limit: raw 10.9462, cap 13.675, eps_csm/eps_y = **10.9462**.

Elastic neutral axis: depth below the compression fibre x_el = 178.426 mm (of H = 300.0), plastic axis x_pl = 216.750 mm; eps_csm,t/eps_y (elastic axis, linear strain) = 7.4585; eps_csm,max/eps_y = 10.9462.

| Neutral axis | x mm | eps_csm,t/eps_y | eps_csm,max/eps_y | formula | M_csm,c,Rd kNm |
|---|---|---|---|---|---|
| equilibrium (B.6.3.3(3)) | 206.134 | 4.9845 | 10.9462 | B.20 | 265.2143 |
| mid-distance approximation | 197.588 | 5.6736 | 10.9462 | B.20 | 265.2143 |
| elastic axis only (reference) | 178.426 | 7.4585 | 10.9462 | B.20 with the elastic axis (no recalculation, for reference only) | 265.2143 |

### Case A5: welded T (h 70, b 150, tf 6, tw 6), major (not an axis of symmetry), h/b = 0.47, grade 1.4301, compression: flange in compression

A = 1284.00 mm2, I = 4.6349e+05 mm4, W_pl = 14544.2 mm3, W_el (fibre that yields first, I/y_max from the elastic axis) = 8198.6 mm3, alpha = 1.0 (Table B.2). Material: fy 210, fu 500, eps_y = 0.001050, eps_u = C3 (1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238, eps = sqrt(235/fy) = 1.0579.

Plate used for lambda_p,cs (plate containing the compression extreme fibre): flange outstand, k_sigma = 0.43 (assumed), b_bar = 72, t = 6, sigma_cr,p = 539.78 MPa, lambda_p,cs = **0.62374**.
Bound for the excluded plate (stem, mostly tension (bound, k = 0.43 uniform)): lambda = 0.5544.

Strain limit: raw 1.3675, cap 15.000, eps_csm/eps_y = **1.3675**.

Elastic neutral axis: depth below the compression fibre x_el = 13.467 mm (of H = 70.0), plastic axis x_pl = 4.280 mm; eps_csm,t/eps_y (elastic axis, linear strain) = 5.7405; eps_csm,max/eps_y = 5.7405.

| Neutral axis | x mm | eps_csm,t/eps_y | eps_csm,max/eps_y | formula | M_csm,c,Rd kNm |
|---|---|---|---|---|---|
| equilibrium (B.6.3.3(3)) | 4.825 | 18.4716 | 18.4716 | B.20 | 3.1432 |
| mid-distance approximation | 8.874 | 9.4201 | 9.4201 | B.20 | 2.8563 |
| elastic axis only (reference) | 13.467 | 5.7405 | 5.7405 | B.20 with the elastic axis (no recalculation, for reference only) | 2.6829 |

The equilibrium tensile strain exceeds the material caps; the standard's text (B.6.3.3(2)) takes the maximum of eps_csm and eps_csm,t with no cap. Alternative readings (not used): tension strain capped at min(15, C1 eps_u/eps_y), as B.14: eps_csm,max/eps_y = 15.000, M = 3.0422 kNm; tension strain capped at C1 eps_u/eps_y: eps_csm,max/eps_y = 18.472, M = 3.1432 kNm.

### Case A6: welded T (h 70, b 150, tf 6, tw 6), major (not an axis of symmetry), h/b = 0.47, grade 1.4301, compression: stem tip in compression

A = 1284.00 mm2, I = 4.6349e+05 mm4, W_pl = 14544.2 mm3, W_el (fibre that yields first, I/y_max from the elastic axis) = 8198.6 mm3, alpha = 1.0 (Table B.2). Material: fy 210, fu 500, eps_y = 0.001050, eps_u = C3 (1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238, eps = sqrt(235/fy) = 1.0579.

Plate used for lambda_p,cs (plate containing the compression extreme fibre): stem outstand, k_sigma = 0.43 (assumed), b_bar = 64, t = 6, sigma_cr,p = 683.15 MPa, lambda_p,cs = **0.55443**.

Strain limit: raw 2.0897, cap 15.000, eps_csm/eps_y = **2.0897**.

Elastic neutral axis: depth below the compression fibre x_el = 56.533 mm (of H = 70.0), plastic axis x_pl = 65.720 mm; eps_csm,t/eps_y (elastic axis, linear strain) = 0.4978; eps_csm,max/eps_y = 2.0897.

| Neutral axis | x mm | eps_csm,t/eps_y | eps_csm,max/eps_y | formula | M_csm,c,Rd kNm |
|---|---|---|---|---|---|
| equilibrium (B.6.3.3(3)) | 58.686 | 0.4029 | 2.0897 | B.20 | 2.2239 |
| mid-distance approximation | 61.126 | 0.3034 | 2.0897 | B.20 | 2.2239 |
| elastic axis only (reference) | 56.533 | 0.4978 | 2.0897 | B.20 with the elastic axis (no recalculation, for reference only) | 2.2239 |

### Case A7: welded T (h 70, b 150, tf 6, tw 6), major (not an axis of symmetry), h/b = 0.47, grade 1.4462, compression: flange in compression

A = 1284.00 mm2, I = 4.6349e+05 mm4, W_pl = 14544.2 mm3, W_el (fibre that yields first, I/y_max from the elastic axis) = 8198.6 mm3, alpha = 1.0 (Table B.2). Material: fy 450, fu 650, eps_y = 0.002250, eps_u = C3 (1 - fy/fu) = 0.30769 (B.5), E_sh = 4257.06 MPa (B.4), C1 eps_u/eps_y = 13.675, eps = sqrt(235/fy) = 0.7226.

Plate used for lambda_p,cs (plate containing the compression extreme fibre): flange outstand, k_sigma = 0.43 (assumed), b_bar = 72, t = 6, sigma_cr,p = 539.78 MPa, lambda_p,cs = **0.91306**.
Bound for the excluded plate (stem, mostly tension (bound, k = 0.43 uniform)): lambda = 0.8116.

Strain limit: raw 0.8315, cap 13.675, eps_csm/eps_y = **0.8315**.

Elastic neutral axis: depth below the compression fibre x_el = 13.467 mm (of H = 70.0), plastic axis x_pl = 4.280 mm; eps_csm,t/eps_y (elastic axis, linear strain) = 3.4904; eps_csm,max/eps_y = 3.4904.

| Neutral axis | x mm | eps_csm,t/eps_y | eps_csm,max/eps_y | formula | M_csm,c,Rd kNm |
|---|---|---|---|---|---|
| equilibrium (B.6.3.3(3)) | 6.218 | 8.5287 | 8.5287 | B.20 | 6.1830 |
| mid-distance approximation | 8.874 | 5.7277 | 5.7277 | B.20 | 5.8342 |
| elastic axis only (reference) | 13.467 | 3.4904 | 3.4904 | B.20 with the elastic axis (no recalculation, for reference only) | 5.3840 |

### Case A8: welded T (h 70, b 150, tf 6, tw 6), major (not an axis of symmetry), h/b = 0.47, grade 1.4462, compression: stem tip in compression

A = 1284.00 mm2, I = 4.6349e+05 mm4, W_pl = 14544.2 mm3, W_el (fibre that yields first, I/y_max from the elastic axis) = 8198.6 mm3, alpha = 1.0 (Table B.2). Material: fy 450, fu 650, eps_y = 0.002250, eps_u = C3 (1 - fy/fu) = 0.30769 (B.5), E_sh = 4257.06 MPa (B.4), C1 eps_u/eps_y = 13.675, eps = sqrt(235/fy) = 0.7226.

Plate used for lambda_p,cs (plate containing the compression extreme fibre): stem outstand, k_sigma = 0.43 (assumed), b_bar = 64, t = 6, sigma_cr,p = 683.15 MPa, lambda_p,cs = **0.81161**.

Strain limit: raw 0.9009, cap 13.675, eps_csm/eps_y = **0.9009**.

Elastic neutral axis: depth below the compression fibre x_el = 56.533 mm (of H = 70.0), plastic axis x_pl = 65.720 mm; eps_csm,t/eps_y (elastic axis, linear strain) = 0.2146; eps_csm,max/eps_y = 0.9009.

| Neutral axis | x mm | eps_csm,t/eps_y | eps_csm,max/eps_y | formula | M_csm,c,Rd kNm |
|---|---|---|---|---|---|
| equilibrium (B.6.3.3(3)) | 56.533 | 0.2146 | 0.9009 | B.19, no recalculation (eps_max <= eps_y) | 3.0217 |
| mid-distance approximation | 56.533 | 0.2146 | 0.9009 | B.19, no recalculation (eps_max <= eps_y) | 3.0217 |
| elastic axis only (reference) | 56.533 | 0.2146 | 0.9009 | B.19, no recalculation (eps_max <= eps_y) | 3.0217 |

### Case A9: welded T (h 100, b 90, tf 8, tw 8), major (not an axis of symmetry), h/b = 1.11, grade 1.4301, compression: flange in compression

A = 1456.00 mm2, I = 1.4329e+06 mm4, W_pl = 36728.0 mm3, W_el (fibre that yields first, I/y_max from the elastic axis) = 20259.5 mm3, alpha = 1.5 (Table B.2). Material: fy 210, fu 500, eps_y = 0.001050, eps_u = C3 (1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238, eps = sqrt(235/fy) = 1.0579.

Plate used for lambda_p,cs (plate containing the compression extreme fibre): flange outstand, k_sigma = 0.43 (assumed), b_bar = 41, t = 8, sigma_cr,p = 2959.29 MPa, lambda_p,cs = **0.26639**.
Bound for the excluded plate (stem, mostly tension (bound, k = 0.43 uniform)): lambda = 0.5978.

Strain limit: raw 29.2471, cap 15.000, eps_csm/eps_y = **15.0000**.

Elastic neutral axis: depth below the compression fibre x_el = 29.275 mm (of H = 100.0), plastic axis x_pl = 9.000 mm; eps_csm,t/eps_y (elastic axis, linear strain) = 36.2387; eps_csm,max/eps_y = 36.2387.

| Neutral axis | x mm | eps_csm,t/eps_y | eps_csm,max/eps_y | formula | M_csm,c,Rd kNm |
|---|---|---|---|---|---|
| equilibrium (B.6.3.3(3)) | 19.682 | 61.2106 | 61.2106 | B.20 | 10.6855 |
| mid-distance approximation | 19.137 | 63.3807 | 63.3807 | B.20 | 10.8185 |
| elastic axis only (reference) | 29.275 | 36.2387 | 36.2387 | B.20 with the elastic axis (no recalculation, for reference only) | 9.1513 |

The equilibrium tensile strain exceeds the material caps; the standard's text (B.6.3.3(2)) takes the maximum of eps_csm and eps_csm,t with no cap. Alternative readings (not used): tension strain capped at min(15, C1 eps_u/eps_y), as B.14: eps_csm,max/eps_y = 15.000, M = 7.8133 kNm; tension strain capped at C1 eps_u/eps_y: eps_csm,max/eps_y = 55.238, M = 10.3193 kNm.

### Case A10: welded T (h 100, b 90, tf 8, tw 8), major (not an axis of symmetry), h/b = 1.11, grade 1.4301, compression: stem tip in compression

A = 1456.00 mm2, I = 1.4329e+06 mm4, W_pl = 36728.0 mm3, W_el (fibre that yields first, I/y_max from the elastic axis) = 20259.5 mm3, alpha = 1.5 (Table B.2). Material: fy 210, fu 500, eps_y = 0.001050, eps_u = C3 (1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238, eps = sqrt(235/fy) = 1.0579.

Plate used for lambda_p,cs (plate containing the compression extreme fibre): stem outstand, k_sigma = 0.43 (assumed), b_bar = 92, t = 8, sigma_cr,p = 587.73 MPa, lambda_p,cs = **0.59775**.

Strain limit: raw 1.5939, cap 15.000, eps_csm/eps_y = **1.5939**.

Elastic neutral axis: depth below the compression fibre x_el = 70.725 mm (of H = 100.0), plastic axis x_pl = 91.000 mm; eps_csm,t/eps_y (elastic axis, linear strain) = 0.6598; eps_csm,max/eps_y = 1.5939.

| Neutral axis | x mm | eps_csm,t/eps_y | eps_csm,max/eps_y | formula | M_csm,c,Rd kNm |
|---|---|---|---|---|---|
| equilibrium (B.6.3.3(3)) | 72.710 | 0.5982 | 1.5939 | B.20 | 5.4857 |
| mid-distance approximation | 80.863 | 0.3772 | 1.5939 | B.20 | 5.4857 |
| elastic axis only (reference) | 70.725 | 0.6598 | 1.5939 | B.20 with the elastic axis (no recalculation, for reference only) | 5.4857 |

### Case A11: welded channel (h 200, b 75, tf 10, tw 6), minor (not an axis of symmetry), h/b = 2.67, grade 1.4462, compression: back (web) in compression

A = 2580.00 mm2, I = 1.4537e+06 mm4, W_pl = 50805.0 mm3, W_el (fibre that yields first, I/y_max from the elastic axis) = 27987.7 mm3, alpha = 1.0 (Table B.2). Material: fy 450, fu 650, eps_y = 0.002250, eps_u = C3 (1 - fy/fu) = 0.30769 (B.5), E_sh = 4257.06 MPa (B.4), C1 eps_u/eps_y = 13.675, eps = sqrt(235/fy) = 0.7226.

Plate used for lambda_p,cs (plate containing the compression extreme fibre): web (internal, uniform), k_sigma = 4.0 (assumed), b_bar = 180, t = 6, sigma_cr,p = 803.39 MPa, lambda_p,cs = **0.74842**.
Bound for the excluded plate (flange outstands, partly compressed (bound, k = 0.43)): lambda = 0.5250.

Strain limit: raw 0.9477, cap 13.675, eps_csm/eps_y = **0.9477**.

Elastic neutral axis: depth below the compression fibre x_el = 23.058 mm (of H = 75.0), plastic axis x_pl = 10.500 mm; eps_csm,t/eps_y (elastic axis, linear strain) = 2.1348; eps_csm,max/eps_y = 2.1348.

| Neutral axis | x mm | eps_csm,t/eps_y | eps_csm,max/eps_y | formula | M_csm,c,Rd kNm |
|---|---|---|---|---|---|
| equilibrium (B.6.3.3(3)) | 16.920 | 3.2530 | 3.2530 | B.20 | 18.4635 |
| mid-distance approximation | 16.779 | 3.2883 | 3.2883 | B.20 | 18.5028 |
| elastic axis only (reference) | 23.058 | 2.1348 | 2.1348 | B.20 with the elastic axis (no recalculation, for reference only) | 16.6878 |

### Case A12: welded channel (h 200, b 75, tf 10, tw 6), minor (not an axis of symmetry), h/b = 2.67, grade 1.4462, compression: flange tips in compression

A = 2580.00 mm2, I = 1.4537e+06 mm4, W_pl = 50805.0 mm3, W_el (fibre that yields first, I/y_max from the elastic axis) = 27987.7 mm3, alpha = 1.0 (Table B.2). Material: fy 450, fu 650, eps_y = 0.002250, eps_u = C3 (1 - fy/fu) = 0.30769 (B.5), E_sh = 4257.06 MPa (B.4), C1 eps_u/eps_y = 13.675, eps = sqrt(235/fy) = 0.7226.

Plate used for lambda_p,cs (plate containing the compression extreme fibre): flange outstands (tip free), k_sigma = 0.43 (assumed), b_bar = 69, t = 10, sigma_cr,p = 1632.59 MPa, lambda_p,cs = **0.52501**.

Strain limit: raw 2.5429, cap 13.675, eps_csm/eps_y = **2.5429**.

Elastic neutral axis: depth below the compression fibre x_el = 51.942 mm (of H = 75.0), plastic axis x_pl = 64.500 mm; eps_csm,t/eps_y (elastic axis, linear strain) = 1.1289; eps_csm,max/eps_y = 2.5429.

| Neutral axis | x mm | eps_csm,t/eps_y | eps_csm,max/eps_y | formula | M_csm,c,Rd kNm |
|---|---|---|---|---|---|
| equilibrium (B.6.3.3(3)) | 56.381 | 0.8397 | 2.5429 | B.20 | 17.4892 |
| mid-distance approximation | 58.221 | 0.7329 | 2.5429 | B.20 | 17.4892 |
| elastic axis only (reference) | 51.942 | 1.1289 | 2.5429 | B.20 with the elastic axis (no recalculation, for reference only) | 17.4892 |

### Case A13: welded channel (h 150, b 100, tf 10, tw 8), minor (not an axis of symmetry), h/b = 1.5, grade 1.4301, compression: back (web) in compression

A = 3040.00 mm2, I = 3.1200e+06 mm4, W_pl = 84320.0 mm3, W_el (fibre that yields first, I/y_max from the elastic axis) = 47462.0 mm3, alpha = 1.5 (Table B.2). Material: fy 210, fu 500, eps_y = 0.001050, eps_u = C3 (1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238, eps = sqrt(235/fy) = 1.0579.

Plate used for lambda_p,cs (plate containing the compression extreme fibre): web (internal, uniform), k_sigma = 4.0 (assumed), b_bar = 130, t = 8, sigma_cr,p = 2738.17 MPa, lambda_p,cs = **0.27694**.
Bound for the excluded plate (flange outstands, partly compressed (bound, k = 0.43)): lambda = 0.4782.

Strain limit: raw 25.4316, cap 15.000, eps_csm/eps_y = **15.0000**.

Elastic neutral axis: depth below the compression fibre x_el = 34.263 mm (of H = 100.0), plastic axis x_pl = 24.000 mm; eps_csm,t/eps_y (elastic axis, linear strain) = 28.7788; eps_csm,max/eps_y = 28.7788.

| Neutral axis | x mm | eps_csm,t/eps_y | eps_csm,max/eps_y | formula | M_csm,c,Rd kNm |
|---|---|---|---|---|---|
| equilibrium (B.6.3.3(3)) | 28.053 | 38.4709 | 38.4709 | B.20 | 21.4337 |
| mid-distance approximation | 29.132 | 36.4905 | 36.4905 | B.20 | 21.1477 |
| elastic axis only (reference) | 34.263 | 28.7788 | 28.7788 | B.20 with the elastic axis (no recalculation, for reference only) | 20.0297 |

The equilibrium tensile strain exceeds the material caps; the standard's text (B.6.3.3(2)) takes the maximum of eps_csm and eps_csm,t with no cap. Alternative readings (not used): tension strain capped at min(15, C1 eps_u/eps_y), as B.14: eps_csm,max/eps_y = 15.000, M = 17.9811 kNm; tension strain capped at C1 eps_u/eps_y: eps_csm,max/eps_y = 38.471, M = 21.4337 kNm.

### Case A14: welded channel (h 150, b 100, tf 10, tw 8), minor (not an axis of symmetry), h/b = 1.5, grade 1.4301, compression: flange tips in compression

A = 3040.00 mm2, I = 3.1200e+06 mm4, W_pl = 84320.0 mm3, W_el (fibre that yields first, I/y_max from the elastic axis) = 47462.0 mm3, alpha = 1.5 (Table B.2). Material: fy 210, fu 500, eps_y = 0.001050, eps_u = C3 (1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238, eps = sqrt(235/fy) = 1.0579.

Plate used for lambda_p,cs (plate containing the compression extreme fibre): flange outstands (tip free), k_sigma = 0.43 (assumed), b_bar = 92, t = 10, sigma_cr,p = 918.33 MPa, lambda_p,cs = **0.47820**.

Strain limit: raw 3.5591, cap 15.000, eps_csm/eps_y = **3.5591**.

Elastic neutral axis: depth below the compression fibre x_el = 65.737 mm (of H = 100.0), plastic axis x_pl = 76.000 mm; eps_csm,t/eps_y (elastic axis, linear strain) = 1.8551; eps_csm,max/eps_y = 3.5591.

| Neutral axis | x mm | eps_csm,t/eps_y | eps_csm,max/eps_y | formula | M_csm,c,Rd kNm |
|---|---|---|---|---|---|
| equilibrium (B.6.3.3(3)) | 74.543 | 1.2155 | 3.5591 | B.20 | 15.4160 |
| mid-distance approximation | 70.868 | 1.4630 | 3.5591 | B.20 | 15.4160 |
| elastic axis only (reference) | 65.737 | 1.8551 | 3.5591 | B.20 with the elastic axis (no recalculation, for reference only) | 15.4160 |

### Case A15: welded T (h 70, b 100, tf 10, tw 8), major (not an axis of symmetry), h/b = 0.7, grade 1.4301, compression: flange in compression

A = 1480.00 mm2, I = 5.4963e+05 mm4, W_pl = 18724.0 mm3, W_el (fibre that yields first, I/y_max from the elastic axis) = 10245.0 mm3, alpha = 1.0 (Table B.2). Material: fy 210, fu 500, eps_y = 0.001050, eps_u = C3 (1 - fy/fu) = 0.58000 (B.5), E_sh = 3160.76 MPa (B.4), C1 eps_u/eps_y = 55.238, eps = sqrt(235/fy) = 1.0579.

Plate used for lambda_p,cs (plate containing the compression extreme fibre): flange outstand, k_sigma = 0.43 (assumed), b_bar = 46, t = 10, sigma_cr,p = 3673.33 MPa, lambda_p,cs = **0.23910**.
Bound for the excluded plate (stem, mostly tension (bound, k = 0.43 uniform)): lambda = 0.3898.

Strain limit: raw 43.1572, cap 15.000, eps_csm/eps_y = **15.0000**.

Elastic neutral axis: depth below the compression fibre x_el = 16.351 mm (of H = 70.0), plastic axis x_pl = 7.400 mm; eps_csm,t/eps_y (elastic axis, linear strain) = 49.2149; eps_csm,max/eps_y = 49.2149.

| Neutral axis | x mm | eps_csm,t/eps_y | eps_csm,max/eps_y | formula | M_csm,c,Rd kNm |
|---|---|---|---|---|---|
| equilibrium (B.6.3.3(3)) | 8.894 | 103.0524 | 103.0524 | B.20 | 6.7133 |
| mid-distance approximation | 11.876 | 73.4160 | 73.4160 | B.20 | 5.7909 |
| elastic axis only (reference) | 16.351 | 49.2149 | 49.2149 | B.20 with the elastic axis (no recalculation, for reference only) | 5.0320 |

The equilibrium tensile strain exceeds the material caps; the standard's text (B.6.3.3(2)) takes the maximum of eps_csm and eps_csm,t with no cap. Alternative readings (not used): tension strain capped at min(15, C1 eps_u/eps_y), as B.14: eps_csm,max/eps_y = 15.000, M = 3.8994 kNm; tension strain capped at C1 eps_u/eps_y: eps_csm,max/eps_y = 55.238, M = 5.2218 kNm.


## 3. Step 2: comparison with the engine

Only after every Step 1 number above had been written was `src/stainless_csm` opened (for how to call it, not
for its formulas). The engine is `services.run_bending` with a `BendingForm`.

How the cases were fed in:

- Symmetric axis, template route (S1 to S15): the section template (welded I, RHS with r_o = 0, welded
  channel, welded T, CHS) with k_sigma per plate role (the plates are the template's, so every plate of the
  section is compared, compressed or not); W_el and W_pl left out so that the engine takes them from the
  template. Plate route: the same plates typed one by one (b_bar, t, k_sigma) with the hand W_el and W_pl typed.
  lambda_LT is a direct input (0.1, 0.3, 0.5); M_c,Rd is left out (the engine computes it by 8.2.4 from the
  template) or typed with the hand value.
- B.6.3.3 (A1 to A15): the engine asks for the section depth, the elastic and plastic neutral axes (typed, from
  the tension fibre) and the method. The hand elastic and plastic axes are typed; the equilibrium axis and the
  strains are the engine's own. T and channel use the template (the hand plate that contains the compression
  fibre is the only compression plate: the other role gets k_sigma = 1000 so that it cannot govern, and
  `hogging` selects which side is compressed). The unequal-flange I is not a template: it is drawn as nodes
  and links (the engine's thin-walled line model, links overlapping at the web, overlap counted twice), with the
  one governing plate typed and W_el, W_pl typed. For the equilibrium comparison of A1 to A4 the hand value is the
  equilibrium axis of that line model (script in the Step 1 method: rectangles length x thickness, overlap
  counted), and the exact-rectangle Step 1 value is compared at 0.5 %.
- Tolerance in the test file: 1e-4 relative (hand values are carried to double precision), 0.5 % where noted.

Result: every number agrees to better than 1e-4 (most to 1e-6) except the Class 4 M_c,Rd of S4 (0.16 %) and S10
(1.41 %), both explained below, and the unequal-flange equilibrium on the overlapped line model against the
exact rectangles (axis 0.3 to 0.6 %, tensile strain up to 0.9 %, moment 0.1 %), which is a geometry model
difference, not a formula one.

Differences are (engine / hand - 1) x 100. "Hand" for the symmetric tables is the Step 1 number as written.

### 2.1 Symmetric axis (B.6.3.2), template route, lambda_LT = 0.1

| Case | Quantity | Hand | Engine | Difference % |
|---|---|---|---|---|
| S1 | lambda_p,cs (governing plate web) | 0.23356 | 0.23356 | +0.0000 |
| S1 | eps_csm/eps_y raw (B.6/B.7) | 46.9562 | 46.9562 | +0.0000 |
| S1 | eps_csm/eps_y (cap Ω) | 15.0000 | 15.0000 | +0.0000 |
| S1 | W_el mm3 | 731481.0 | 731481.0 | -0.0000 |
| S1 | W_pl mm3 | 825248.0 | 825248.0 | +0.0000 |
| S1 | alpha (B.20) | 2.0 | 2.0 | +0.0000 |
| S1 | M_csm,c,Rd kNm | 188.3650 | 188.3650 | +0.0000 |
| S2 | lambda_p,cs (governing plate flange) | 0.26631 | 0.26631 | -0.0000 |
| S2 | eps_csm/eps_y raw (B.6/B.7) | 29.2785 | 29.2785 | +0.0000 |
| S2 | eps_csm/eps_y (cap C₁ε_u / ε_y) | 13.6752 | 13.6752 | +0.0000 |
| S2 | W_el mm3 | 1206385.9 | 1206385.9 | +0.0000 |
| S2 | W_pl mm3 | 1382832.0 | 1382832.0 | -0.0000 |
| S2 | alpha (B.20) | 2.0 | 2.0 | +0.0000 |
| S2 | M_csm,c,Rd kNm | 698.4680 | 698.4680 | -0.0000 |
| S3 | lambda_p,cs (governing plate flange) | 1.27347 | 1.27347 | +0.0000 |
| S3 | eps_csm/eps_y raw (B.6/B.7) | 0.6422 | 0.6422 | +0.0000 |
| S3 | eps_csm/eps_y (cap none) | 0.6422 | 0.6422 | +0.0000 |
| S3 | W_el mm3 | 844643.7 | 844643.7 | +0.0000 |
| S3 | W_pl mm3 | 935016.0 | 935016.0 | +0.0000 |
| S3 | alpha (B.19) | 2.0 | 2.0 | +0.0000 |
| S3 | M_csm,c,Rd kNm | 103.5550 | 103.5550 | +0.0000 |
| S4 | lambda_p,cs (governing plate web) | 0.97608 | 0.97608 | +0.0000 |
| S4 | eps_csm/eps_y raw (B.6/B.7) | 0.7922 | 0.7922 | +0.0000 |
| S4 | eps_csm/eps_y (cap none) | 0.7922 | 0.7922 | +0.0000 |
| S4 | W_el mm3 | 2438684.4 | 2438684.4 | +0.0000 |
| S4 | W_pl mm3 | 2633600.0 | 2633600.0 | +0.0000 |
| S4 | alpha (B.19) | 2.0 | 2.0 | +0.0000 |
| S4 | M_csm,c,Rd kNm | 368.8076 | 368.8076 | +0.0000 |
| S5 | lambda_p,cs (governing plate flange) | 0.73045 | 0.73045 | +0.0000 |
| S5 | eps_csm/eps_y raw (B.6/B.7) | 0.9613 | 0.9613 | +0.0000 |
| S5 | eps_csm/eps_y (cap none) | 0.9613 | 0.9613 | +0.0000 |
| S5 | W_el mm3 | 943573.3 | 943573.3 | +0.0000 |
| S5 | W_pl mm3 | 1068800.0 | 1068800.0 | -0.0000 |
| S5 | alpha (B.19) | 2.0 | 2.0 | +0.0000 |
| S5 | M_csm,c,Rd kNm | 371.0836 | 371.0836 | +0.0000 |
| S6 | lambda_p,cs (governing plate flange) | 0.38588 | 0.38588 | +0.0000 |
| S6 | eps_csm/eps_y raw (B.6/B.7) | 7.7041 | 7.7041 | +0.0000 |
| S6 | eps_csm/eps_y (cap none) | 7.7041 | 7.7041 | +0.0000 |
| S6 | W_el mm3 | 105154.7 | 105154.7 | +0.0000 |
| S6 | W_pl mm3 | 161852.0 | 161852.0 | +0.0000 |
| S6 | alpha (B.20) | 1.2 | 1.2 | +0.0000 |
| S6 | M_csm,c,Rd kNm | 70.3495 | 70.3495 | +0.0000 |
| S7 | lambda_p,cs (governing plate flange) | 0.37493 | 0.37493 | +0.0000 |
| S7 | eps_csm/eps_y raw (B.6/B.7) | 8.5452 | 8.5452 | +0.0000 |
| S7 | eps_csm/eps_y (cap none) | 8.5452 | 8.5452 | +0.0000 |
| S7 | W_el mm3 | 124028.6 | 124028.6 | -0.0000 |
| S7 | W_pl mm3 | 152128.0 | 152128.0 | -0.0000 |
| S7 | alpha (B.20) | 2.0 | 2.0 | +0.0000 |
| S7 | M_csm,c,Rd kNm | 31.7926 | 31.7926 | -0.0000 |
| S8 | lambda_p,cs (governing plate web) | 0.60656 | 0.60656 | +0.0000 |
| S8 | eps_csm/eps_y raw (B.6/B.7) | 1.5121 | 1.5121 | +0.0000 |
| S8 | eps_csm/eps_y (cap none) | 1.5121 | 1.5121 | +0.0000 |
| S8 | W_el mm3 | 302357.8 | 302357.8 | +0.0000 |
| S8 | W_pl mm3 | 390208.0 | 390208.0 | -0.0000 |
| S8 | alpha (B.20) | 2.0 | 2.0 | +0.0000 |
| S8 | M_csm,c,Rd kNm | 67.6264 | 67.6264 | -0.0000 |
| S9 | lambda_p,cs (governing plate web) | 0.92305 | 0.92305 | +0.0000 |
| S9 | eps_csm/eps_y raw (B.6/B.7) | 0.8251 | 0.8251 | +0.0000 |
| S9 | eps_csm/eps_y (cap none) | 0.8251 | 0.8251 | +0.0000 |
| S9 | W_el mm3 | 102483.3 | 102483.3 | -0.0000 |
| S9 | W_pl mm3 | 115250.0 | 115250.0 | -0.0000 |
| S9 | alpha (B.19) | 2.0 | 2.0 | +0.0000 |
| S9 | M_csm,c,Rd kNm | 34.5907 | 34.5907 | -0.0000 |
| S10 | lambda_p,cs (governing plate flange) | 1.08502 | 1.08502 | +0.0000 |
| S10 | eps_csm/eps_y raw (B.6/B.7) | 0.7308 | 0.7308 | +0.0000 |
| S10 | eps_csm/eps_y (cap none) | 0.7308 | 0.7308 | +0.0000 |
| S10 | W_el mm3 | 261131.3 | 261131.3 | +0.0000 |
| S10 | W_pl mm3 | 307854.0 | 307854.0 | +0.0000 |
| S10 | alpha (B.19) | 2.0 | 2.0 | +0.0000 |
| S10 | M_csm,c,Rd kNm | 36.4345 | 36.4345 | +0.0000 |
| S11 | lambda_p,cs (governing plate flange) | 0.52501 | 0.52501 | +0.0000 |
| S11 | eps_csm/eps_y raw (B.6/B.7) | 2.5429 | 2.5429 | +0.0000 |
| S11 | eps_csm/eps_y (cap none) | 2.5429 | 2.5429 | +0.0000 |
| S11 | W_el mm3 | 164660.0 | 164660.0 | +0.0000 |
| S11 | W_pl mm3 | 191100.0 | 191100.0 | +0.0000 |
| S11 | alpha (B.20) | 2.0 | 2.0 | +0.0000 |
| S11 | M_csm,c,Rd kNm | 78.7169 | 78.7169 | +0.0000 |
| S12 | lambda_p,cs (governing plate flange) | 0.62374 | 0.62374 | -0.0000 |
| S12 | eps_csm/eps_y raw (B.6/B.7) | 1.3675 | 1.3675 | +0.0000 |
| S12 | eps_csm/eps_y (cap none) | 1.3675 | 1.3675 | +0.0000 |
| S12 | W_el mm3 | 22515.4 | 22515.4 | +0.0000 |
| S12 | W_pl mm3 | 34326.0 | 34326.0 | +0.0000 |
| S12 | alpha (B.20) | 1.2 | 1.2 | +0.0000 |
| S12 | M_csm,c,Rd kNm | 5.0293 | 5.0293 | +0.0000 |
| S13 | lambda_p,cs (governing plate circular hollow section) | 0.46568 | 0.46568 | +0.0000 |
| S13 | eps_csm/eps_y raw (B.6/B.7) | 0.9209 | 0.9209 | +0.0000 |
| S13 | eps_csm/eps_y (cap none) | 0.9209 | 0.9209 | +0.0000 |
| S13 | W_el mm3 | 83810.5 | 83809.5 | -0.0013 |
| S13 | W_pl mm3 | 107138.3 | 107137.3 | -0.0009 |
| S13 | alpha (B.19) | 2.0 | 2.0 | +0.0000 |
| S13 | M_csm,c,Rd kNm | 14.7346 | 14.7344 | -0.0013 |
| S14 | lambda_p,cs (governing plate circular hollow section) | 0.24892 | 0.24892 | +0.0000 |
| S14 | eps_csm/eps_y raw (B.6/B.7) | 2.3181 | 2.3181 | +0.0000 |
| S14 | eps_csm/eps_y (cap none) | 2.3181 | 2.3181 | +0.0000 |
| S14 | W_el mm3 | 21524.9 | 21524.7 | -0.0013 |
| S14 | W_pl mm3 | 28236.0 | 28235.7 | -0.0009 |
| S14 | alpha (B.20) | 2.0 | 2.0 | +0.0000 |
| S14 | M_csm,c,Rd kNm | 11.2872 | 11.2871 | -0.0010 |
| S15 | lambda_p,cs (governing plate flange) | 0.33555 | 0.33555 | +0.0000 |
| S15 | eps_csm/eps_y raw (B.6/B.7) | 12.7411 | 12.7411 | +0.0000 |
| S15 | eps_csm/eps_y (cap none) | 12.7411 | 12.7411 | +0.0000 |
| S15 | W_el mm3 | 591394.6 | 591394.6 | +0.0000 |
| S15 | W_pl mm3 | 670752.0 | 670752.0 | +0.0000 |
| S15 | alpha (B.20) | 2.0 | 2.0 | +0.0000 |
| S15 | M_csm,c,Rd kNm | 165.6217 | 165.6217 | +0.0000 |

### 2.2 M_c,Rd of 8.2.4 (class and resistance), B.18 at lambda_LT = 0.3 and the gate at 0.5

| Case | Hand class | Engine class | Hand M_c,Rd kNm | Engine M_c,Rd kNm | Difference % | lambda_LT 0.3: hand | engine | lambda_LT 0.5: hand | engine |
|---|---|---|---|---|---|---|---|---|---|
| S1 | 1 | 1 | 157.5473 | 157.5473 | +0.0000 | 172.9562 | 172.9562 | M_c,Rd 157.5473 | refused |
| S2 | 1 | 1 | 565.7040 | 565.7040 | +0.0000 | 632.0860 | 632.0860 | M_c,Rd 565.7040 | refused |
| S3 | 4 | 4 | 105.6710 | 105.6710 | +0.0000 | M_c,Rd 105.6710 | refused (no CSM gain) | M_c,Rd 105.6710 | refused |
| S4 | 4 | 4 | 450.0575 | 449.3520 | -0.1568 | M_c,Rd 450.0575 | refused (no CSM gain) | M_c,Rd 450.0575 | refused |
| S5 | 4 | 4 | 354.9588 | 354.9588 | -0.0000 | 363.0212 | 363.0212 | M_c,Rd 354.9588 | refused |
| S6 | 1 | 1 | 66.2122 | 66.2122 | +0.0000 | 68.2808 | 68.2808 | M_c,Rd 66.2122 | refused |
| S7 | 1 | 1 | 29.0426 | 29.0426 | +0.0000 | 30.4176 | 30.4176 | M_c,Rd 29.0426 | refused |
| S8 | 3 | 3 | 57.7229 | 57.7229 | +0.0000 | 62.6746 | 62.6746 | M_c,Rd 57.7229 | refused |
| S9 | 4 | 4 | 34.1961 | 34.1961 | -0.0000 | 34.3934 | 34.3934 | M_c,Rd 34.1961 | refused |
| S10 | 4 | 4 | 40.6942 | 40.1196 | -1.4121 | M_c,Rd 40.6942 | refused (no CSM gain) | M_c,Rd 40.6942 | refused |
| S11 | 2 | 2 | 78.1773 | 78.1773 | +0.0000 | 78.4471 | 78.4471 | M_c,Rd 78.1773 | refused |
| S12 | 3 | 3 | 4.2984 | 4.2984 | +0.0000 | 4.6639 | 4.6639 | M_c,Rd 4.2984 | refused |
| S13 | 3 | 3 | 16.0002 | 16.0002 | +0.0000 | M_c,Rd 16.0002 | refused (no CSM gain) | M_c,Rd 16.0002 | refused |
| S14 | 2 | 2 | 11.5511 | 11.5511 | +0.0000 | M_c,Rd 11.5511 | refused (no CSM gain) | M_c,Rd 11.5511 | refused |
| S15 | 1 | 1 | 152.4436 | 152.4436 | +0.0000 | 159.0327 | 159.0327 | M_c,Rd 152.4436 | refused |

### 2.3 Refusals

| Case | Hand lambda | Engine |
|---|---|---|
| R1 | 1.9232 | NotApplicableError: The cross-section is too slender for the CSM: relative slenderness 1.923 is abov |
| R2 | 2.2212 | NotApplicableError: The cross-section is too slender for the CSM: relative slenderness 2.221 is abov |
| R3 | 0.7468 | NotApplicableError: The cross-section is too slender for the CSM: relative slenderness 0.747 is abov |

### 2.4 Not an axis of symmetry (B.6.3.3), lambda_LT = 0.1

Hand x is the depth of the design neutral axis below the compression fibre; the engine reports z from the tension fibre, converted here as depth - z. eps_t is eps_csm,t/eps_y of the design axis.

| Case | Method | Quantity | Hand | Engine | Difference % |
|---|---|---|---|---|---|
| A1 | equilibrium (line model) | lambda_p,cs | 0.26360 | 0.26360 | +0.0000 |
| A1 | equilibrium (line model) | eps_csm/eps_y | 15.0000 | 15.0000 | +0.0000 |
| A1 | equilibrium (line model) | eps_csm,t/eps_y elastic axis | 22.0144 | 22.0144 | +0.0000 |
| A1 | equilibrium (line model) | W_el mm3 (fibre that yields first) | 413319.0 | 413319.0 | +0.0000 |
| A1 | equilibrium (line model) | alpha | 2.0 | 2.0 | +0.0000 |
| A1 | equilibrium (line model) | x (design axis) | 99.947 | 99.947 | -0.0000 |
| A1 | equilibrium (line model) | eps_csm,t/eps_y design axis | 30.0240 | 30.0240 | +0.0000 |
| A1 | equilibrium (line model) | eps_csm,max/eps_y (B.20) | 30.0240 | 30.0240 | +0.0000 |
| A1 | equilibrium (line model) | M_csm,c,Rd kNm | 143.4605 | 143.4605 | +0.0000 |
| A1 | mid-distance | x (design axis) | 102.412 | 102.412 | -0.0000 |
| A1 | mid-distance | eps_csm,t/eps_y design axis | 28.9401 | 28.9401 | +0.0000 |
| A1 | mid-distance | eps_csm,max/eps_y (B.20) | 28.9401 | 28.9401 | +0.0000 |
| A1 | mid-distance | M_csm,c,Rd kNm | 142.1065 | 142.1065 | +0.0000 |
| A2 | equilibrium (line model) | lambda_p,cs | 0.23910 | 0.23910 | -0.0000 |
| A2 | equilibrium (line model) | eps_csm/eps_y | 15.0000 | 15.0000 | +0.0000 |
| A2 | equilibrium (line model) | eps_csm,t/eps_y elastic axis | 10.2206 | 10.2206 | +0.0000 |
| A2 | equilibrium (line model) | W_el mm3 (fibre that yields first) | 413319.0 | 413319.0 | +0.0000 |
| A2 | equilibrium (line model) | alpha | 2.0 | 2.0 | +0.0000 |
| A2 | equilibrium (line model) | x (design axis) | 206.608 | 206.608 | +0.0000 |
| A2 | equilibrium (line model) | eps_csm,t/eps_y design axis | 6.7804 | 6.7804 | +0.0000 |
| A2 | equilibrium (line model) | eps_csm,max/eps_y (B.20) | 15.0000 | 15.0000 | +0.0000 |
| A2 | equilibrium (line model) | M_csm,c,Rd kNm | 124.6306 | 124.6306 | +0.0000 |
| A2 | mid-distance | x (design axis) | 197.588 | 197.588 | +0.0000 |
| A2 | mid-distance | eps_csm,t/eps_y design axis | 7.7747 | 7.7747 | +0.0000 |
| A2 | mid-distance | eps_csm,max/eps_y (B.20) | 15.0000 | 15.0000 | +0.0000 |
| A2 | mid-distance | M_csm,c,Rd kNm | 124.6306 | 124.6306 | +0.0000 |
| A3 | equilibrium (line model) | lambda_p,cs | 0.38588 | 0.38588 | +0.0000 |
| A3 | equilibrium (line model) | eps_csm/eps_y | 7.7041 | 7.7041 | +0.0000 |
| A3 | equilibrium (line model) | eps_csm,t/eps_y elastic axis | 11.3068 | 11.3068 | +0.0000 |
| A3 | equilibrium (line model) | W_el mm3 (fibre that yields first) | 413319.0 | 413319.0 | +0.0000 |
| A3 | equilibrium (line model) | alpha | 2.0 | 2.0 | +0.0000 |
| A3 | equilibrium (line model) | x (design axis) | 96.800 | 96.800 | -0.0000 |
| A3 | equilibrium (line model) | eps_csm,t/eps_y design axis | 16.1723 | 16.1723 | +0.0000 |
| A3 | equilibrium (line model) | eps_csm,max/eps_y (B.20) | 16.1723 | 16.1723 | +0.0000 |
| A3 | equilibrium (line model) | M_csm,c,Rd kNm | 284.2982 | 284.2982 | +0.0000 |
| A3 | mid-distance | x (design axis) | 102.412 | 102.412 | -0.0000 |
| A3 | mid-distance | eps_csm,t/eps_y design axis | 14.8639 | 14.8639 | +0.0000 |
| A3 | mid-distance | eps_csm,max/eps_y (B.20) | 14.8639 | 14.8639 | +0.0000 |
| A3 | mid-distance | M_csm,c,Rd kNm | 279.5465 | 279.5465 | +0.0000 |
| A4 | equilibrium (line model) | lambda_p,cs | 0.35001 | 0.35001 | +0.0000 |
| A4 | equilibrium (line model) | eps_csm/eps_y | 10.9462 | 10.9462 | +0.0000 |
| A4 | equilibrium (line model) | eps_csm,t/eps_y elastic axis | 7.4585 | 7.4585 | +0.0000 |
| A4 | equilibrium (line model) | W_el mm3 (fibre that yields first) | 413319.0 | 413319.0 | +0.0000 |
| A4 | equilibrium (line model) | alpha | 2.0 | 2.0 | +0.0000 |
| A4 | equilibrium (line model) | x (design axis) | 206.705 | 206.705 | -0.0000 |
| A4 | equilibrium (line model) | eps_csm,t/eps_y design axis | 4.9405 | 4.9405 | +0.0000 |
| A4 | equilibrium (line model) | eps_csm,max/eps_y (B.20) | 10.9462 | 10.9462 | +0.0000 |
| A4 | equilibrium (line model) | M_csm,c,Rd kNm | 265.2143 | 265.2143 | +0.0000 |
| A4 | mid-distance | x (design axis) | 197.588 | 197.588 | +0.0000 |
| A4 | mid-distance | eps_csm,t/eps_y design axis | 5.6736 | 5.6736 | +0.0000 |
| A4 | mid-distance | eps_csm,max/eps_y (B.20) | 10.9462 | 10.9462 | +0.0000 |
| A4 | mid-distance | M_csm,c,Rd kNm | 265.2143 | 265.2143 | +0.0000 |
| A5 | equilibrium | lambda_p,cs | 0.62374 | 0.62374 | -0.0000 |
| A5 | equilibrium | eps_csm/eps_y | 1.3675 | 1.3675 | +0.0000 |
| A5 | equilibrium | eps_csm,t/eps_y elastic axis | 5.7405 | 5.7405 | +0.0000 |
| A5 | equilibrium | W_el mm3 (fibre that yields first) | 8198.6 | 8198.6 | -0.0000 |
| A5 | equilibrium | alpha | 1.0 | 1.0 | +0.0000 |
| A5 | equilibrium | x (design axis) | 4.825 | 4.825 | +0.0000 |
| A5 | equilibrium | eps_csm,t/eps_y design axis | 18.4716 | 18.4716 | -0.0000 |
| A5 | equilibrium | eps_csm,max/eps_y (B.20) | 18.4716 | 18.4716 | -0.0000 |
| A5 | equilibrium | M_csm,c,Rd kNm | 3.1432 | 3.1432 | -0.0000 |
| A5 | mid-distance | x (design axis) | 8.874 | 8.874 | +0.0000 |
| A5 | mid-distance | eps_csm,t/eps_y design axis | 9.4201 | 9.4201 | +0.0000 |
| A5 | mid-distance | eps_csm,max/eps_y (B.20) | 9.4201 | 9.4201 | +0.0000 |
| A5 | mid-distance | M_csm,c,Rd kNm | 2.8563 | 2.8563 | -0.0000 |
| A6 | equilibrium | lambda_p,cs | 0.55443 | 0.55443 | -0.0000 |
| A6 | equilibrium | eps_csm/eps_y | 2.0897 | 2.0897 | +0.0000 |
| A6 | equilibrium | eps_csm,t/eps_y elastic axis | 0.4978 | 0.4978 | +0.0000 |
| A6 | equilibrium | W_el mm3 (fibre that yields first) | 8198.6 | 8198.6 | -0.0000 |
| A6 | equilibrium | alpha | 1.0 | 1.0 | +0.0000 |
| A6 | equilibrium | x (design axis) | 58.686 | 58.686 | +0.0000 |
| A6 | equilibrium | eps_csm,t/eps_y design axis | 0.4029 | 0.4029 | +0.0000 |
| A6 | equilibrium | eps_csm,max/eps_y (B.20) | 2.0897 | 2.0897 | +0.0000 |
| A6 | equilibrium | M_csm,c,Rd kNm | 2.2239 | 2.2239 | -0.0000 |
| A6 | mid-distance | x (design axis) | 61.126 | 61.126 | +0.0000 |
| A6 | mid-distance | eps_csm,t/eps_y design axis | 0.3034 | 0.3034 | +0.0000 |
| A6 | mid-distance | eps_csm,max/eps_y (B.20) | 2.0897 | 2.0897 | +0.0000 |
| A6 | mid-distance | M_csm,c,Rd kNm | 2.2239 | 2.2239 | -0.0000 |
| A7 | equilibrium | lambda_p,cs | 0.91306 | 0.91306 | -0.0000 |
| A7 | equilibrium | eps_csm/eps_y | 0.8315 | 0.8315 | +0.0000 |
| A7 | equilibrium | eps_csm,t/eps_y elastic axis | 3.4904 | 3.4904 | +0.0000 |
| A7 | equilibrium | W_el mm3 (fibre that yields first) | 8198.6 | 8198.6 | -0.0000 |
| A7 | equilibrium | alpha | 1.0 | 1.0 | +0.0000 |
| A7 | equilibrium | x (design axis) | 6.218 | 6.218 | -0.0000 |
| A7 | equilibrium | eps_csm,t/eps_y design axis | 8.5287 | 8.5287 | +0.0000 |
| A7 | equilibrium | eps_csm,max/eps_y (B.20) | 8.5287 | 8.5287 | +0.0000 |
| A7 | equilibrium | M_csm,c,Rd kNm | 6.1830 | 6.1830 | -0.0000 |
| A7 | mid-distance | x (design axis) | 8.874 | 8.874 | +0.0000 |
| A7 | mid-distance | eps_csm,t/eps_y design axis | 5.7277 | 5.7277 | +0.0000 |
| A7 | mid-distance | eps_csm,max/eps_y (B.20) | 5.7277 | 5.7277 | +0.0000 |
| A7 | mid-distance | M_csm,c,Rd kNm | 5.8342 | 5.8342 | -0.0000 |
| A8 | equilibrium | lambda_p,cs | 0.81161 | 0.81161 | -0.0000 |
| A8 | equilibrium | eps_csm/eps_y | 0.9009 | 0.9009 | +0.0000 |
| A8 | equilibrium | eps_csm,t/eps_y elastic axis | 0.2146 | 0.2146 | +0.0000 |
| A8 | equilibrium | W_el mm3 (fibre that yields first) | 8198.6 | 8198.6 | -0.0000 |
| A8 | equilibrium | alpha | 1.0 | 1.0 | +0.0000 |
| A8 | equilibrium | x (design axis) | 56.533 | 56.533 | +0.0000 |
| A8 | equilibrium | eps_csm,t/eps_y design axis | 0.2146 | 0.2146 | +0.0000 |
| A8 | equilibrium | eps_csm,max/eps_y (B.19) | 0.9009 | 0.9009 | +0.0000 |
| A8 | equilibrium | M_csm,c,Rd kNm | 3.0217 | 3.0217 | -0.0000 |
| A8 | mid-distance | x (design axis) | 56.533 | 56.533 | +0.0000 |
| A8 | mid-distance | eps_csm,t/eps_y design axis | 0.2146 | 0.2146 | +0.0000 |
| A8 | mid-distance | eps_csm,max/eps_y (B.19) | 0.9009 | 0.9009 | +0.0000 |
| A8 | mid-distance | M_csm,c,Rd kNm | 3.0217 | 3.0217 | -0.0000 |
| A9 | equilibrium | lambda_p,cs | 0.26639 | 0.26639 | +0.0000 |
| A9 | equilibrium | eps_csm/eps_y | 15.0000 | 15.0000 | +0.0000 |
| A9 | equilibrium | eps_csm,t/eps_y elastic axis | 36.2387 | 36.2387 | +0.0000 |
| A9 | equilibrium | W_el mm3 (fibre that yields first) | 20259.5 | 20259.5 | -0.0000 |
| A9 | equilibrium | alpha | 1.5 | 1.5 | +0.0000 |
| A9 | equilibrium | x (design axis) | 19.682 | 19.682 | -0.0000 |
| A9 | equilibrium | eps_csm,t/eps_y design axis | 61.2106 | 61.2106 | +0.0000 |
| A9 | equilibrium | eps_csm,max/eps_y (B.20) | 61.2106 | 61.2106 | +0.0000 |
| A9 | equilibrium | M_csm,c,Rd kNm | 10.6855 | 10.6855 | +0.0000 |
| A9 | mid-distance | x (design axis) | 19.137 | 19.137 | -0.0000 |
| A9 | mid-distance | eps_csm,t/eps_y design axis | 63.3807 | 63.3807 | +0.0000 |
| A9 | mid-distance | eps_csm,max/eps_y (B.20) | 63.3807 | 63.3807 | +0.0000 |
| A9 | mid-distance | M_csm,c,Rd kNm | 10.8185 | 10.8185 | +0.0000 |
| A10 | equilibrium | lambda_p,cs | 0.59775 | 0.59775 | +0.0000 |
| A10 | equilibrium | eps_csm/eps_y | 1.5939 | 1.5939 | +0.0000 |
| A10 | equilibrium | eps_csm,t/eps_y elastic axis | 0.6598 | 0.6598 | +0.0000 |
| A10 | equilibrium | W_el mm3 (fibre that yields first) | 20259.5 | 20259.5 | -0.0000 |
| A10 | equilibrium | alpha | 1.5 | 1.5 | +0.0000 |
| A10 | equilibrium | x (design axis) | 72.710 | 72.710 | +0.0000 |
| A10 | equilibrium | eps_csm,t/eps_y design axis | 0.5982 | 0.5982 | +0.0000 |
| A10 | equilibrium | eps_csm,max/eps_y (B.20) | 1.5939 | 1.5939 | +0.0000 |
| A10 | equilibrium | M_csm,c,Rd kNm | 5.4857 | 5.4857 | -0.0000 |
| A10 | mid-distance | x (design axis) | 80.863 | 80.863 | +0.0000 |
| A10 | mid-distance | eps_csm,t/eps_y design axis | 0.3772 | 0.3772 | +0.0000 |
| A10 | mid-distance | eps_csm,max/eps_y (B.20) | 1.5939 | 1.5939 | +0.0000 |
| A10 | mid-distance | M_csm,c,Rd kNm | 5.4857 | 5.4857 | -0.0000 |
| A11 | equilibrium | lambda_p,cs | 0.74842 | 0.74842 | +0.0000 |
| A11 | equilibrium | eps_csm/eps_y | 0.9477 | 0.9477 | +0.0000 |
| A11 | equilibrium | eps_csm,t/eps_y elastic axis | 2.1348 | 2.1348 | +0.0000 |
| A11 | equilibrium | W_el mm3 (fibre that yields first) | 27987.7 | 27987.7 | -0.0000 |
| A11 | equilibrium | alpha | 1.0 | 1.0 | +0.0000 |
| A11 | equilibrium | x (design axis) | 16.920 | 16.920 | +0.0000 |
| A11 | equilibrium | eps_csm,t/eps_y design axis | 3.2530 | 3.2530 | +0.0000 |
| A11 | equilibrium | eps_csm,max/eps_y (B.20) | 3.2530 | 3.2530 | +0.0000 |
| A11 | equilibrium | M_csm,c,Rd kNm | 18.4635 | 18.4635 | -0.0000 |
| A11 | mid-distance | x (design axis) | 16.779 | 16.779 | -0.0000 |
| A11 | mid-distance | eps_csm,t/eps_y design axis | 3.2883 | 3.2883 | +0.0000 |
| A11 | mid-distance | eps_csm,max/eps_y (B.20) | 3.2883 | 3.2883 | +0.0000 |
| A11 | mid-distance | M_csm,c,Rd kNm | 18.5028 | 18.5028 | +0.0000 |
| A12 | equilibrium | lambda_p,cs | 0.52501 | 0.52501 | +0.0000 |
| A12 | equilibrium | eps_csm/eps_y | 2.5429 | 2.5429 | +0.0000 |
| A12 | equilibrium | eps_csm,t/eps_y elastic axis | 1.1289 | 1.1289 | +0.0000 |
| A12 | equilibrium | W_el mm3 (fibre that yields first) | 27987.7 | 27987.7 | -0.0000 |
| A12 | equilibrium | alpha | 1.0 | 1.0 | +0.0000 |
| A12 | equilibrium | x (design axis) | 56.381 | 56.381 | +0.0000 |
| A12 | equilibrium | eps_csm,t/eps_y design axis | 0.8397 | 0.8397 | -0.0000 |
| A12 | equilibrium | eps_csm,max/eps_y (B.20) | 2.5429 | 2.5429 | +0.0000 |
| A12 | equilibrium | M_csm,c,Rd kNm | 17.4892 | 17.4892 | +0.0000 |
| A12 | mid-distance | x (design axis) | 58.221 | 58.221 | +0.0000 |
| A12 | mid-distance | eps_csm,t/eps_y design axis | 0.7329 | 0.7329 | +0.0000 |
| A12 | mid-distance | eps_csm,max/eps_y (B.20) | 2.5429 | 2.5429 | +0.0000 |
| A12 | mid-distance | M_csm,c,Rd kNm | 17.4892 | 17.4892 | +0.0000 |
| A13 | equilibrium | lambda_p,cs | 0.27694 | 0.27694 | +0.0000 |
| A13 | equilibrium | eps_csm/eps_y | 15.0000 | 15.0000 | +0.0000 |
| A13 | equilibrium | eps_csm,t/eps_y elastic axis | 28.7788 | 28.7788 | -0.0000 |
| A13 | equilibrium | W_el mm3 (fibre that yields first) | 47462.0 | 47462.0 | -0.0000 |
| A13 | equilibrium | alpha | 1.5 | 1.5 | +0.0000 |
| A13 | equilibrium | x (design axis) | 28.053 | 28.053 | -0.0000 |
| A13 | equilibrium | eps_csm,t/eps_y design axis | 38.4709 | 38.4709 | +0.0000 |
| A13 | equilibrium | eps_csm,max/eps_y (B.20) | 38.4709 | 38.4709 | +0.0000 |
| A13 | equilibrium | M_csm,c,Rd kNm | 21.4337 | 21.4337 | +0.0000 |
| A13 | mid-distance | x (design axis) | 29.132 | 29.132 | +0.0000 |
| A13 | mid-distance | eps_csm,t/eps_y design axis | 36.4905 | 36.4905 | +0.0000 |
| A13 | mid-distance | eps_csm,max/eps_y (B.20) | 36.4905 | 36.4905 | +0.0000 |
| A13 | mid-distance | M_csm,c,Rd kNm | 21.1477 | 21.1477 | -0.0000 |
| A14 | equilibrium | lambda_p,cs | 0.47820 | 0.47820 | -0.0000 |
| A14 | equilibrium | eps_csm/eps_y | 3.5591 | 3.5591 | +0.0000 |
| A14 | equilibrium | eps_csm,t/eps_y elastic axis | 1.8551 | 1.8551 | +0.0000 |
| A14 | equilibrium | W_el mm3 (fibre that yields first) | 47462.0 | 47462.0 | -0.0000 |
| A14 | equilibrium | alpha | 1.5 | 1.5 | +0.0000 |
| A14 | equilibrium | x (design axis) | 74.543 | 74.543 | +0.0000 |
| A14 | equilibrium | eps_csm,t/eps_y design axis | 1.2155 | 1.2155 | +0.0000 |
| A14 | equilibrium | eps_csm,max/eps_y (B.20) | 3.5591 | 3.5591 | +0.0000 |
| A14 | equilibrium | M_csm,c,Rd kNm | 15.4160 | 15.4160 | -0.0000 |
| A14 | mid-distance | x (design axis) | 70.868 | 70.868 | +0.0000 |
| A14 | mid-distance | eps_csm,t/eps_y design axis | 1.4630 | 1.4630 | +0.0000 |
| A14 | mid-distance | eps_csm,max/eps_y (B.20) | 3.5591 | 3.5591 | +0.0000 |
| A14 | mid-distance | M_csm,c,Rd kNm | 15.4160 | 15.4160 | -0.0000 |
| A15 | equilibrium | lambda_p,cs | 0.23910 | 0.23910 | -0.0000 |
| A15 | equilibrium | eps_csm/eps_y | 15.0000 | 15.0000 | +0.0000 |
| A15 | equilibrium | eps_csm,t/eps_y elastic axis | 49.2149 | 49.2149 | +0.0000 |
| A15 | equilibrium | W_el mm3 (fibre that yields first) | 10245.0 | 10245.0 | +0.0000 |
| A15 | equilibrium | alpha | 1.0 | 1.0 | +0.0000 |
| A15 | equilibrium | x (design axis) | 8.894 | 8.894 | -0.0000 |
| A15 | equilibrium | eps_csm,t/eps_y design axis | 103.0524 | 103.0524 | +0.0000 |
| A15 | equilibrium | eps_csm,max/eps_y (B.20) | 103.0524 | 103.0524 | +0.0000 |
| A15 | equilibrium | M_csm,c,Rd kNm | 6.7133 | 6.7133 | +0.0000 |
| A15 | mid-distance | x (design axis) | 11.876 | 11.876 | +0.0000 |
| A15 | mid-distance | eps_csm,t/eps_y design axis | 73.4160 | 73.4160 | +0.0000 |
| A15 | mid-distance | eps_csm,max/eps_y (B.20) | 73.4160 | 73.4160 | +0.0000 |
| A15 | mid-distance | M_csm,c,Rd kNm | 5.7909 | 5.7909 | -0.0000 |

## 4. Discrepancies and readings that differ

None of the CSM bending formulas disagree (B.18, B.19, B.20, Table B.2, the strain limit, the B.6.3.3
procedure, the equilibrium axis, the mid-distance approximation). What differs:

**D1. M_c,Rd of the Class 4 sections S10 (and S4): my Step 1 error, not an engine error.**
S10 (RHS 200 x 300 x 3, 1.4301, cold-formed): Step 1 M_c,Rd = 40.6942 kNm, engine 40.1196 kNm (-1.41 %).
S4 (welded I 600 x 200, tf 20, tw 4): Step 1 450.0575 kNm, engine 449.3520 kNm (-0.157 %, inside 0.5 %).
Diagnosis: in Step 1 the web of a Class 4 section was given psi = -1 (k_sigma = 23.9) as if the neutral axis were
at mid-depth. Clause 8.2.2(5) says the stress ratio psi is "determined in accordance with EN 1993-1-5:2024,
6.4.1(3) and 6.4.1(4)" (not in the supplied text); the engine iterates psi on the effective section ("the
stress ratio of each plate is iterated on the effective section"). In S10 the reduced compression flange shifts
the neutral axis towards the tension side (psi of the web about -0.85, k_sigma about 20.2), which pushes the web
(near its Class 3 limit, lambda_p = 0.677 against 0.716 at psi = -1) over its limit; in S4 the slender web
loses more as the axis moves. I repeated the hand calculation after Step 2 with the psi iteration (psi from the
effective centroid of the previous pass, k_sigma = 7.81 - 6.29 psi + 9.78 psi^2 for -1 < psi < 0, assumed from
EN 1993-1-5:2006 Table 4.1; the effective web b_eff = rho b_c, b_c = c/(1 - psi), b_e1 = 0.4 b_eff, b_e2 =
0.6 b_eff): S4 converges in 3 passes to 449.3520 kNm (engine 449.3520), S10 in 7 passes to 40.1207 kNm (engine
40.1196, difference 3e-5). The engine is right, the Step 1 numbers were a first pass. The S3 and S5 flange-governed
I-sections are unaffected (web lambda_p 0.45 and 0.49 against a limit of 0.65, so rho stays 1 at any psi).
In the test file the Step 1 value of S10 is an `xfail(strict=True)` test and the iterated values for S4 and S10
are separate passing tests. B.18 never saw the difference (S10 gives no B.18 result either way: M_csm = 36.43 kNm
is below both M_c,Rd values).

**D2. Reading difference, same outcome: what the CSM returns when it gives no gain.**
- lambda_LT > 0.4: the standard's B.6.3.1 stops at 0.4; Step 1 returned M_c,Rd (8.2.4) as the section
  resistance. The engine raises `NotApplicableError` ("B.6.3.1 does not apply; use 8.2.4"). Both say: no CSM
  gain, use 8.2.4. The test asserts the refusal for every case at lambda_LT = 0.5.
- 0.2 < lambda_LT <= 0.4 with M_csm,c,Rd not greater than M_c,Rd (S3, S4, S10, S13, S14): B.6.3.1(2) interpolates
  only "if M_csm,c,Rd ... is greater than ... M_c,Rd". Step 1 returned M_c,Rd; the engine raises
  `NotApplicableError` ("the CSM gives no bending resistance here; use M_c,Rd of 8.2.4"). Same outcome.
- lambda_LT <= 0.2 with M_csm,c,Rd below M_c,Rd (S3, S4, S10, S13, S14): B.6.3.1(1) says the CSM resistance
  "should be determined from" B.6.3.2/B.6.3.3; the hand and the engine both return the literal M_csm (for S3:
  103.555 kNm, below M_c,Rd = 105.671 kNm). B.3(1) says the 8.2 resistances "may be replaced", so a user would
  take the larger; the standard does not say so in B.6.3.1, and the engine does not take the maximum. Worth a
  note in the UI (an explicit "M_c,Rd is higher, use it" line) rather than a code change.

**D3. Unequal-flange I, equilibrium on the drawn section (not a defect).**
The engine draws a custom section as links (rectangles length x thickness, overlap at the junction counted
twice). The hand equilibrium of that line model matches the engine to better than 1e-4; the exact sharp-corner
rectangles of Step 1 give an axis 0.3 to 0.6 % different and a tensile strain up to 0.9 % different (A3: 16.08
against 16.17), the moment 0.1 %. Inside the brief's 0.5 % for moment and axis; the tensile strain is outside 0.5 %
and is compared at 1 % in the test. The T, channel and I templates have exact outlines and agree to 1e-6.

## 5. Things the standard does not settle (and what the engine did)

1. **k_sigma is not in the supplied text** (EN 1993-1-5:2024, 6.4.1 missing): 4.0, 0.43, 23.9 assumed; for the
   stress-gradient outstands (I and T minor axis, channel flanges) 0.43 is conservative. The engine takes k_sigma
   as an input, so the same values were passed. The psi-dependent k_sigma of the Class 4 web iteration is also
   EN 1993-1-5:2006 (D1).
2. **sigma_cr,cs is the plate value (B.5.2(3)).** The engine does the same when plates are given; a finite strip
   value would raise the slenderness limit margin and lower lambda_p,cs.
3. **Which plates count in B.6.3.3.** With a template the engine takes every plate of the section with the k_sigma
   of its role. For the T stem in tension or the channel web in tension the user has to give a very large k_sigma
   (as done here) or the tension plate can govern the slenderness (T with the stem compressed, A6: template with
   both plates at 0.43 gives lambda 0.6237 from the flange, hand 0.5544 from the stem). The standard (B.5.2(3)) says
   "the most slender constituent plate element", which does not exclude tension plates, so the engine's reading is
   the more literal one and the hand reading is the more physical one. Not a defect; worth a note in the UI.
4. **Tension strain in B.6.3.3 is not capped** by the standard (B.6.3.3(2) takes the maximum of eps_csm and
   eps_csm,t), and the engine adds no cap (A15: eps_csm,t/eps_y = 103 against C1 eps_u/eps_y = 55.2 and 15; A1, A3,
   A5, A9, A13: tension strains above 15 or the material cap). Capping at min(15, C1 eps_u/eps_y) as B.14 does would
   lower the moment by 42 % in A15 (3.899 kNm against 6.713 kNm) and by 13 % in A1 (124.63 against 143.29).
   Physically the formula then credits a tension strain beyond what the B.4 curve allows (f_csm above f_u at 103).
   This is the largest open question for the standard, not for the engine.
5. **W_el for B.6.3.3** is I/y_max from the elastic axis (largest distance from the centroid) in both hand and
   engine; the first-yield fibre may differ from the fibre of the larger strain after the axis has moved (A5: the
   tension fibre is the farthest at the elastic axis and the strain governs there, consistent).
6. **B.6.3.1(1)** cross-refers to itself ("from B.6.3.1 or B.6.3.2"); read as B.6.3.2 or B.6.3.3 (the engine
   follows the same reading).
7. **Table B.2** has no row for an unequal-flange I; the I-section major-axis row (alpha 2.0) was used by hand and
   by the engine (it takes the type table).
8. **Class 4 effective section** (8.2.2(5)): the web psi iteration (D1), the placing of the ineffective width of a
   web (b_e1 = 0.4 b_eff, b_e2 = 0.6 b_eff, EN 1993-1-5 Table 4.1) and "W_eff,min" are from EN 1993-1-5, which is
   not in the supplied text; hand and engine agree once the iteration is included.
9. **The mid-distance approximation** differs from equilibrium by up to 14 % in the moment (A15: 5.791 against
   6.713 kNm; A5 9 %; A1 0.8 %): it is the standard's own approximation, and both agree with the engine for each
   method, so the engine is correct for either choice; the UI should present equilibrium as the primary method.

## 6. Test file and counts

`tests/test_independent_csm_bending.py`: 136 tests collected, 135 pass, 1 xfail(strict) (S10 Step 1 M_c,Rd,
D1). Full suite (`QT_QPA_PLATFORM=offscreen .venv/bin/pytest -q -x -p no:cacheprovider`): 2181 passed, 2 xfailed (this file's one and another check's), no failure.
