# Independent hand check of the IS 800:2026 module

Scope: section classification (Table 2), cross-section resistances (13.2, 14.3.2, 15.2) and the
combined axial force and bending check (16.3) for rolled I sections (SP 6(1) data) and hollow
sections (IS 4923 data), E250 steel (IS 2062).

Method. Step 1 was done from the text of IS 800:2026 and the plain section dimensions only, with a
scratch script of plain arithmetic. `src/stainless_csm/comparison/is800.py` and its tests were not
opened until every number in Step 1 had been written down. Step 2 (at the end) calls the module and
compares. The test file `tests/test_comparison_is800_independent.py` hard-codes the Step 1 numbers.

Units: mm, N, MPa; resistances in kN and kNm. Axis convention of the standard (16.3.1.1): z is the
major axis, y the minor axis.

## 0. Inputs and readings used throughout

| Quantity | Clause | Value / rule |
|---|---|---|
| gamma_m0 (yielding and buckling) | Table 5 i), ii) | 1.10 |
| fy of E250 | Table 1 viii), IS 2062 row | 250 (t < 20), 240 (20 <= t <= 40), 230 (t > 40) |
| thickness that fixes fy | Table 1 ("d or t") | I sections: the larger of tf and tw (always tf). Hollow: t. One fy for the whole section (conservative for the web). |
| epsilon | Table 2 Note 2 | sqrt(250 / fy) |
| Class limits, outstand in uniform compression | Table 2 i) | b/tf <= 8.7e (class 1), 9.7e (2), 13.6e (3) |
| Class limits, web in axial compression | Table 2 ii) | d/tw <= 27e, 33e, 37e |
| Class limits, web in bending, neutral axis at mid-depth | Table 2 ii) | d/tw <= 70e, 80e, 117e |
| Section class | 10.8.2 and Note 4 | the least favourable element governs |
| Slender (class 4) elements | 10.8.2 d), 10.7.1 b), Fig. 2C | effective width = limit of class 3 x e x t: outstand 13.6 e tf; web or box wall 37 e t in total (b/2 e t on each side in Fig. 2C) |
| Tension, yielding | 13.2 | Tdg = Ag fy / gamma_m0 |
| Compression, cross-section | 14.3.2, 10.8.2 | Ae = Ag for class 1 to 3, Ae from Fig. 2C for class 4; N_Rd,c = Ae fy / gamma_m0. (Buckling reduction chi of 14.1.2 is not part of the cross-section resistance.) |
| Bending, laterally supported | 15.2.1.2 | Md = beta_b Zp fy / gamma_m0, beta_b = 1 (class 1, 2), Ze/Zp (class 3); class 4: beta_b Zp = Zeff (15.2.2 definition) |
| Serviceability cap | 15.2.1.2 | Md <= 1.2 Ze fy / gamma_m0 (simply supported, cantilever); 1.5 Ze otherwise. Taken as simply supported. |
| Shear buckling check | Table 2 Note 3, 15.2.1.1 | needed only if d/tw > 67 (not reached by any case here) |

Ambiguous points and how they were read:

1. Measuring b and d for rolled I sections. Fig. 2A draws b from the web centre line to the flange
   tip (b = B/2) and d between the inner faces of the flanges (d = h - 2 tf). Table 2 Note 3 says
   "clear distance between lateral supports or between lateral support and free edge", which would
   be clear of the root radius (b = (B - tw)/2 - r1, d = h - 2(tf + r1)). Primary reading R1 follows
   Fig. 2A; reading R2 (clear of root) is computed as a sensitivity.
2. Measuring b and d for hollow sections. Fig. 2A shows b and d between the inner faces of the walls
   (b = B - 2t). Alternatives: flat width D - 4t (outer radius 2t, IS 4923 Annex A) and D - 3t.
   Primary reading R1 = D - 2t; the others are sensitivities.
3. Compression flange of a hollow section (an internal element, 10.8.3 a)). Table 2 of the 2026
   edition has no separate row for internal flanges (the 2007 edition had one: 29.3/33.5/42). Row ii)
   covers the "web of I, channel, H, box or RHS", and Fig. 2C reduces a box flange with the same
   coefficient "b" (= 37) as the web. The flange is therefore taken with the row ii) axial
   compression limits 27e / 33e / 37e (uniform compression in the flange also under bending).
