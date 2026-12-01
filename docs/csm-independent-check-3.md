# Independent hand check of the combined loading clauses of EN 1993-1-4:2025 Annex B (CSM)

Check number 3. Scope: B.6.4 combined bending and axial force, B.6.4.1 (RHS, B.21 to B.24), B.6.4.2 (I sections, B.25 to B.27, B.23 with the I section exponents, B.24), B.6.4.3 (CHS, B.28, B.29), the inputs they reuse (B.4, B.5, B.6.2, B.6.3, B.15 to B.20, Table B.1, Table B.2), the limits N = 0 and M = 0, and the strain limits of 7.4.3.5 (Formulae 7.8 to 7.12, and the bi-linear and Ramberg-Osgood limits B.6 and 7.9).

Method. Step 1 (sections 0 to 6) was done from the text of EN 1993-1-4:2025 (read as extracted text, with the formulae of B.5, B.6.3, B.6.4 and 7.4.3.5 also read as page images) and plain section dimensions only, with a scratch script of plain arithmetic that imports nothing from `stainless_csm`. Nothing under `src/stainless_csm/` and no test that calls it was opened until every Step 1 number below had been written down. Step 2 (section 7 onwards) calls the engine and compares. The test file `tests/test_independent_csm_combined.py` hard-codes the Step 1 numbers.

Units: mm, N, MPa; resistances in kN and kNm. E = 200 000 MPa, nu = 0.3 (5.1.5), gamma_M0 = 1.10 (6.1 note), Omega = 15 (7.4.3.5 note) unless stated. Axis convention of B.6.4: y-y major axis, z-z minor axis. Only the cross-section level is checked, so the member slenderness conditions of B.6.3.1 (lambda_LT <= 0.2) are assumed to hold.

## 0. Readings of the standard and ambiguities

1. Plate buckling stress. B.5.2(3) allows sigma_cr,cs to be taken conservatively as the plate buckling stress of the most slender constituent plate, Formula B.9 with the flat width, k_sigma from EN 1993-1-5:2024, 6.4.1. That clause is not in the supplied text, so k_sigma was taken from the classical EN 1993-1-5 Table 4.1 and 4.2 (this is the reading to be confirmed). Used: internal plate, uniform compression k = 4.0; internal plate with psi = -1 (web in bending, neutral axis at mid-depth) k = 23.9; outstand in uniform compression k = 0.43; outstand with free edge in compression and psi = (stress at root)/(stress at tip) k = 0.57 - 0.21 psi + 0.07 psi^2 (minor axis bending of an I section, psi = tw/b, the root of the half flange being at tw/2 from the neutral axis and the tip at b/2; the web is practically unstressed and excluded). B.5.2(2) (numerical or the expressions of reference [9]) cannot be done by hand.
2. Flat widths (8.2.2(5), B.9). Welded I sections and RHS with sharp corners are used so that no corner radius enters: web flat width h - 2tf, flange outstand (b - tw)/2, RHS flat widths B - 2t and H - 2t (inside faces), no radii. CHS: B.11 with d = external diameter.
3. Which lambda_p,cs decides the limit 0.60 (RHS, I section) and 0.27 (CHS) in B.6.4. The standard gives one lambda_p,cs for the cross-section, but sigma_cr,cs is a function of the stress distribution, so for compression and for bending different lambda arise. Primary reading R1: the limit is tested with the largest lambda among the actions that are present (N, and My and/or Mz). Alternative R2: tested with the lambda of the bending action only. Alternative R3: with the compression lambda only. R1 equals R3 in every case here except where bending governs. For the CHS there is one lambda. Cases where the reading changes the clause are marked sensitivity cases (section 4).
4. lambda used for each resistance. N_csm,Rd is computed with the compression lambda (uniform stress, all plates). M_csm,y,Rd and M_csm,z,Rd with the lambda of the corresponding bending action (flange as uniformly compressed plate, web psi = -1). B.5.1 gives epsilon_csm/epsilon_y from this lambda, so each resistance has its own strain limit. The range 0.68 < lambda <= 1.60 and lambda <= 0.68 follow B.6 and the epsilon_csm/epsilon_y < 1 branch (B.15, B.19) is used when it occurs. B.15 to B.20 are applied literally.
5. a, a_w, a_f. I section: a = (A - 2 b tf)/A with b the flange width, capped at 0.5. RHS: a_w = (A - 2 b t)/A, a_f = (A - 2 h t)/A, each capped at 0.5, b = overall width B and h = overall depth H (y-y is the major axis, H >= B). With H > B the raw a_w exceeds 0.5 and the cap binds in every RHS case here (a_w raw = 0.579, capped 0.5).
6. B.25 'but M_N,csm,y,Rd < M_csm,y,Rd' (strict) and B.21 '<= M_csm,y,Rd'. Read as a cap: M_N = min(M_csm (1 - n)/(1 - 0.5 a), M_csm). At n = 0 the bracket exceeds 1 and the cap gives M_N = M_csm.
7. Criterion value. B.21, B.22, B.25, B.26, B.27, B.28 are written M_Ed <= M_N,csm,Rd: the value reported here is M_Ed / M_N,csm,Rd. B.23: the left hand side [My/MN,y]^alpha_y + [Mz/MN,z]^alpha_z. B.24 and B.29: the left hand sides (sums). Satisfied means value <= 1 and n_csm = N_Ed / N_csm,Rd <= 1 (B.21 to B.23, B.25 to B.28 do not state n <= 1 but 1 - n < 0 would give a negative resistance; the check n <= 1 is added by reading).
8. B.28 is stated for lambda_c,cs <= 0.27 and B.7 changes branch at 0.30: lambda_c,cs between 0.27 and 0.30 uses the first branch of B.7 but the linear B.29. Used as written.
9. 7.9 lists C1 as a symbol but the formula contains no C1 term (B.6 has min(Omega, C1 eps_u/eps_y)). Read literally: 7.9 is limited by Omega only. Both readings are computed in section 6.
10. B.23 for the I section (B.6.4.2(2)): alpha_csm,y = 2, alpha_csm,z = 5 n_csm but >= 1.

## 1. Material parameters (B.4, B.5, Table B.1, Table 5.1)

| Grade | fy | fu | C1 | C2 | C3 | eps_y = fy/E | eps_u = C3 (1 - fy/fu) | C1 eps_u/eps_y | E_sh = (fu - fy)/(C2 eps_u - eps_y) |
|---|---|---|---|---|---|---|---|---|---|
| austenitic 1.4301 (SC210) | 210 | 500 | 0.1 | 0.16 | 1.0 | 0.001050 | 0.58000 | 55.238 | 3160.8 |
| duplex 1.4462 (SC450) | 450 | 650 | 0.1 | 0.16 | 1.0 | 0.002250 | 0.30769 | 13.675 | 4257.1 |
| ferritic 1.4003 (Table 5.1 note b) | 250 | 450 | 0.4 | 0.45 | 0.6 | 0.001250 | 0.26667 | 85.333 | 1684.2 |

Min(Omega = 15, C1 eps_u/eps_y): austenitic 15 (Omega governs, C1 eps_u/eps_y = 55.2), duplex 13.675 (the material limit governs), ferritic 15 (Omega governs, 85.3).

## 2. Sections, gross properties and slenderness

