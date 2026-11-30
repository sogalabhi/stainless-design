# Cost comparison: headline requirements

INR, per metre of member unless stated; a 10 m member costs ten times as much (the model is linear in length). Initial cost = material + fabrication and erection + protection; life-cycle cost = initial cost + present value of maintenance over the life (cost-model of `cost.py`, inputs in `comparison_cost_inputs.json`, sources in `sources.md`). Base case: base price set, 10% discount rate. The stainless design of each pair is the lighter of its EN normal and CSM best-of designs; break-even year 0 means stainless is not dearer even at year 0, 'none' means never within the life. All other requirements and levels are in `cost.csv`.

## case A, 500 kN, catalogue

| Design | Section | kg/m | m2/m | Initial per m | Initial, 10 m | LCC 50 y inland, per m | LCC 50 y coastal, per m | LCC inland, 10 m | LCC coastal, 10 m |
|---|---|---|---|---|---|---|---|---|---|
| E250 painted | 113.5 x 113.5 x 5.4 | 17.74 | 0.435 | 1892 | 18924 | 2782 | 3807 | 27817 | 38068 |
| E250 galvanised | 113.5 x 113.5 x 5.4 | 17.74 | 0.435 | 2022 | 20224 |  | 3971 |  | 39712 |
| 1.4301 (CSM best-of) | 100.0 x 100.0 x 6.0 | 17.09 | 0.379 | 4494 | 44942 | 5270 |  | 52703 |  |
| 1.4404 (CSM best-of) | 100.0 x 100.0 x 6.0 | 17.30 | 0.379 | 8272 | 82715 |  | 9700 |  | 97000 |
| 1.4162 (CSM best-of) | 63.5 x 63.5 x 4.5 | 7.78 | 0.239 | 3757 | 37570 | 4406 | 4406 | 44058 | 44058 |
| 1.4462 (CSM best-of) | 63.5 x 63.5 x 4.5 | 7.88 | 0.239 | 4042 | 40422 | 4740 | 4740 | 47403 | 47403 |

| Environment | Mild steel | Stainless | Mass ratio | Initial cost ratio | LCC ratio, 50 y | LCC ratio, 100 y | LCC ratio 50 y, all prices and rates (7.3% to 12%) | Break-even, 50 y | Break-even, 100 y |
|---|---|---|---|---|---|---|---|---|---|
| inland | painted | 1.4301 | 0.963 | 2.375 | 1.895 | 1.731 | 1.60 to 2.29 | none | none |
| inland | painted | 1.4162 | 0.439 | 1.985 | 1.584 | 1.447 | 1.39 to 1.88 | none | none |
| inland | painted | 1.4462 | 0.444 | 2.136 | 1.704 | 1.557 | 1.38 to 2.20 | none | none |
| coastal | painted | 1.4404 | 0.975 | 4.371 | 2.548 | 2.116 | 1.45 to 3.01 | none | none |
| coastal | galvanised | 1.4404 | 0.975 | 4.090 | 2.443 | 2.043 | 1.40 to 2.86 | none | none |
| coastal | painted | 1.4162 | 0.439 | 1.985 | 1.157 | 0.961 | 0.79 to 1.54 | none | 85 |
| coastal | galvanised | 1.4162 | 0.439 | 1.858 | 1.109 | 0.928 | 0.76 to 1.46 | none | 75 |
| coastal | painted | 1.4462 | 0.444 | 2.136 | 1.245 | 1.034 | 0.83 to 1.73 | none | none |
| coastal | galvanised | 1.4462 | 0.444 | 1.999 | 1.194 | 0.998 | 0.80 to 1.64 | none | 100 |

## case A, 500 kN, plate box

| Design | Section | kg/m | m2/m | Initial per m | Initial, 10 m | LCC 50 y inland, per m | LCC 50 y coastal, per m | LCC inland, 10 m | LCC coastal, 10 m |
|---|---|---|---|---|---|---|---|---|---|
| E250 painted | PB 100x75x7 | 17.69 | 0.350 | 1827 | 18268 | 2623 | 3447 | 26227 | 34466 |
| E250 galvanised | PB 100x75x7 | 17.69 | 0.350 | 2017 | 20171 |  | 3687 |  | 36874 |
| 1.4301 (CSM best-of) | PB 110x82.5x6 | 17.11 | 0.385 | 4500 | 45003 | 5278 |  | 52775 |  |
| 1.4404 (CSM best-of) | PB 110x82.5x6 | 17.33 | 0.385 | 8283 | 82828 |  | 9713 |  | 97132 |
| 1.4162 (EN normal) | PB 110x55x4 | 9.67 | 0.330 | 4671 | 46712 | 5478 | 5478 | 54779 | 54779 |
| 1.4462 (EN normal) | PB 110x55x4 | 9.80 | 0.330 | 5026 | 50258 | 5894 | 5894 | 58937 | 58937 |