4. Web in bending. Table 2 ii) "neutral axis at mid-depth" row (70e, 80e, 117e) is used for pure
   major-axis bending. For an axially loaded web the axial row is used.
5. Plastic modulus Zp of the rolled I sections. SP 6(1) prints Ze only. Zp is computed from the
   rectangles of Fig. 2A dimensions (h, B, tf, tw), ignoring the root fillets: Zp = B tf (h - tf)
   + tw (h - 2 tf)^2 / 4. This slightly underestimates the true Zp (fillets add a few percent). For
   hollow sections the printed plastic modulus S of IS 4923 is used, as instructed.
6. Class under combined loading. The class used for the interaction check is that of the section
   for the actions present. For the two combined cases (f) the web ratio is below the lowest limit
   that any Table 2 row can give, or the governing element is the flange, so the class does not
   depend on the stress distribution.
7. Class 4 effective modulus in bending. Only the slender compression flange is reduced (Fig. 2C);
   the class 1 web and the tension flange stay whole. Zeff is the elastic modulus of the reduced
   section about its own neutral axis, taken to the extreme compression fibre (15.2.2).

## 1. Case a) ISMB 300 (E250)

Data (SP 6(1) Table I): h 300, B 140, tf 12.4, tw 7.5, A 56.26 cm2, Ze 573.6 cm3, r1 14.

| Quantity | Clause | Formula | Value |
|---|---|---|---|
| fy | Table 1 viii) | tf = 12.4 < 20 | 250 MPa |
| e | Table 2 Note 2 | sqrt(250/250) | 1.000 |
| flange b/tf (R1) | Fig. 2A, Table 2 i) | 70 / 12.4 | 5.645, class 1 (limit 8.7) |
| web d/tw (R1) | Fig. 2A | 275.2 / 7.5 | 36.69 |
| web in bending | Table 2 ii) NA mid-depth | 36.69 <= 70 | class 1 |
| web in axial compression | Table 2 ii) | 33 < 36.69 <= 37 | class 3 |
| section class, bending | 10.8.2 | worst of flange, web | class 1 (plastic) |
| section class, axial | 10.8.2 | worst of web | class 3 (semi-compact) |
| R2 (clear of root) | Note 3 | b = 52.25 (4.21), d = 247.2 (32.96) | bending class 1; axial class 2 (32.96 <= 33) |
| Ag | 10.7.1 a) | 5626 mm2 | 5626 |
| N_Rd tension | 13.2 | Ag fy / 1.10 | 1278.64 kN |
| N_Rd compression, cross-section | 14.3.2 | Ae = Ag (class <= 3), Ae fy / 1.10 | 1278.64 kN |
| Zp (reading 5) | 15.2.1.2 | 140 x 12.4 x 287.6 + 7.5 x 275.2^2 / 4 | 641.28 cm3 |
| Zp / Ze | 15.2.1.2 | 641.28 / 573.6 | 1.118 (< 1.2, cap does not bind) |
| Md major axis | 15.2.1.2 | beta_b = 1, Zp fy / 1.10 | 145.74 kNm |
| 1.2 Ze fy / gamma_m0 | 15.2.1.2 | 1.2 x 573.6e3 x 250 / 1.10 | 156.44 kNm (not binding) |
| Md if semi-compact | 15.2.1.2 | Ze fy / 1.10 | 130.36 kNm (for reference) |

## 2. Case b) ISMB 600 (deep web)

Data: h 600, B 210, tf 20.8, tw 12.0, A 156.21 cm2, Ze 3060.4 cm3, r1 20.