I sections (welded, doubly symmetric): A = 2 b tf + (h - 2 tf) tw; Wel,y = 2 Iy/h with Iy = b h^3/12 - (b - tw)(h - 2tf)^3/12; Wpl,y = b tf (h - tf) + tw (h - 2tf)^2/4; Wel,z = 2 Iz/b with Iz = 2 tf b^3/12 + (h - 2tf) tw^3/12; Wpl,z = tf b^2/2 + (h - 2tf) tw^2/4. RHS (sharp corners): A = 2t(H + B) - 4t^2, Wel,y = (B H^3 - (B - 2t)(H - 2t)^3)/(6H), Wpl,y = B H^2/4 - (B - 2t)(H - 2t)^2/4, and y <-> z with H <-> B for the minor axis. CHS: A = pi/4 (d^2 - (d - 2t)^2), Wel = pi (d^4 - (d - 2t)^4)/(32 d), Wpl = (d^3 - (d - 2t)^3)/6.

| Section | A mm2 | Wel,y mm3 | Wpl,y mm3 | Wel,z mm3 | Wpl,z mm3 | a (raw) |
|---|---|---|---|---|---|---|
| I h,b,tf,tw = 200 x 150 x 12 x 10 | 5360 | 363959 | 415840 | 90196 | 139400 | a = 0.3284 |
| I h,b,tf,tw = 400 x 200 x 8 x 5 | 5120 | 732706 | 811520 | 106707 | 162400 | - |
| RHS H,B,t = 300 x 100 x 3 | 2364 | 172919 | 218754 | 93014 | 100554 | - |
| CHS d,t = 200 x 1 | 625.2 | 30948 | 39601 | same | same | - |
| I h,b,tf,tw = 240 x 160 x 14 x 10 | 6600 | 543487 | 618600 | 119688 | 184500 | a = 0.3212 |
| I h,b,tf,tw = 300 x 150 x 10 x 6 | 4680 | 493840 | 552600 | 75067 | 115020 | a = 0.3590 |
| I h,b,tf,tw = 300 x 100 x 8 x 20 | 7280 | 481942 | 636880 | 30453 | 68400 | a = 0.7802 |
| RHS H,B,t = 120 x 80 x 5 | 1900 | 62597 | 76250 | 49396 | 57250 | a_w = 0.5789, a_f = 0.3684 |
| RHS H,B,t = 200 x 100 x 10 | 5600 | 277867 | 352000 | 179733 | 212000 | a_w = 0.6429, a_f = 0.2857 |
| RHS H,B,t = 200 x 100 x 6 | 3456 | 179391 | 222432 | 119805 | 136032 | a_w = 0.6528, a_f = 0.3056 |
| RHS H,B,t = 150 x 100 x 3 | 1464 | 63131 | 75204 | 50660 | 56904 | a_w = 0.5902, a_f = 0.3852 |
| RHS H,B,t = 250 x 150 x 4 | 3136 | 220838 | 264728 | 167594 | 186328 | a_w = 0.6173, a_f = 0.3622 |
| CHS d,t = 168.3 x 6 | 3059.3 | 119869 | 158120 | same | same | - |
| CHS d,t = 114.3 x 3 | 1049.0 | 28442 | 37172 | same | same | - |
| CHS d,t = 140 x 1.5 | 652.7 | 22359 | 28774 | same | same | - |
| CHS d,t = 219.1 x 4 | 2703.0 | 142751 | 185093 | same | same | - |

## 3. Resistances and inputs of B.6.4 for every case (Step 1)

lambda from B.8 / B.10 with sigma_cr from B.9 / B.11; epsilon_csm/epsilon_y from B.6 / B.7 (capped by min(15, C1 eps_u/eps_y)); N_csm,Rd from B.15 or B.16 (B.17); M_csm,Rd from B.19 or B.20 with alpha from Table B.2 (RHS 2.0, CHS 2.0, I major 2.0, I minor 1.2). Loads are chosen as round numbers, N_Ed to 1 kN and M_Ed to 0.01 kNm, near the target ratios stated in the case list.