| Environment | Mild steel | Stainless | Mass ratio | Initial cost ratio | LCC ratio, 50 y | LCC ratio, 100 y | LCC ratio 50 y, all prices and rates (7.3% to 12%) | Break-even, 50 y | Break-even, 100 y |
|---|---|---|---|---|---|---|---|---|---|
| inland | painted | 1.4301 | 0.967 | 2.463 | 2.012 | 1.862 | 1.73 to 2.41 | none | none |
| inland | painted | 1.4162 | 0.547 | 2.557 | 2.089 | 1.933 | 1.86 to 2.45 | none | none |
| inland | painted | 1.4462 | 0.554 | 2.751 | 2.247 | 2.079 | 1.84 to 2.90 | none | none |
| coastal | painted | 1.4404 | 0.979 | 4.534 | 2.818 | 2.386 | 1.67 to 3.27 | none | none |
| coastal | galvanised | 1.4404 | 0.979 | 4.106 | 2.634 | 2.252 | 1.57 to 3.02 | none | none |
| coastal | painted | 1.4162 | 0.547 | 2.557 | 1.589 | 1.345 | 1.13 to 2.07 | none | none |
| coastal | galvanised | 1.4162 | 0.547 | 2.316 | 1.486 | 1.270 | 1.07 to 1.91 | none | none |
| coastal | painted | 1.4462 | 0.554 | 2.751 | 1.710 | 1.448 | 1.17 to 2.36 | none | none |
| coastal | galvanised | 1.4462 | 0.554 | 2.492 | 1.598 | 1.367 | 1.11 to 2.16 | none | none |

## case B, 100 kN m, catalogue

| Design | Section | kg/m | m2/m | Initial per m | Initial, 10 m | LCC 50 y inland, per m | LCC 50 y coastal, per m | LCC inland, 10 m | LCC coastal, 10 m |
|---|---|---|---|---|---|---|---|---|---|
| E250 painted | ISMB 250 | 37.30 | 0.986 | 4030 | 40298 | 5976 | 8297 | 59760 | 82974 |
| E250 galvanised | ISMB 250 | 37.30 | 0.986 | 4252 | 42522 |  | 8579 |  | 85789 |
| 1.4301 (CSM best-of) | ISMB 250 | 37.54 | 0.986 | 9872 | 98724 | 11577 |  | 115774 |  |
| 1.4404 (CSM best-of) | ISMB 250 | 38.01 | 0.986 | 18170 | 181701 |  | 21308 |  | 213081 |
| 1.4162 (EN normal) | ISLB 225 | 23.05 | 0.838 | 11134 | 111336 | 13056 | 13056 | 130564 | 130564 |
| 1.4462 (EN normal) | ISLB 225 | 23.35 | 0.838 | 11979 | 119787 | 14047 | 14047 | 140475 | 140475 |

| Environment | Mild steel | Stainless | Mass ratio | Initial cost ratio | LCC ratio, 50 y | LCC ratio, 100 y | LCC ratio 50 y, all prices and rates (7.3% to 12%) | Break-even, 50 y | Break-even, 100 y |
|---|---|---|---|---|---|---|---|---|---|
| inland | painted | 1.4301 | 1.006 | 2.450 | 1.937 | 1.762 | 1.62 to 2.35 | none | none |
| inland | painted | 1.4162 | 0.618 | 2.763 | 2.185 | 1.988 | 1.91 to 2.60 | none | none |
| inland | painted | 1.4462 | 0.626 | 2.973 | 2.351 | 2.138 | 1.90 to 3.03 | none | none |
| coastal | painted | 1.4404 | 1.019 | 4.509 | 2.568 | 2.119 | 1.44 to 3.05 | none | none |
| coastal | galvanised | 1.4404 | 1.019 | 4.273 | 2.484 | 2.061 | 1.40 to 2.93 | none | none |
| coastal | painted | 1.4162 | 0.618 | 2.763 | 1.574 | 1.298 | 1.06 to 2.11 | none | none |
| coastal | galvanised | 1.4162 | 0.618 | 2.618 | 1.522 | 1.263 | 1.03 to 2.02 | none | none |
| coastal | painted | 1.4462 | 0.626 | 2.973 | 1.693 | 1.397 | 1.12 to 2.36 | none | none |
| coastal | galvanised | 1.4462 | 0.626 | 2.817 | 1.637 | 1.359 | 1.09 to 2.26 | none | none |