| Quantity | Clause | Formula | Value |
|---|---|---|---|
| fy | Table 1 viii) | tf = 20.8, band 20 to 40 | 240 MPa |
| e | Table 2 Note 2 | sqrt(250/240) | 1.0206 |
| flange b/tf (R1) | Table 2 i) | 105 / 20.8 | 5.048, class 1 (limit 8.88) |
| web d/tw (R1) | Fig. 2A | 558.4 / 12 | 46.53 |
| web in bending | Table 2 ii) NA mid-depth | 46.53 <= 70e = 71.44 | class 1 |
| web in axial compression | Table 2 ii) | 46.53 > 37e = 37.76 | class 4 (slender) |
| section class, bending | 10.8.2 | | class 1 (plastic) |
| section class, axial | 10.8.2 | | class 4 (slender) |
| R2 | Note 3 | d = 518.4, d/tw = 43.20 | same classes (43.20 > 37.76) |
| effective web width | Fig. 2C, 10.8.2 d) | 37 e tw = 37 x 1.0206 x 12 | 453.16 mm |
| web width removed | 10.7.1 b) 1) | 558.4 - 453.16 = 105.24 | 105.24 mm |
| Ae | 14.3.2 | 15621 - 105.24 x 12 | 14358.07 mm2 |
| N_Rd tension | 13.2 | 15621 x 240 / 1.10 | 3408.22 kN |
| N_Rd compression, cross-section | 14.3.2 | Ae x 240 / 1.10 | 3132.67 kN |
| Zp (reading 5) | 15.2.1.2 | 210 x 20.8 x 579.2 + 12 x 558.4^2 / 4 | 3465.38 cm3 |
| Zp / Ze | | 3465.38 / 3060.4 | 1.132 (< 1.2) |
| Md major axis | 15.2.1.2 | Zp x 240 / 1.10 | 756.08 kNm |
| d/tw check for shear buckling | Table 2 Note 3 | 46.5 < 67 | not required |

## 3. Case c) ISHB 300 (58.8 kg/m)

The designation repeats in SP 6(1); the row with w = 58.8 kg/m is used. Data: h 300, B 250,
tf 10.6, tw 7.6, A 74.85 cm2, Ze 836.3 cm3, r1 11.

| Quantity | Clause | Formula | Value |
|---|---|---|---|
| fy, e | Table 1, Table 2 Note 2 | tf = 10.6 < 20 | 250 MPa, 1.000 |
| flange b/tf (R1) | Table 2 i) | 125 / 10.6 | 11.79: 9.7 < 11.79 <= 13.6, class 3 |
| web d/tw (R1) | Fig. 2A | 278.8 / 7.6 | 36.68 |
| web in bending | Table 2 ii) | <= 70 | class 1 |
| web in axial compression | Table 2 ii) | 33 < 36.68 <= 37 | class 3 |
| section class, bending | 10.8.2 | flange governs | class 3 (semi-compact) |
| section class, axial | 10.8.2 | web governs | class 3 |
| R2 | Note 3 | b = 110.2 (10.40), d = 256.8 (33.79) | class 3 in both |
| N_Rd tension | 13.2 | 7485 x 250 / 1.10 | 1701.14 kN |
| N_Rd compression, cross-section | 14.3.2 | Ae = Ag | 1701.14 kN |
| Md major axis | 15.2.1.2 | beta_b = Ze/Zp, so Md = Ze fy / 1.10 = 836.3e3 x 250 / 1.10 | 190.07 kNm |

(For a semi-compact section Zp cancels, so the result does not depend on the Zp reading.)

## 4. Case d) SHS 100 x 100 x 4.0 (IS 4923 Table 1)

Data: D = B = 100, t 4.0, A 14.95 cm2, Z 45.27 cm3, S 53.3 cm3.

| Quantity | Clause | Formula | Value |
|---|---|---|---|
| fy, e | Table 1, Note 2 | t = 4 < 20 | 250 MPa, 1.000 |
| b, d (reading 2) | Fig. 2A | 100 - 2 x 4 | 92 mm |
| flange b/t (reading 3) | Table 2 ii) axial row | 92 / 4 | 23.0 <= 27, class 1 |
| web d/t in bending | Table 2 ii) NA mid-depth | 23.0 <= 70 | class 1 |
| web d/t axial | Table 2 ii) | 23.0 <= 27 | class 1 |
| section class | 10.8.2 | | class 1 in bending and in axial compression |
| sensitivity | | b = 84 (21.0) or 88 (22.0) | class 1 as well |
| N_Rd tension | 13.2 | 1495 x 250 / 1.10 | 339.77 kN |
| N_Rd compression, cross-section | 14.3.2 | Ae = Ag | 339.77 kN |
| Md major axis | 15.2.1.2 | beta_b = 1, S fy / 1.10 = 53.3e3 x 250 / 1.10 | 12.114 kNm |
| S / Z | | 53.3 / 45.27 | 1.177 (< 1.2, cap does not bind; cap = 12.346 kNm) |