| Case | Section / grade | lambda N / My / Mz | eps_csm/eps_y (N, My, Mz) | N_csm,Rd kN | M_csm,y,Rd kNm | M_csm,z,Rd kNm |
|---|---|---|---|---|---|---|
| A1 | I 200x150x12x10 aus | 0.303 / 0.303 / 0.267 | 15.000, 15.000, 15.000 | 1249.7 | 94.72 | 30.06 |
| A2 | I 200x150x12x10 aus | 0.303 / 0.303 / 0.267 | 15.000, 15.000, 15.000 | 1249.7 | 94.72 | 30.06 |
| A3 | I 200x150x12x10 aus | 0.303 / 0.303 / 0.267 | 15.000, 15.000, 15.000 | 1249.7 | 94.72 | 30.06 |
| A4 | I 200x150x12x10 aus | 0.303 / 0.303 / 0.267 | 15.000, 15.000, 15.000 | 1249.7 | 94.72 | 30.06 |
| A5 | I 200x150x12x10 aus | 0.303 / 0.303 / 0.267 | 15.000, 15.000, 15.000 | 1249.7 | 94.72 | 30.06 |
| A6 | I 200x150x12x10 aus | 0.303 / 0.303 / 0.267 | 15.000, 15.000, 15.000 | 1249.7 | 94.72 | 30.06 |
| A7 | I 200x150x12x10 aus | 0.303 / 0.303 / 0.267 | 15.000, 15.000, 15.000 | 1249.7 | 94.72 | 30.06 |
| A8 | I 200x150x12x10 aus | 0.303 / 0.303 / 0.267 | 15.000, 15.000, 15.000 | 1249.7 | 94.72 | 30.06 |
| A9 | I 200x150x12x10 aus | 0.303 / 0.303 / 0.267 | 15.000, 15.000, 15.000 | 1249.7 | 94.72 | 30.06 |
| A10 | I 200x150x12x10 aus | 0.303 / 0.303 / 0.267 | 15.000, 15.000, 15.000 | 1249.7 | 94.72 | 30.06 |
| A11 | I 200x150x12x10 aus | 0.303 / 0.303 / 0.267 | 15.000, 15.000, 15.000 | 1249.7 | 94.72 | 30.06 |
| G1 | I 400x200x8x5 dup | 1.916 / 0.927 / 0.809 | lambda above the CSM limit | CSM not applicable | | |
| G2 | RHS 300x100x3 dup | 2.445 / 1.000 / 2.445 | lambda above the CSM limit | CSM not applicable | | |
| G3 | CHS 200x1 dup | 0.610 / 0.610 / 0.610 | lambda above the CSM limit | CSM not applicable | | |
| B1 | I 240x160x14x10 dup | 0.529 / 0.408 / 0.358 | 2.477, 6.325, 10.082 | 2784.9 | 277.49 | 83.29 |
| B2 | I 240x160x14x10 dup | 0.529 / 0.408 / 0.358 | 2.477, 6.325, 10.082 | 2784.9 | 277.49 | 83.29 |
| B3 | I 240x160x14x10 dup | 0.529 / 0.408 / 0.358 | 2.477, 6.325, 10.082 | 2784.9 | 277.49 | 83.29 |
| C1 | I 300x150x10x6 aus | 0.795 / 0.374 / 0.327 | 0.913, 8.602, 13.914 | 815.5 | 116.67 | 24.56 |
| D1 | I 400x200x8x5 aus | 1.309 / 0.633 / 0.553 | 0.628, 1.293, 2.113 | 613.5 | 146.58 | 27.03 |
| E1 | I 300x100x8x20 dup | 0.380 / 0.380 / 0.342 | 8.108, 8.108, 11.845 | 3428.8 | 289.41 | 30.06 |
| E2 | I 300x100x8x20 dup | 0.380 / 0.380 / 0.342 | 8.108, 8.108, 11.845 | 3428.8 | 289.41 | 30.06 |
| F1 | I 200x150x12x10 fer | 0.331 / 0.331 / 0.291 | 13.409, 13.409, 15.000 | 1345.5 | 103.09 | 33.66 |
| R1 | RHS 120x80x5 aus | 0.375 / 0.239 / 0.375 | 8.545, 15.000, 8.545 | 406.0 | 17.19 | 12.03 |
| R2 | RHS 120x80x5 aus | 0.375 / 0.239 / 0.375 | 8.545, 15.000, 8.545 | 406.0 | 17.19 | 12.03 |
| R3 | RHS 120x80x5 aus | 0.375 / 0.239 / 0.375 | 8.545, 15.000, 8.545 | 406.0 | 17.19 | 12.03 |
| R4 | RHS 120x80x5 aus | 0.375 / 0.239 / 0.375 | 8.545, 15.000, 8.545 | 406.0 | 17.19 | 12.03 |
| R5 | RHS 120x80x5 aus | 0.375 / 0.239 / 0.375 | 8.545, 15.000, 8.545 | 406.0 | 17.19 | 12.03 |
| R6 | RHS 120x80x5 aus | 0.375 / 0.239 / 0.375 | 8.545, 15.000, 8.545 | 406.0 | 17.19 | 12.03 |
| R9 | RHS 120x80x5 aus | 0.375 / 0.239 / 0.375 | 8.545, 15.000, 8.545 | 406.0 | 17.19 | 12.03 |
| R10 | RHS 120x80x5 aus | 0.375 / 0.239 / 0.375 | 8.545, 15.000, 8.545 | 406.0 | 17.19 | 12.03 |
| R7 | RHS 120x80x5 aus | 0.375 / 0.239 / 0.375 | 8.545, 15.000, 8.545 | 406.0 | 17.19 | 12.03 |
| R8 | RHS 120x80x5 aus | 0.375 / 0.239 / 0.375 | 8.545, 15.000, 8.545 | 406.0 | 17.19 | 12.03 |
| S1 | RHS 200x100x10 dup | 0.449 / 0.200 / 0.449 | 4.464, 13.675, 4.464 | 2459.8 | 174.51 | 91.49 |
| S2 | RHS 200x100x10 dup | 0.449 / 0.200 / 0.449 | 4.464, 13.675, 4.464 | 2459.8 | 174.51 | 91.49 |
| T1 | RHS 200x100x6 dup | 0.782 / 0.366 / 0.782 | 0.923, 9.330, 0.923 | 1304.6 | 103.80 | 45.23 |
| U1 | RHS 150x100x3 aus | 0.818 / 0.534 / 0.818 | 0.896, 2.392, 0.896 | 250.5 | 14.22 | 8.67 |
| V1 | RHS 250x150x4 dup | 1.509 / 0.886 / 1.509 | 0.556, 0.850, 0.556 | 712.7 | 76.75 | 38.09 |
| V2 | RHS 250x150x4 dup | 1.509 / 0.886 / 1.509 | 0.556, 0.850, 0.556 | 712.7 | 76.75 | 38.09 |
| W1 | RHS 120x80x5 fer | 0.409 / 0.260 / 0.409 | 6.243, 15.000, 6.243 | 450.9 | 18.99 | 13.46 |
| H1 | CHS 168.3x6 aus | 0.156 | 15.000 | 713.3 | 35.22 | = |
| H2 | CHS 168.3x6 aus | 0.156 | 15.000 | 713.3 | 35.22 | = |
| H3 | CHS 168.3x6 aus | 0.156 | 15.000 | 713.3 | 35.22 | = |
| H4 | CHS 168.3x6 aus | 0.156 | 15.000 | 713.3 | 35.22 | = |
| J1 | CHS 114.3x3 dup | 0.266 | 1.716 | 435.7 | 14.17 | = |
| J2 | CHS 140x1.5 aus | 0.285 | 1.270 | 125.1 | 4.75 | = |
| K1 | CHS 219.1x4 dup | 0.319 | 0.989 | 1093.2 | 57.74 | = |
| L1 | CHS 168.3x6 fer | 0.170 | 12.827 | 764.5 | 38.60 | = |

## 4. Combined check, Step 1 results