## case B, 100 kN m, plate box

| Design | Section | kg/m | m2/m | Initial per m | Initial, 10 m | LCC 50 y inland, per m | LCC 50 y coastal, per m | LCC inland, 10 m | LCC coastal, 10 m |
|---|---|---|---|---|---|---|---|---|---|
| E250 painted | PB 310x155x5 | 35.72 | 0.930 | 3848 | 38485 | 5697 | 7886 | 56966 | 78857 |
| E250 galvanised | PB 310x155x5 | 35.72 | 0.930 | 4072 | 40718 |  | 8168 |  | 81683 |
| 1.4301 (EN normal) | PB 330x165x5 | 38.31 | 0.990 | 10077 | 100768 | 11817 |  | 118171 |  |
| 1.4404 (EN normal) | PB 330x165x5 | 38.80 | 0.990 | 18546 | 185464 |  | 21749 |  | 217494 |
| 1.4162 (EN normal) | PB 230x115x5 | 25.80 | 0.690 | 12459 | 124590 | 14611 | 14611 | 146107 | 146107 |
| 1.4462 (EN normal) | PB 230x115x5 | 26.13 | 0.690 | 13405 | 134047 | 15720 | 15720 | 157197 | 157197 |

| Environment | Mild steel | Stainless | Mass ratio | Initial cost ratio | LCC ratio, 50 y | LCC ratio, 100 y | LCC ratio 50 y, all prices and rates (7.3% to 12%) | Break-even, 50 y | Break-even, 100 y |
|---|---|---|---|---|---|---|---|---|---|
| inland | painted | 1.4301 | 1.073 | 2.618 | 2.074 | 1.889 | 1.74 to 2.52 | none | none |
| inland | painted | 1.4162 | 0.722 | 3.237 | 2.565 | 2.336 | 2.25 to 3.05 | none | none |
| inland | painted | 1.4462 | 0.732 | 3.483 | 2.760 | 2.513 | 2.23 to 3.56 | none | none |
| coastal | painted | 1.4404 | 1.086 | 4.819 | 2.758 | 2.279 | 1.55 to 3.27 | none | none |
| coastal | galvanised | 1.4404 | 1.086 | 4.555 | 2.663 | 2.213 | 1.51 to 3.14 | none | none |
| coastal | painted | 1.4162 | 0.722 | 3.237 | 1.853 | 1.531 | 1.25 to 2.48 | none | none |
| coastal | galvanised | 1.4162 | 0.722 | 3.060 | 1.789 | 1.487 | 1.21 to 2.37 | none | none |
| coastal | painted | 1.4462 | 0.732 | 3.483 | 1.993 | 1.647 | 1.32 to 2.78 | none | none |
| coastal | galvanised | 1.4462 | 0.732 | 3.292 | 1.925 | 1.600 | 1.28 to 2.65 | none | none |

## case D, 500 kN, catalogue

| Design | Section | kg/m | m2/m | Initial per m | Initial, 10 m | LCC 50 y inland, per m | LCC 50 y coastal, per m | LCC inland, 10 m | LCC coastal, 10 m |
|---|---|---|---|---|---|---|---|---|---|
| E250 painted | ISMB 250 | 37.30 | 0.986 | 4030 | 40298 | 5976 | 8297 | 59760 | 82974 |
| E250 galvanised | ISMB 250 | 37.30 | 0.986 | 4252 | 42522 |  | 8579 |  | 85789 |
| 1.4301 (CSM best-of) | ISMB 250 | 37.54 | 0.986 | 9872 | 98724 | 11577 |  | 115774 |  |
| 1.4404 (CSM best-of) | ISMB 250 | 38.01 | 0.986 | 18170 | 181701 |  | 21308 |  | 213081 |
| 1.4162 (EN normal) | ISWB 175 | 21.68 | 0.838 | 10470 | 104703 | 12279 | 12279 | 122786 | 122786 |
| 1.4462 (EN normal) | ISWB 175 | 21.96 | 0.838 | 11265 | 112651 | 13211 | 13211 | 132106 | 132106 |