## 5. Case e) slender sections

### e1) SHS 180 x 180 x 4 (IS 4923 Amendment 2 row)

Data: D = B = 180, t 4, A 27.9 cm2, Z 159 cm3, S 184 cm3. fy = 250, e = 1.

| Quantity | Clause | Formula | Value |
|---|---|---|---|
| wall b/t (reading 2) | Fig. 2A | (180 - 8) / 4 | 43.0 |
| compression flange | Table 2 ii) (reading 3) | 43.0 > 37 | class 4 (slender) |
| web in bending | Table 2 ii) NA mid-depth | 43.0 <= 70 | class 1 |
| web in axial compression | Table 2 ii) | 43.0 > 37 | class 4 |
| section class | 10.8.2 | | class 4, in bending and in axial compression |
| sensitivity | | b = 164 (41.0), 168 (42.0) | class 4 as well |
| effective width per wall | Fig. 2C, 10.8.2 d) | 37 e t = 37 x 1 x 4 | 148 mm |
| removed per wall | 10.7.1 b) 1) | 172 - 148 | 24 mm |
| Ae | 14.3.2 | 2790 - 4 x 24 x 4 | 2406.0 mm2 |
| N_Rd tension | 13.2 | 2790 x 250 / 1.10 | 634.09 kN |
| N_Rd compression, cross-section | 14.3.2 | 2406 x 250 / 1.10 | 546.82 kN |
| reduced flange strip | Fig. 2C | 24 x 4, centroid 88 above axis | 96 mm2 |
| centroid shift | | 96 x 88 / (2790 - 96) | 3.136 mm downward |
| Ieff | | 14.31e6 - 96 x 88^2 - 24 x 4^3/12 - 2694 x 3.136^2 | 13.540e6 mm4 |
| Zeff (to compression fibre, 93.136 mm) | 15.2.2 | 13.540e6 / 93.136 | 145.38 cm3 |
| Md major axis | 15.2.2, 15.2.1.2 | beta_b Zp = Zeff, Zeff fy / 1.10 | 33.04 kNm |
| gross reference | | S fy / 1.10 | 41.82 kNm (class 4 loses 21 %) |
| alternative (b = 164) | | Ae = 2534; Zeff = 149.92 cm3 | N_Rd,c = 575.91 kN; Md = 34.07 kNm |

### e2) ISJB 150 (light beam, 7.1 kg/m)

Data: h 150, B 50, tf 4.6, tw 3.0, A 9.01 cm2, Ze 42.9 cm3. fy = 250, e = 1.

| Quantity | Clause | Formula | Value |
|---|---|---|---|
| flange b/tf (R1) | Table 2 i) | 25 / 4.6 | 5.43, class 1 |
| web d/tw (R1) | Fig. 2A | 140.8 / 3 | 46.93 |
| web in bending | Table 2 ii) | <= 70 | class 1 |
| web in axial compression | Table 2 ii) | > 37 | class 4 |
| R2 | Note 3 | d = 130.8, 43.6 | class 4 as well |
| effective web | Fig. 2C | 37 x 3 | 111 mm (removed 29.8) |
| Ae | 14.3.2 | 901 - 29.8 x 3 | 811.6 mm2 |
| N_Rd tension | 13.2 | 901 x 250 / 1.10 | 204.77 kN |
| N_Rd compression, cross-section | 14.3.2 | 811.6 x 250 / 1.10 | 184.45 kN |
| Zp (reading 5) | | 50 x 4.6 x 145.4 + 3 x 140.8^2 / 4 | 48.31 cm3 |
| Md | 15.2.1.2 | Zp fy / 1.10 (class 1 in bending; 1.2 Ze = 51.5 > 48.31) | 10.98 kNm |

## 6. Case f) combined axial force N and major-axis moment Mz

Each case at N = 0.5 Nd and Mz = 0.5 Md with Nd = Ag fy / gamma_m0 (16.3.1.1 definition) and Md
from the single-action cases above. Section strength only (16.3.1); the overall member checks of
16.3.2 need a length and are outside this check. My = 0.

### f1) SHS 100 x 100 x 4.0 (class 1, plastic)