| Case | Loads N_Ed kN / My_Ed / Mz_Ed kNm | n_csm | Clause | a / a_w, a_f | M_N,csm,y,Rd | M_N,csm,z,Rd | alpha_y, alpha_z | Criterion | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| A1 | 500 / 61.18 / - | 0.4001 | B.25 | 0.3284 | 67.982 | 29.715 | - | 0.9000 | satisfied |
| A2 | 500 / 71.38 / - | 0.4001 | B.25 | 0.3284 | 67.982 | 29.715 | - | 1.0500 | NOT satisfied |
| A3 | 312 / - / 28.56 | 0.2497 | B.26 | 0.3284 | 85.030 | 30.058 | - | 0.9502 | satisfied |
| A4 | 750 / - / 22.62 | 0.6002 | B.27 | 0.3284 | 45.311 | 25.136 | - | 0.8999 | satisfied |
| A5 | 187 / 52.09 / 18.03 | 0.1496 | B.23 (B.6.4.2(2)) | 0.3284 | 94.717 | 30.058 | 2.0000, 1.0000 | 0.9023 | satisfied |
| A6 | 500 / 40.79 / 17.83 | 0.4001 | B.23 (B.6.4.2(2)) | 0.3284 | 67.982 | 29.715 | 2.0000, 2.0005 | 0.7200 | satisfied |
| A7 | 0 / 94.71 / - | 0.0000 | B.25 | 0.3284 | 94.717 | 30.058 | - | 0.9999 | satisfied |
| A8 | 1248 / 0.00 / - | 0.9987 | B.25 | 0.3284 | 0.152 | 0.120 | - | 0.0000 | satisfied |
| A9 | 400 / - / 28.56 | 0.3201 | B.26 | 0.3284 | 77.050 | 30.058 | - | 0.9502 | satisfied |
| A10 | 425 / - / 28.55 | 0.3401 | B.27 | 0.3284 | 74.783 | 30.049 | - | 0.9501 | satisfied |
| A11 | 1300 / 1.00 / - | 1.0403 | n>1 | 0.3284 | - | - | - | inf | NOT satisfied |
| B1 | 835 / 219.89 / - | 0.2998 | B.25 | 0.3212 | 231.466 | 83.286 | - | 0.9500 | satisfied |
| B2 | 1392 / - / 73.64 | 0.4998 | B.27 | 0.3212 | 165.345 | 77.518 | - | 0.9500 | satisfied |
| B3 | 835 / 138.88 / 41.64 | 0.2998 | B.23 (B.6.4.2(2)) | 0.3212 | 231.466 | 83.286 | 2.0000, 1.4992 | 0.7137 | satisfied |
| C1 | 245 / 73.46 / - | 0.3004 | B.24 | 0.3590 | - | - | - | 0.9301 | satisfied |
| D1 | 184 / 61.57 / - | 0.2999 | B.24 | 0.3750 | - | - | - | 0.7200 | satisfied |
| E1 | 1372 / 208.32 / - | 0.4001 | B.25 | 0.5000 | 231.469 | 30.058 | - | 0.9000 | satisfied |
| E2 | 2400 / - / 22.73 | 0.7000 | B.27 | 0.5000 | 115.777 | 25.251 | - | 0.9002 | satisfied |
| F1 | 404 / - / 30.30 | 0.3003 | B.26 | 0.3284 | 86.303 | 33.665 | - | 0.9001 | satisfied |
| R1 | 162 / 12.40 / - | 0.3990 | B.21 | 0.500, 0.3684 | 13.774 | 8.865 | - | 0.9003 | satisfied |
| R2 | 162 / 14.46 / - | 0.3990 | B.21 | 0.500, 0.3684 | 13.774 | 8.865 | - | 1.0498 | NOT satisfied |
| R3 | 162 / - / 7.98 | 0.3990 | B.22 | 0.500, 0.3684 | 13.774 | 8.865 | - | 0.9002 | satisfied |
| R4 | 122 / 8.02 / 5.16 | 0.3005 | B.23 | 0.500, 0.3684 | 16.032 | 10.318 | 1.8486, 1.8486 | 0.5557 | satisfied |
| R5 | 122 / 11.22 / 7.22 | 0.3005 | B.23 | 0.500, 0.3684 | 16.032 | 10.318 | 1.8486, 1.8486 | 1.0338 | NOT satisfied |
| R6 | 345 / 2.93 / 1.88 | 0.8498 | B.23 | 0.500, 0.3684 | 3.443 | 2.216 | 6.0000, 6.0000 | 0.7533 | satisfied |
| R9 | 323 / 4.12 / 2.65 | 0.7956 | B.23 | 0.500, 0.3684 | 4.685 | 3.015 | 5.8302, 5.8302 | 0.9443 | satisfied |
| R10 | 327 / 3.92 / 2.53 | 0.8055 | B.23 | 0.500, 0.3684 | 4.459 | 2.870 | 6.0000, 6.0000 | 0.9314 | satisfied |
| R7 | 0 / 17.18 / - | 0.0000 | B.21 | 0.500, 0.3684 | 17.189 | 12.033 | - | 0.9995 | satisfied |
| R8 | 405 / 0.00 / - | 0.9976 | B.21 | 0.500, 0.3684 | 0.055 | 0.036 | - | 0.0000 | satisfied |
| S1 | 861 / 136.11 / - | 0.3500 | B.21 | 0.500, 0.2857 | 151.232 | 69.373 | - | 0.9000 | satisfied |
| S2 | 861 / 90.74 / 34.69 | 0.3500 | B.23 | 0.500, 0.2857 | 151.232 | 69.373 | 1.9268, 1.9268 | 0.6368 | satisfied |
| T1 | 391 / 58.15 / - | 0.2997 | B.24 | 0.500, 0.3056 | - | - | - | 0.8599 | satisfied |
| U1 | 75 / 7.97 / - | 0.2994 | B.24 | 0.500, 0.3852 | - | - | - | 0.8599 | satisfied |
| V1 | 214 / 26.85 / - | 0.3003 | B.24 | 0.500, 0.3622 | - | - | - | 0.6501 | satisfied |
| V2 | 214 / 26.85 / 8.00 | 0.3003 | B.24 | 0.500, 0.3622 | - | - | - | 0.8602 | satisfied |
| W1 | 135 / 10.65 / 6.94 | 0.2994 | B.23 | 0.500, 0.3684 | 17.742 | 11.560 | 1.8471, 1.8471 | 0.7792 | satisfied |
| H1 | 357 / 21.92 / - | 0.5005 | B.28 | - | 24.359 | - | - | 0.8999 | satisfied |
| H2 | 357 / 25.58 / - | 0.5005 | B.28 | - | 24.359 | - | - | 1.0501 | NOT satisfied |
| H3 | 0 / 35.21 / - | 0.0000 | B.28 | - | 35.217 | - | - | 0.9998 | satisfied |
| H4 | 713 / 0.00 / - | 0.9996 | B.28 | - | 0.022 | - | - | 0.0000 | satisfied |
| J1 | 349 / 4.01 / - | 0.8011 | B.28 | - | 4.452 | - | - | 0.9008 | satisfied |
| J2 | 50 / 2.00 / - | 0.3996 | B.29 | - | - | - | - | 0.8205 | satisfied |
| K1 | 437 / 24.26 / - | 0.3997 | B.29 | - | - | - | - | 0.8199 | satisfied |
| L1 | 306 / 24.37 / - | 0.4002 | B.28 | - | 30.459 | - | - | 0.8001 | satisfied |

Notes on individual cases.

- A1/A2: major axis, same N. 61.18 kNm is 0.90 M_N and 71.38 kNm is 1.05 M_N: inside and outside the interaction. Both resistances use eps_csm/eps_y = 15 (Omega governs; lambda = 0.303 gives 0.25/lambda^3.6 = 21.5 > 15).
- A3/A4/A9/A10: minor axis of the I section. a = 0.3284. A3 (n = 0.2497) and A9 (n = 0.3201) have n <= a, no reduction (B.26). A10 (n = 0.3401) and A4 (n = 0.6002) have n > a (B.27: 1 - ((n - a)/(1 - a))^2).
- A5/A6/B3: biaxial I section, alpha_y = 2, alpha_z = max(5 n, 1): A5 n = 0.1496 gives 5n = 0.748 which is floored to 1.0; A6 n = 0.4001 gives 2.0005; B3 n = 0.2998 gives 1.499.
- A7: N = 0, My = 94.71 kNm, just below M_csm,y,Rd = 94.717: must reduce to B.19/B.20 (criterion 0.9999, M_N = M_csm by the cap). A8: M = 0, N = 1248 kN (n = 0.9987).
- E1/E2: the web is thick (tw = 20), the raw a = 0.7802 is capped at 0.5 (B.25 uses 1 - 0.5 a = 0.75).
- R1 to R3, R7: RHS 120 x 80 x 5, a_w raw 0.5789 capped 0.5, a_f = 0.3684. R4/R5: biaxial, n = 0.3005, alpha = 1.8486. R6: n = 0.8498 > 0.8 gives alpha = 6. R9/R10: n = 0.7956 and 0.8055, alpha = 5.830 and 6 (alpha is continuous only through 5.99 at n = 0.8: 1.66/(1 - 1.13 x 0.64) = 5.9977, so the step to 6 is small).
- S1/S2: duplex RHS, the bending strain limit is the material limit C1 eps_u/eps_y = 13.675 (lambda_My = 0.1996: 0.25/lambda^3.6 = 90), not Omega.
- V1/V2: RHS with lambda > 0.60 for all actions: B.24, with eps_csm/eps_y < 1 for N (0.556, B.15) and for My (0.850, B.19). Criterion n + My/M + Mz/M.
- J1/J2/K1: CHS. J1 lambda = 0.2656 (B.28, n = 0.8011). J2 lambda = 0.2851: first branch of B.7 (<= 0.30), yet B.29 (> 0.27). K1 lambda = 0.3189: second branch of B.7, eps_csm/eps_y = 0.989 < 1 (B.15, B.19 used), B.29.
- A11: N_Ed = 1300 kN exceeds N_csm,Rd = 1249.7 kN (n = 1.0403): not satisfied whatever the moment (1 - n < 0).
- G1, G2, G3 (refusals, expected: CSM not applicable): G1 I 400x200x8x5 duplex, lambda_N = 1.916 > 1.60 (B.5.1 limit). G2 RHS 300x100x3 duplex, lambda_N = 2.445 > 1.60. G3 CHS 200x1 duplex, lambda_c,cs = 0.6097 > 0.60 (B.7 limit). Also the B.6 range limit for RHS bending: lambda_My of G2 is 1.0002 (still within 1.60).
- F1, W1, L1: ferritic (C1 = 0.4, C2 = 0.45, C3 = 0.6; fy 250, fu 450): the clauses of B.6.4 do not distinguish the grade; only epsilon_csm, E_sh and the capped value change.