| Environment | Mild steel | Stainless | Mass ratio | Initial cost ratio | LCC ratio, 50 y | LCC ratio, 100 y | LCC ratio 50 y, all prices and rates (7.3% to 12%) | Break-even, 50 y | Break-even, 100 y |
|---|---|---|---|---|---|---|---|---|---|
| inland | painted | 1.4301 | 1.006 | 2.450 | 1.937 | 1.762 | 1.62 to 2.35 | none | none |
| inland | painted | 1.4162 | 0.581 | 2.598 | 2.055 | 1.869 | 1.80 to 2.45 | none | none |
| inland | painted | 1.4462 | 0.589 | 2.796 | 2.211 | 2.011 | 1.79 to 2.85 | none | none |
| coastal | painted | 1.4404 | 1.019 | 4.509 | 2.568 | 2.119 | 1.44 to 3.05 | none | none |
| coastal | galvanised | 1.4404 | 1.019 | 4.273 | 2.484 | 2.061 | 1.40 to 2.93 | none | none |
| coastal | painted | 1.4162 | 0.581 | 2.598 | 1.480 | 1.221 | 0.99 to 1.98 | none | none |
| coastal | galvanised | 1.4162 | 0.581 | 2.462 | 1.431 | 1.188 | 0.97 to 1.90 | none | none |
| coastal | painted | 1.4462 | 0.589 | 2.796 | 1.592 | 1.314 | 1.05 to 2.22 | none | none |
| coastal | galvanised | 1.4462 | 0.589 | 2.649 | 1.540 | 1.278 | 1.02 to 2.12 | none | none |

## case D, 500 kN, plate box

| Design | Section | kg/m | m2/m | Initial per m | Initial, 10 m | LCC 50 y inland, per m | LCC 50 y coastal, per m | LCC inland, 10 m | LCC coastal, 10 m |
|---|---|---|---|---|---|---|---|---|---|
| E250 painted | PB 230x115x7 | 36.38 | 0.690 | 3734 | 37343 | 5339 | 6963 | 53388 | 69630 |
| E250 galvanised | PB 230x115x7 | 36.38 | 0.690 | 4147 | 41470 |  | 7485 |  | 74850 |
| 1.4301 (CSM best-of) | PB 240x120x7 | 38.27 | 0.720 | 10064 | 100644 | 11803 |  | 118025 |  |
| 1.4404 (CSM best-of) | PB 240x120x7 | 38.75 | 0.720 | 18523 | 185235 |  | 21722 |  | 217225 |
| 1.4162 (CSM best-of) | PB 160x80x6 | 21.07 | 0.480 | 10175 | 101755 | 11933 | 11933 | 119328 | 119328 |
| 1.4462 (CSM best-of) | PB 160x80x6 | 21.34 | 0.480 | 10948 | 109478 | 12839 | 12839 | 128385 | 128385 |

| Environment | Mild steel | Stainless | Mass ratio | Initial cost ratio | LCC ratio, 50 y | LCC ratio, 100 y | LCC ratio 50 y, all prices and rates (7.3% to 12%) | Break-even, 50 y | Break-even, 100 y |
|---|---|---|---|---|---|---|---|---|---|
| inland | painted | 1.4301 | 1.052 | 2.695 | 2.211 | 2.050 | 1.91 to 2.64 | none | none |
| inland | painted | 1.4162 | 0.579 | 2.725 | 2.235 | 2.073 | 2.00 to 2.62 | none | none |
| inland | painted | 1.4462 | 0.587 | 2.932 | 2.405 | 2.230 | 1.98 to 3.10 | none | none |
| coastal | painted | 1.4404 | 1.065 | 4.960 | 3.120 | 2.651 | 1.86 to 3.60 | none | none |
| coastal | galvanised | 1.4404 | 1.065 | 4.467 | 2.902 | 2.491 | 1.75 to 3.32 | none | none |
| coastal | painted | 1.4162 | 0.579 | 2.725 | 1.714 | 1.456 | 1.23 to 2.22 | none | none |
| coastal | galvanised | 1.4162 | 0.579 | 2.454 | 1.594 | 1.369 | 1.15 to 2.04 | none | none |
| coastal | painted | 1.4462 | 0.587 | 2.932 | 1.844 | 1.567 | 1.27 to 2.54 | none | none |
| coastal | galvanised | 1.4462 | 0.587 | 2.640 | 1.715 | 1.472 | 1.20 to 2.31 | none | none |