| Quantity | Clause | Formula | Value |
|---|---|---|---|
| Nd, Mdz | 16.3.1.1, case d | | 339.77 kN, 12.114 kNm |
| n | 16.3.1.1 | N / Nd | 0.5 |
| aw | 16.3.1.2 d) | (A - 2 b tf) / A <= 0.5 = (1495 - 800) / 1495 | 0.4649 |
| Mndz | 16.3.1.2 d) | Mdz (1 - n) / (1 - 0.5 aw) <= Mdz = 12.114 x 0.5 / 0.7676 | 7.891 kNm |
| alpha_1 = alpha_2 | Table 17 iii) | 1.66 / (1 - 1.13 n^2) <= 6 | 2.3136 |
| utilisation | 16.3.1.1 | (Mz / Mndz)^alpha_2, with Mz = 6.057 | (0.7676)^2.3136 = 0.5422 |
| conservative alternative | 16.3.1.1 | N / Nd + Mz / Mdz | 1.000 |

### f2) ISHB 300 (class 3, semi-compact)

| Quantity | Clause | Formula | Value |
|---|---|---|---|
| Nd, Mdz | case c | | 1701.14 kN, 190.07 kNm |
| check | 16.3.1.3 | N / Nd + Mz / Mdz <= 1.0 | 0.5 + 0.5 = 1.000 |

The standard prescribes the linear sum for semi-compact sections (16.3.1.3), so the utilisation is
exactly 1.0 at 50 % / 50 %.

### f3) ISMB 300 (bending class 1, axial class 3), added because the class changes under N + M

The class argument below (web fully compressed, class 3) was worked out by hand before the module
was opened; the case was written up as a separate case after the first module run showed class 3
and 1.059, and the arithmetic was then redone from the standard's formulas, not copied.

| Quantity | Clause | Formula | Value |
|---|---|---|---|
| Nd, Mdz (class 1) | cases a | | 1278.64 kN, 145.745 kNm |
| aw | 16.3.1.2 b), c) | (A - 2 B tf) / A = (5626 - 3472) / 5626 | 0.383 |
| web under N = 0.5 Nd | Table 2 ii | n = 0.5 > aw, so the plastic neutral axis is in the flange and the whole web is compressed, r1 = 1 | class 2 limit 182 e / (6.53 r1 - 1) = 32.91 |
| web ratio | Fig. 2A | 36.69 > 32.91 (also > 27.1 for class 1) | web class 3 |
| section class | 10.8.2 | | class 3 (semi-compact) |
| Mdz for class 3 | 15.2.1.2 | Ze fy / 1.10 = 573.6e3 x 250 / 1.10 | 130.364 kNm |
| check | 16.3.1.3 | N / Nd + Mz / Mdz = 0.5 + 72.872 / 130.364 | 1.0590, fails |

Reading 2 (clear of root, d/tw = 32.96) would give 32.96 > 32.91, so class 3 as well: the result
does not change. Note that the bending moment used (50 % of the class 1 Md) is larger than the
class 3 moment resistance, which is why the check fails.

## 7. Summary of the hand numbers

| Case | Class bending | Class axial | N_Rd,t kN | N_Rd,c kN | Md kNm |
|---|---|---|---|---|---|
| a ISMB 300 | 1 | 3 (R2: 2) | 1278.64 | 1278.64 | 145.74 (Zp rectangles) |
| b ISMB 600 | 1 | 4 | 3408.22 | 3132.67 | 756.08 |
| c ISHB 300 | 3 | 3 | 1701.14 | 1701.14 | 190.07 |
| d SHS 100x100x4 | 1 | 1 | 339.77 | 339.77 | 12.114 |
| e1 SHS 180x180x4 | 4 | 4 | 634.09 | 546.82 | 33.04 |
| e2 ISJB 150 | 1 | 4 | 204.77 | 184.45 | 10.98 |
| f1 SHS 100x100x4, n = 0.5 | 1 | 1 | | | utilisation 0.5422 |
| f2 ISHB 300, n = 0.5 | 3 | 3 | | | utilisation 1.000 |
| f3 ISMB 300, n = 0.5 | 3 under N + M | | | | utilisation 1.0590 |

## 8. Step 2: comparison with the module

Done only after sections 0 to 7 were written. The module was called through `classify`,
`axial_tension_resistance`, `axial_compression_resistance`, `bending_resistance_major` and `check`
(`src/stainless_csm/comparison/is800.py`). The module's docstring states the same readings of
Fig. 2A that this check arrived at independently (b = B/2 and d = h - 2 tf for I sections; b and
d between the inner faces for hollow sections; the row ii limits for hollow compression flanges),
so the two calculations share their reading of the standard, not any code.