### Sensitivity cases (reading R1 against R2, section 0 point 3)

| Case | lambda N / My | R1 (max lambda): clause, value | R2 (bending lambda only): clause, value |
|---|---|---|---|
| C1 (I 300x150x10x6 aus, n = 0.3004, My_Ed = 73.46) | 0.795 / 0.374 | B.24, 0.9301 | B.25, 0.7385 (M_N = 99.474) |
| T1 (RHS 200x100x6 dup, n = 0.2997, My_Ed = 58.15) | 0.782 / 0.366 | B.24, 0.8599 | B.21, 0.6000 (M_N = 96.925) |
| U1 (RHS 150x100x3 aus, n = 0.2994, My_Ed = 7.97) | 0.818 / 0.534 | B.24, 0.8599 | B.21, 0.6000 (M_N = 13.283) |

## 5. 7.4.3.5 strain limit check

What the clause asks of the user (hand reading): (a) the maximum longitudinal compressive strain at the design load level, eps_Ed, at each cross-section, taken as the average of the maximum strain over a length L_b,cs, the elastic critical local buckling half wavelength, with a maximum element length of L_b,cs in the analysis and the average taken over the elements wholly inside L_b,cs (7.4.3.5(4), (5)). The standard does not give L_b,cs: 'numerically or according to [10]' (Fieber, Gardner and Macorini 2019), so it cannot be hand-checked; it enters only through eps_Ed, which is a user input from the plastic zone analysis. (b) lambda_p,cs of the cross-section (B.8) and the material model: bi-linear (7.4.3.3), eps_csm from B.6 with the upper slenderness limit reduced to 1.0, or two stage Ramberg-Osgood (7.4.3.4), eps_csm from 7.9 (needs n from Table 9.1: austenitic 7, duplex 8, ferritic 14, and sigma, the maximum compressive stress). (c) Omega (15 unless the National Annex says otherwise). (d) V_Ed/V_pl,Rd for the shear interaction 7.10 to 7.12. The check is eps_Ed/eps_csm <= 1 (7.8), or eps_Ed/(rho_csm eps_csm) <= 1 (7.10) with rho_csm = 1 for V_Ed <= 0.5 V_pl,Rd and 0.5/(0.5 + rho), rho = (2 V_Ed/V_pl,Rd - 1)^2 otherwise. 7.4.3.5(1) names doubly symmetric I sections and rectangular hollow sections only (no CHS).

| Id | Section, grade, lambda action | lambda | Omega | bi-linear eps_csm/eps_y (B.6, lambda <= 1.0) | eps_csm | RO eps_csm/eps_y (7.9) | sigma/fy used | n (Table 9.1) |
|---|---|---|---|---|---|---|---|---|
| ST1 | RHS 120x80x5 aus, My | 0.2386 | 15 | 15.0000 | 0.015750 | 15.0000 | 1.0 | 7 |
| ST2 | RHS 200x100x10 dup, My | 0.1996 | 15 | 13.6752 | 0.030769 | 15.0000 | 1.0 | 8 |
| ST3 | I 240x160x14x10 dup, N | 0.5289 | 15 | 2.4766 | 0.005572 | 3.3655 | 1.0 | 8 |
| ST4 | I 300x150x10x6 aus, N | 0.7953 | 15 | 0.9127 | 0.000958 | 1.3122 | 0.8 | 7 |
| ST5 | I 400x200x8x5 aus, N | 1.3088 | 15 | lambda > 1.0: not permitted (7.4.3.5(3)) | | not permitted (7.9 stops at 1.00) | | |
| ST6 | RHS 200x100x10 dup, My | 0.1996 | 5 | 5.0000 | 0.011250 | 5.0000 | 1.0 | 8 |
| ST7 | CHS (168.3, 6) aus | 0.1560 | 15 | outside 7.4.3.5(1) | | | | |

Checks (hand): ST1 bi-linear eps_csm = 15 x 0.00105 = 0.01575; eps_Ed = 0.0120 gives eps_Ed/eps_csm = 0.7619 (satisfied), eps_Ed = 0.0170 gives 1.0794 (not satisfied). ST2: eps_csm = 0.030769 bi-linear (the C1 eps_u/eps_y = 13.675 limit governs); RO (7.9, read literally) 15 x 0.00225 = 0.03375, which exceeds the material limit by 9.7 % (point 9 of section 0). ST3: eps_csm = 0.005572 (bi-linear), 0.007572 (RO, sigma/fy = 1). ST4: lambda = 0.7953 > 0.68, bi-linear 0.9127 eps_y = 0.000958; RO with sigma/fy = 0.8: 0.9127 + 0.002 x 0.8^7/0.00105 = 1.3122. ST5 lambda = 1.3088: B.6 is valid (eps_csm/eps_y = 0.628) but 7.4.3.5(3) limits the bi-linear and RO strain limits to lambda <= 1.0: the strain check must be refused. ST6: Omega = 5 governs both models (5 x 0.00225 = 0.01125).
Shear interaction (7.10 to 7.12): V_Ed/V_pl,Rd = 0.5 gives rho_csm = 1; 0.6 gives rho = 0.04 and rho_csm = 0.5/0.54 = 0.9259; 0.8 gives rho = 0.36 and rho_csm = 0.5814; 1.0 gives rho = 1 and rho_csm = 0.3333. For ST1 with V_Ed/V_pl,Rd = 0.8: eps_Ed/(0.5814 x 0.01575) = eps_Ed/0.009157; eps_Ed = 0.0080 gives 0.8737 (satisfied), eps_Ed = 0.0100 gives 1.0921 (not satisfied).

## 6. Summary of the Step 1 hand numbers

Section 3 (resistances and inputs) and section 4 (combined check) above hold the numbers, one row per case: 41 evaluated cases (A1 to A11, B1 to B3, C1, D1, E1, E2, F1, R1 to R10, S1, S2, T1, U1, V1, V2, W1, H1 to H4, J1, J2, K1, L1), three refusals (G1 to G3), and the 7.4.3.5 values in section 5. Section shapes: I section (welded), RHS, CHS. Grades: austenitic 1.4301 (fy 210, fu 500), duplex 1.4462 (450, 650), ferritic 1.4003 (250, 450, Table 5.1 note b). Strain cap: Omega = 15 governs in the austenitic and ferritic cases; C1 eps_u/eps_y = 13.675 governs in the duplex bending cases S1, S2 (My); lambda below and above 0.68 (B.6 first and second branch; eps_csm/eps_y < 1 occurs in C1 N, D1 N, T1, U1, V1, V2, K1).

## 7. Step 2: comparison with the engine

Done only after sections 0 to 5 were written. The engine was called through `services.run_combined` (CombinedForm with the same plates and k_sigma, the same A, Wel, Wpl and the same loads in N and N mm; lambda_LT = 0 so B.18 is not used) and `services.run_plastic_zone`. The engine takes k_sigma from the user (it has no table of EN 1993-1-5), so the plate list and k_sigma of this hand check were passed in: lambda_p,cs, epsilon_csm and all resistances are therefore compared on identical plate inputs; whether the hand k_sigma values are right for the 2024 edition of EN 1993-1-5 is not tested by this check. Every case below was run; hand and engine are compared for lambda (each action), epsilon_csm/epsilon_y (each action), N_csm,Rd, M_csm,y,Rd, M_csm,z,Rd, n_csm, the formula chosen, M_N,csm,y,Rd and M_N,csm,z,Rd, alpha_csm,y and alpha_csm,z, the criterion value and the verdict. The table lists the differences in per cent; "0.0000" means below 0.00005 %. The largest difference of any number in the table, apart from the items in section 8, is below 1e-4 %; it comes from the rounding of the hand numbers to the digits printed.