| Case | Classes (bending / axial) | N_Rd,t | N_Rd,c | Md | Tolerance used |
|---|---|---|---|---|---|
| a ISMB 300 | equal (1 / 3) | equal | equal | equal | 1e-4 relative |
| b ISMB 600 | equal (1 / 4) | equal | equal | equal | 1e-4 |
| c ISHB 300 | equal (3 / 3) | equal | equal | equal | 1e-4 |
| d SHS 100x100x4 | equal (1 / 1) | equal | equal | equal | 1e-4 |
| e1 SHS 180x180x4 | equal (4 / 4) | equal | equal | 33.0406 vs 33.0823 kNm (+0.13 %) | 1e-4; Md 0.5 % |
| e2 ISJB 150 | equal (1 / 4) | equal | equal | equal | 1e-4 |
| f1 SHS 100x100x4 | class 1 | | | 0.7676 vs 0.5422 (see below) | 1e-4 on the base ratio |
| f2 ISHB 300 | class 3 | | | 1.000 equal | 1e-4 |
| f3 ISMB 300 | class 3 | | | 1.0590 equal | 1e-4 |

Agreement to six digits in every case where formula and inputs coincide, including the plastic
moduli of the I sections (module and hand both use the Fig. 2A rectangles; the printed S of IS 4923
for hollow sections).

Differences, each with its cause:

1. e1 effective modulus, Md 33.0406 (hand) against 33.0823 kNm (module), +0.126 %. Category (b),
   different but valid reading of 10.8.2 d) and Fig. 2C with 15.2.2. The hand calculation removes the
   24 mm x 4 mm strip from the printed I of IS 4923 (which includes the corner radii) and moves
   the centroid. The module builds the sharp-cornered box, removes the strip, and scales the result
   by printed Ze / idealised Ze. The standard says nothing on how to build Zeff for a rounded box;
   both are defensible and the difference is far below the 0.5 % tolerance. The resistance
   is class 4 in both.
2. f1 utilisation, 0.7676 (module) against 0.5422 (hand). Category (b), reporting convention. The
   check of 16.3.1.1 is (Mz / Mndz)^alpha_2 <= 1 with alpha_2 = 2.3136. With one moment only the module
   reports the base ratio Mz / Mndz, noted in its docstring as "pass/fail identical to term <= 1";
   the hand value applies the exponent. Mndz = 7.8910 kNm, aw = 0.4649 and alpha = 2.3136 agree
   (the module's utilisation raised to 2.3136 equals 0.5422). The power form is not proportional
   to the load factor, so the base ratio is the more useful number to quote as a utilisation.
3. ISMB 300 axial class. Under reading R1 (Fig. 2A, as the module) it is class 3; under R2 (clear
   of the root radius, from the Note 3 wording) it is class 2 (32.96 <= 33). This is a difference
   of reading in the standard, category (b), and has no effect on any resistance because Ae = Ag
   for classes 1 to 3 and the interaction check changes class only at the 50 % / 50 % point
   (f3, class 3 in both readings).
4. Combined class. The module takes the combined section class as the worst of the compression and
   bending classes (its docstring: conservative). The hand calculation derives the class from the
   web's stress state under N + M (Table 2 ii, r1). They coincide in f1, f2 and f3. They would
   differ for a section whose web is class 1 in bending and class 3 in axial compression but is
   mostly in tension under a small N: the module would use the linear form 16.3.1.3 with the
   class 3 moment, the hand reading could keep class 1 and the larger Mnd. No such case arises
   in this set; it is a conservative simplification, not an error.

No category (a) finding (no bug in `is800.py`) and no category (c) finding (my own arithmetic was
not corrected after the comparison).

Things the check could not settle (not found in IS 800:2026 as printed): there is no Table 2 row
for the internal flange of a box or RHS (the 2007 limits 29.3 / 33.5 / 42 are gone), so both the
module and this check borrow the web row ii (27 / 33 / 37). If the BIS drafting intends other
limits for flanges the classes of the stocky hollow sections do not change, but a section with
b/t between 27 and 37 might.