| Case | lambda N / My / Mz: max diff % | eps_csm/eps_y N / My / Mz: max diff % | N_csm,Rd hand \| engine \| % | M_csm,y,Rd hand \| engine \| % | M_csm,z,Rd hand \| engine \| % | n_csm hand \| engine | formula hand \| engine | criterion hand \| engine \| % | verdict |
|---|---|---|---|---|---|---|---|---|---|
| A1 | 0.0000 | 0.0000 | 1249.68 \| 1249.68 \| +0.0000 | 94.717 \| 94.717 \| +0.0000 | - | 0.4001 \| 0.4001 | B.25 \| B.25 | 0.9000 \| 0.9000 \| +0.0000 | satisfied |
| A2 | 0.0000 | 0.0000 | 1249.68 \| 1249.68 \| +0.0000 | 94.717 \| 94.717 \| +0.0000 | - | 0.4001 \| 0.4001 | B.25 \| B.25 | 1.0500 \| 1.0500 \| +0.0000 | not satisfied |
| A3 | 0.0000 | 0.0000 | 1249.68 \| 1249.68 \| +0.0000 | - | 30.058 \| 30.058 \| +0.0000 | 0.2497 \| 0.2497 | B.26 \| B.26 | 0.9502 \| 0.9502 \| +0.0000 | satisfied |
| A4 | 0.0000 | 0.0000 | 1249.68 \| 1249.68 \| +0.0000 | - | 30.058 \| 30.058 \| +0.0000 | 0.6002 \| 0.6002 | B.27 \| B.27 | 0.8999 \| 0.8999 \| +0.0000 | satisfied |
| A5 | 0.0000 | 0.0000 | 1249.68 \| 1249.68 \| +0.0000 | 94.717 \| 94.717 \| +0.0000 | 30.058 \| 30.058 \| +0.0000 | 0.1496 \| 0.1496 | B.23 \| B.23 | 0.9023 \| 0.9023 \| +0.0000 | satisfied |
| A6 | 0.0000 | 0.0000 | 1249.68 \| 1249.68 \| +0.0000 | 94.717 \| 94.717 \| +0.0000 | 30.058 \| 30.058 \| +0.0000 | 0.4001 \| 0.4001 | B.23 \| B.23 | 0.7200 \| 0.7200 \| +0.0000 | satisfied |
| A7 | 0.0000 | 0.0000 | 1249.68 \| 1249.68 \| +0.0000 | 94.717 \| 94.717 \| +0.0000 | - | 0.0000 \| 0.0000 | B.25 \| B.25 | 0.9999 \| 0.9999 \| +0.0000 | satisfied |
| A8 | 0.0000 | 0.0000 | 1249.68 \| 1249.68 \| +0.0000 | - | - | 0.9987 \| 0.9987 | B.25 trivially (M = 0) \| n_csm ≤ 1 | 0 (M = 0) \| 0.9987 (= n_csm) | satisfied |
| A9 | 0.0000 | 0.0000 | 1249.68 \| 1249.68 \| +0.0000 | - | 30.058 \| 30.058 \| +0.0000 | 0.3201 \| 0.3201 | B.26 \| B.26 | 0.9502 \| 0.9502 \| +0.0000 | satisfied |
| A10 | 0.0000 | 0.0000 | 1249.68 \| 1249.68 \| +0.0000 | - | 30.058 \| 30.058 \| +0.0000 | 0.3401 \| 0.3401 | B.27 \| B.27 | 0.9501 \| 0.9501 \| +0.0000 | satisfied |
| A11 | 0.0000 | 0.0000 | 1249.68 \| 1249.68 \| +0.0000 | 94.717 \| 94.717 \| +0.0000 | - | 1.0403 \| 1.0403 | - (n > 1) \| B.25 | none \| none (n > 1) | not satisfied |
| G1 | refused (lambda_N = 1.916) | | | | | | | | engine refuses (NotApplicableError), as hand |
| G2 | refused (lambda_N = 2.445) | | | | | | | | engine refuses (NotApplicableError), as hand |
| G3 | refused (lambda_N = 0.610) | | | | | | | | engine refuses (NotApplicableError), as hand |
| B1 | 0.0000 | 0.0000 | 2784.86 \| 2784.86 \| +0.0000 | 277.494 \| 277.494 \| +0.0000 | - | 0.2998 \| 0.2998 | B.25 \| B.25 | 0.9500 \| 0.9500 \| -0.0000 | satisfied |
| B2 | 0.0000 | 0.0000 | 2784.86 \| 2784.86 \| +0.0000 | - | 83.286 \| 83.286 \| +0.0000 | 0.4998 \| 0.4998 | B.27 \| B.27 | 0.9500 \| 0.9500 \| +0.0000 | satisfied |
| B3 | 0.0000 | 0.0000 | 2784.86 \| 2784.86 \| +0.0000 | 277.494 \| 277.494 \| +0.0000 | 83.286 \| 83.286 \| +0.0000 | 0.2998 \| 0.2998 | B.23 \| B.23 | 0.7137 \| 0.7137 \| +0.0000 | satisfied |
| C1 | 0.0000 | 0.0000 | 815.50 \| 815.50 \| +0.0000 | 116.671 \| 116.671 \| +0.0000 | - | 0.3004 \| 0.3004 | B.24 \| B.24 | 0.9301 \| 0.9301 \| +0.0000 | satisfied |
| D1 | 0.0000 | 0.0000 | 613.52 \| 613.52 \| +0.0000 | 146.579 \| 146.579 \| +0.0000 | - | 0.2999 \| 0.2999 | B.24 \| B.24 | 0.7200 \| 0.7200 \| +0.0000 | satisfied |
| E1 | 0.0000 | 0.0000 | 3428.75 \| 3428.75 \| +0.0000 | 289.406 \| 289.406 \| +0.0000 | - | 0.4001 \| 0.4001 | B.25 \| B.25 | 0.9000 \| 0.9000 \| +0.0000 | satisfied |
| E2 | 0.0000 | 0.0000 | 3428.75 \| 3428.75 \| +0.0000 | - | 30.058 \| 30.058 \| +0.0000 | 0.7000 \| 0.7000 | B.27 \| B.27 | 0.9002 \| 0.9002 \| +0.0000 | satisfied |
| F1 | 0.0000 | 0.0000 | 1345.47 \| 1345.47 \| +0.0000 | - | 33.665 \| 33.665 \| +0.0000 | 0.3003 \| 0.3003 | B.26 \| B.26 | 0.9001 \| 0.9001 \| +0.0000 | satisfied |
| R1 | 0.0000 | 0.0000 | 405.98 \| 405.98 \| +0.0000 | 17.189 \| 17.189 \| +0.0000 | - | 0.3990 \| 0.3990 | B.21 \| B.21 | 0.9003 \| 0.9003 \| -0.0000 | satisfied |
| R2 | 0.0000 | 0.0000 | 405.98 \| 405.98 \| +0.0000 | 17.189 \| 17.189 \| +0.0000 | - | 0.3990 \| 0.3990 | B.21 \| B.21 | 1.0498 \| 1.0498 \| -0.0000 | not satisfied |
| R3 | 0.0000 | 0.0000 | 405.98 \| 405.98 \| +0.0000 | - | 12.033 \| 12.033 \| +0.0000 | 0.3990 \| 0.3990 | B.22 \| B.22 | 0.9002 \| 0.9002 \| -0.0000 | satisfied |
| R4 | 0.0000 | 0.0000 | 405.98 \| 405.98 \| +0.0000 | 17.189 \| 17.189 \| +0.0000 | 12.033 \| 12.033 \| +0.0000 | 0.3005 \| 0.3005 | B.23 \| B.23 | 0.5557 \| 0.5557 \| -0.0000 | satisfied |
| R5 | 0.0000 | 0.0000 | 405.98 \| 405.98 \| +0.0000 | 17.189 \| 17.189 \| +0.0000 | 12.033 \| 12.033 \| +0.0000 | 0.3005 \| 0.3005 | B.23 \| B.23 | 1.0338 \| 1.0338 \| -0.0000 | not satisfied |
| R6 | 0.0000 | 0.0000 | 405.98 \| 405.98 \| +0.0000 | 17.189 \| 17.189 \| +0.0000 | 12.033 \| 12.033 \| +0.0000 | 0.8498 \| 0.8498 | B.23 \| B.23 | 0.7533 \| 0.7533 \| -0.0000 | satisfied |
| R9 | 0.0000 | 0.0000 | 405.98 \| 405.98 \| +0.0000 | 17.189 \| 17.189 \| +0.0000 | 12.033 \| 12.033 \| +0.0000 | 0.7956 \| 0.7956 | B.23 \| B.23 | 0.9443 \| 0.9443 \| -0.0000 | satisfied |
| R10 | 0.0000 | 0.0000 | 405.98 \| 405.98 \| +0.0000 | 17.189 \| 17.189 \| +0.0000 | 12.033 \| 12.033 \| +0.0000 | 0.8055 \| 0.8055 | B.23 \| B.23 | 0.9314 \| 0.9314 \| -0.0000 | satisfied |
| R7 | 0.0000 | 0.0000 | 405.98 \| 405.98 \| +0.0000 | 17.189 \| 17.189 \| +0.0000 | - | 0.0000 \| 0.0000 | B.21 \| B.21 | 0.9995 \| 0.9995 \| +0.0000 | satisfied |
| R8 | 0.0000 | 0.0000 | 405.98 \| 405.98 \| +0.0000 | - | - | 0.9976 \| 0.9976 | B.21 trivially (M = 0) \| n_csm ≤ 1 | 0 (M = 0) \| 0.9976 (= n_csm) | satisfied |
| S1 | 0.0000 | 0.0000 | 2459.80 \| 2459.80 \| +0.0000 | 174.506 \| 174.506 \| +0.0000 | - | 0.3500 \| 0.3500 | B.21 \| B.21 | 0.9000 \| 0.9000 \| -0.0000 | satisfied |
| S2 | 0.0000 | 0.0000 | 2459.80 \| 2459.80 \| +0.0000 | 174.506 \| 174.506 \| +0.0000 | 91.485 \| 91.485 \| +0.0000 | 0.3500 \| 0.3500 | B.23 \| B.23 | 0.6368 \| 0.6368 \| +0.0000 | satisfied |
| T1 | 0.0000 | 0.0000 | 1304.62 \| 1304.62 \| +0.0000 | 103.804 \| 103.804 \| +0.0000 | - | 0.2997 \| 0.2997 | B.24 \| B.24 | 0.8599 \| 0.8599 \| +0.0000 | satisfied |
| U1 | 0.0000 | 0.0000 | 250.51 \| 250.51 \| +0.0000 | 14.220 \| 14.220 \| +0.0000 | - | 0.2994 \| 0.2994 | B.24 \| B.24 | 0.8599 \| 0.8599 \| +0.0000 | satisfied |
| V1 | 0.0000 | 0.0000 | 712.70 \| 712.70 \| +0.0000 | 76.748 \| 76.748 \| +0.0000 | - | 0.3003 \| 0.3003 | B.24 \| B.24 | 0.6501 \| 0.6501 \| +0.0000 | satisfied |
| V2 | 0.0000 | 0.0000 | 712.70 \| 712.70 \| +0.0000 | 76.748 \| 76.748 \| +0.0000 | 38.088 \| 38.088 \| +0.0000 | 0.3003 \| 0.3003 | B.24 \| B.24 | 0.8602 \| 0.8602 \| +0.0000 | satisfied |
| W1 | 0.0000 | 0.0000 | 450.89 \| 450.89 \| +0.0000 | 18.993 \| 18.993 \| +0.0000 | 13.461 \| 13.461 \| +0.0000 | 0.2994 \| 0.2994 | B.23 \| B.23 | 0.7792 \| 0.7792 \| -0.0000 | satisfied |
| H1 | 0.0000 | 0.0000 | 713.27 \| 713.27 \| +0.0000 | 35.217 \| 35.217 \| +0.0000 | - | 0.5005 \| 0.5005 | B.28 \| B.28 | 0.8999 \| 0.8999 \| -0.0000 | satisfied |
| H2 | 0.0000 | 0.0000 | 713.27 \| 713.27 \| +0.0000 | 35.217 \| 35.217 \| +0.0000 | - | 0.5005 \| 0.5005 | B.28 \| B.28 | 1.0501 \| 1.0501 \| -0.0000 | not satisfied |
| H3 | 0.0000 | 0.0000 | 713.27 \| 713.27 \| +0.0000 | 35.217 \| 35.217 \| +0.0000 | - | 0.0000 \| 0.0000 | B.28 \| B.28 | 0.9998 \| 0.9998 \| -0.0000 | satisfied |
| H4 | 0.0000 | 0.0000 | 713.27 \| 713.27 \| +0.0000 | - | - | 0.9996 \| 0.9996 | B.28 trivially (M = 0) \| n_csm ≤ 1 | 0 (M = 0) \| 0.9996 (= n_csm) | satisfied |
| J1 | 0.0000 | 0.0000 | 435.67 \| 435.67 \| +0.0000 | 14.171 \| 14.171 \| +0.0000 | - | 0.8011 \| 0.8011 | B.28 \| B.28 | 0.9008 \| 0.9008 \| +0.0000 | satisfied |
| J2 | 0.0000 | 0.0000 | 125.13 \| 125.13 \| +0.0000 | 4.752 \| 4.752 \| +0.0000 | - | 0.3996 \| 0.3996 | B.29 \| B.29 | 0.8205 \| 0.8205 \| +0.0000 | satisfied |
| K1 | 0.0000 | 0.0000 | 1093.25 \| 1093.25 \| +0.0000 | 57.736 \| 57.736 \| +0.0000 | - | 0.3997 \| 0.3997 | B.29 \| B.29 | 0.8199 \| 0.8199 \| -0.0000 | satisfied |
| L1 | 0.0000 | 0.0000 | 764.54 \| 764.54 \| +0.0000 | 38.597 \| 38.597 \| +0.0000 | - | 0.4002 \| 0.4002 | B.28 \| B.28 | 0.8001 \| 0.8001 \| +0.0000 | satisfied |

M_N,csm,y,Rd, M_N,csm,z,Rd and alpha (B.23) were compared in the test file for every case with the same agreement (tolerance 0.5 %, actual difference about 1e-6). The case-by-case numbers behind them are the Step 1 values of section 4.

### 7.1 7.4.3.5

| Id | Quantity | Hand | Engine | Difference % |
|---|---|---|---|---|
| ST1 | lambda, bi-linear eps_csm/eps_y, eps_csm | 0.2386, 15.0, 0.015750 | 0.2386, 15.0000, 0.015750 | 0 |
| ST1 | RO eps_csm/eps_y (sigma = fy) | 15.0 | 15.0 | 0 |
| ST1 | eps_Ed/eps_csm at eps_Ed = 0.0120 and 0.0170 | 0.7619 satisfied, 1.0794 not satisfied | 0.7619 satisfied, 1.0794 not satisfied | 0 |
| ST1 | rho_csm at V/Vpl = 0.3, 0.5, 0.6, 0.8, 1.0 | 1, 1, 0.9259, 0.5814, 0.3333 | 1, 1, 0.9259, 0.5814, 0.3333 | 0 |
| ST1 | 7.10 ratio, V/Vpl = 0.8, eps_Ed = 0.0080 and 0.0100 | 0.8737 satisfied, 1.0921 not satisfied | 0.8737, 1.0921 | 0 |
| ST1 | eps_Ed averaged over L_b,cs = 100 and 120 mm (elements 50 mm; 0.004, 0.010, 0.012, 0.008) | 0.011, ratio 0.6984 | 0.011, 0.6984 | 0 |
| ST2 | bi-linear eps_csm/eps_y (material limit 13.675 governs) | 13.6752 | 13.6752 | 0 |
| ST2 | Ramberg-Osgood eps_csm/eps_y (7.9) | 15.0 | 13.6752 | -8.8 (see D1) |
| ST3 | bi-linear, RO (sigma = 450) | 2.4766, 3.3655 | 2.4766, 3.3655 | 0 |
| ST4 | bi-linear, RO (sigma = 168, n = 7) | 0.9127, 1.3122 | 0.9127, 1.3122 | 0 |
| ST5 | lambda = 1.3088 | refused (7.4.3.5(3), upper limit 1.0), both routes | NotApplicableError, both routes | - |
| ST6 | Omega = 5 | 5.0 (both routes) | 5.0 | 0 |
| ST7 | CHS | outside 7.4.3.5(1) | NotApplicableError | - |

What the engine asks of the user for 7.4.3.5, as found in the form: the section (plates with k_sigma, or sigma_cr,cs, or a template), Omega and nu, the material route, eps_Ed (typed) or the elements of the analysis (start, end, strain) with L_b,cs (typed; its source, numerical or reference [10], is outside the standard's text), sigma for the Ramberg-Osgood route, V_Ed and V_pl,Rd for 7.10, and optionally F_d, F_Rk and gamma_M1 for 7.7. This agrees with the hand reading in section 5. Disclosure: the hand figure for the averaged strain (0.011, windows of whole elements) was written down after reading the field description of the engine's averaging result (`AveragedStrain`, "the greatest average over a length L_b,cs; elements wholly within the window"), because 7.4.3.5(4) and (5) do not define the window; it is therefore not fully independent. All other Step 1 numbers were fixed before any engine source was read.

## 8. Discrepancies and findings

1. D1, Formula (7.9), the strain ceiling (ST2, test `test_ramberg_osgood_strain_limit_of_79[ST2]`, xfail strict). Hand 15 (eps_csm = 0.03375), engine 13.675 (eps_csm = 0.030769), the engine's value is 8.8 % lower. Reading: 7.9 as printed is limited by Omega only ("... <= Omega", first branch); C1 appears in the list of symbols below the formula ("C1 is a material coefficient given in Table B.1") but not in the formula. The engine applies the same cap as B.6, min(Omega, C1 eps_u/eps_y) (its trace shows "min(Omega, C1 eps_u/eps_y)", clause "7.4.3.5(3), Formulae (B.6) and (7.9)"). It differs from the hand number only where C1 eps_u/eps_y < Omega, that is duplex with Omega = 15 (13.675). Diagnosis: a drafting gap in the standard (a symbol listed and not used). The engine's reading is the one that keeps the Ramberg-Osgood limit consistent with the bi-linear limit and is the safer one; the engine is probably right in intent, the literal text is what the hand calculation followed. Not a bug in the code; the standard text should be confirmed with the committee or the final published edition.
2. Pure compression (M = 0, cases A8, R8, H4). The hand reading evaluates B.25, B.21 or B.28 with M_Ed = 0, which is trivially satisfied (0 <= M_N) as long as n_csm <= 1: criterion 0. The engine switches to its "axial only" formula (n_csm <= 1, clause B.6.2) and reports n_csm as the criterion (0.9987, 0.9976, 0.9996). Verdicts agree. A reporting convention, not an error; the engine's choice is arguably better because it shows how close N_Ed is to N_csm,Rd (B.6.4 does not restate n <= 1).
3. n_csm > 1 (A11). Hand: not satisfied (1 - n < 0, no resistance left). Engine: not satisfied, criterion None, formula B.25 reported. Agrees.
4. Which lambda_p,cs decides the limit 0.60 (cases C1, T1, U1). The standard has one lambda_p,cs; the engine uses the compression lambda (`run_combined`: `lam = compression ... slenderness`), which equals the largest lambda among the actions in every case here (bending lambda <= compression lambda under B.5.2(3) because the web has k = 23.9 in bending against 4.0 in compression and the flange has the same k). Hand reading R1 (largest) and R3 (compression) agree with the engine: B.24 (0.9301, 0.8599, 0.8599). Reading R2 (bending lambda only) would give B.25 0.7385 (C1) and B.21 0.6000 (T1, U1), a less conservative result. The engine is the more conservative reading; the standard does not say, so this is an ambiguity, not an error. Test `test_engine_gates_on_the_compression_lambda_not_the_bending_lambda` records it. At N = 0 the engine also goes to B.24 for these sections (C1 with N = 0, M = 100 kNm: 0.8571 = M/M_csm,y, the same as B.25 gives with the cap).
5. B.6.4.1/B.6.4.2 alpha at n = 0.8: 1.66/(1 - 1.13 n^2) is 5.9977 at n = 0.8 and the step to 6 above is small; engine and hand agree (R9 5.8302, R10 6.0). No finding.
6. B.28 and B.29 at lambda_c,cs between 0.27 and 0.30 (J2, lambda 0.2845): the engine uses the first branch of B.7 and B.29, as the hand reading does. K1 (lambda 0.3191) uses the second branch with eps_csm/eps_y = 0.9887 < 1, B.15 and B.19: agree.

No category (a) finding in the B.6.4 code (no bug found): all 41 evaluated cases and the three refusals agree. Nothing was changed in `src/`.

## 9. Things the check could not settle

- k_sigma for the plate buckling stress comes from EN 1993-1-5:2024, 6.4.1, which is not in the supplied text; the classical Table 4.1 and 4.2 values were used (4.0, 23.9, 0.43, and 0.57 - 0.21 psi + 0.07 psi^2 for the flange outstand in minor axis bending). The engine takes them as user input, so the comparison does not test them.
- sigma_cr,cs from numerical methods or reference [9] (B.5.2(2)), and L_b,cs from reference [10] (7.4.3.5(4)): not in the text, not hand-checkable.
- Flat widths of cold-formed hollow sections (corner radii) in 8.2.2(5): sharp-corner sections were used.
- Which lambda_p,cs decides the 0.60 and 0.27 limits (section 8, item 4).
- 7.9 and C1 (section 8, item 1).
- b and h in a_w and a_f of B.6.4.1 (overall outer dimensions were read; the standard says "b" and "h" without definition in B.6.4.1).
- Whether the I section's biaxial alpha_csm,z = 5 n_csm but >= 1 applies to uniaxial minor-axis bending (B.26/B.27 do not use it); read as B.23 only.
