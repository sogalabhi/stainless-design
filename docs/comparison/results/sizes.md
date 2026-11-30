# Lightest sections: all requirements, materials and methods

Cross-section level; loads are design values. Methods: IS 800 (E250), EN normal (EN 1993-1-4:2025, 7.5 and 8.2), CSM best-of (Annex B with fall-back and the better-of rule), CSM pure (raw CSM, falling back only where Annex B does not apply). The full fall-back reasons are in `sizes.csv`. For CSM rows without fall-back the cross-section class is not used; lambda_p,cs is given.

## Case A: axial compression

### 200 kN

Catalogue

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | 75.0 x 75.0 x 3.2 | class 1 | 7.01 | 0.289 | 0.985 | 1.000 | 14.1.2, 14.3.2 |  |
| 1.4301 | EN normal | 75.0 x 75.0 x 4.0 | class 1 | 8.64 | 0.286 | 0.957 | 1.233 | 8.2.3(1), Formula (8.7) |  |
| 1.4301 | CSM best-of | 63.5 x 63.5 x 4.5 | lambda 0.189 | 7.98 | 0.238 | 0.849 | 1.138 | B.6.2, Formula (B.16) |  |
| 1.4301 | CSM pure | 63.5 x 63.5 x 4.5 | lambda 0.189 | 7.98 | 0.238 | 0.849 | 1.138 | B.6.2, Formula (B.16) |  |
| 1.4404 | EN normal | 75.0 x 75.0 x 4.0 | class 1 | 8.75 | 0.286 | 0.957 | 1.249 | 8.2.3(1), Formula (8.7) |  |
| 1.4404 | CSM best-of | 63.5 x 63.5 x 4.5 | lambda 0.189 | 8.08 | 0.238 | 0.849 | 1.153 | B.6.2, Formula (B.16) |  |
| 1.4404 | CSM pure | 63.5 x 63.5 x 4.5 | lambda 0.189 | 8.08 | 0.238 | 0.849 | 1.153 | B.6.2, Formula (B.16) |  |
| 1.4162 | EN normal | 40.0 x 40.0 x 3.6 | class 1 | 3.78 | 0.148 | 0.996 | 0.539 | 8.2.3(1), Formula (8.7) |  |
| 1.4162 | CSM best-of | 38.0 x 38.0 x 2.9 | lambda 0.252 | 2.97 | 0.142 | 0.997 | 0.424 | B.6.2, Formula (B.16) |  |
| 1.4162 | CSM pure | 38.0 x 38.0 x 2.9 | lambda 0.252 | 2.97 | 0.142 | 0.997 | 0.424 | B.6.2, Formula (B.16) |  |
| 1.4462 | EN normal | 40.0 x 40.0 x 3.6 | class 1 | 3.83 | 0.148 | 0.996 | 0.546 | 8.2.3(1), Formula (8.7) |  |
| 1.4462 | CSM best-of | 38.0 x 38.0 x 2.9 | lambda 0.252 | 3.01 | 0.142 | 0.997 | 0.429 | B.6.2, Formula (B.16) |  |
| 1.4462 | CSM pure | 38.0 x 38.0 x 2.9 | lambda 0.252 | 3.01 | 0.142 | 0.997 | 0.429 | B.6.2, Formula (B.16) |  |

Plate box

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | PB 110x55x3 | class 3 | 7.49 | 0.330 | 0.922 | 1.000 | 14.1.2, 14.3.2 |  |
| 1.4301 | EN normal | PB 110x82.5x3 | class 1 | 8.84 | 0.385 | 0.936 | 1.180 | 8.2.3(1), Formula (8.7) |  |
| 1.4301 | CSM best-of | PB 120x60x3 | lambda 0.631 | 8.25 | 0.360 | 0.999 | 1.101 | B.6.2, Formula (B.16) |  |
| 1.4301 | CSM pure | PB 120x60x3 | lambda 0.631 | 8.25 | 0.360 | 0.999 | 1.101 | B.6.2, Formula (B.16) |  |
| 1.4404 | EN normal | PB 110x82.5x3 | class 1 | 8.95 | 0.385 | 0.936 | 1.195 | 8.2.3(1), Formula (8.7) |  |
| 1.4404 | CSM best-of | PB 120x60x3 | lambda 0.631 | 8.35 | 0.360 | 0.999 | 1.115 | B.6.2, Formula (B.16) |  |
| 1.4404 | CSM pure | PB 120x60x3 | lambda 0.631 | 8.35 | 0.360 | 0.999 | 1.115 | B.6.2, Formula (B.16) |  |
| 1.4162 | EN normal | PB 100x50x3 | class 4 | 6.65 | 0.300 | 0.628 | 0.888 | 8.2.3(1), Formula (8.7) |  |
| 1.4162 | CSM best-of | PB 100x50x3 | lambda 0.757 | 6.65 | 0.300 | 0.601 | 0.888 | B.6.2, Formula (B.15) |  |
| 1.4162 | CSM pure | PB 100x50x3 | lambda 0.757 | 6.65 | 0.300 | 0.601 | 0.888 | B.6.2, Formula (B.15) |  |
| 1.4462 | EN normal | PB 100x50x3 | class 4 | 6.74 | 0.300 | 0.628 | 0.900 | 8.2.3(1), Formula (8.7) |  |
| 1.4462 | CSM best-of | PB 100x50x3 | lambda 0.757 | 6.74 | 0.300 | 0.601 | 0.900 | B.6.2, Formula (B.15) |  |
| 1.4462 | CSM pure | PB 100x50x3 | lambda 0.757 | 6.74 | 0.300 | 0.601 | 0.900 | B.6.2, Formula (B.15) |  |

### 500 kN

Catalogue

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | 113.5 x 113.5 x 5.4 | class 1 | 17.74 | 0.435 | 0.974 | 1.000 | 14.1.2, 14.3.2 |  |
| 1.4301 | EN normal | 132.0 x 132.0 x 5.4 | class 1 | 21.01 | 0.509 | 0.985 | 1.185 | 8.2.3(1), Formula (8.7) |  |
| 1.4301 | CSM best-of | 100.0 x 100.0 x 6.0 | lambda 0.233 | 17.09 | 0.379 | 0.992 | 0.963 | B.6.2, Formula (B.16) |  |
| 1.4301 | CSM pure | 100.0 x 100.0 x 6.0 | lambda 0.233 | 17.09 | 0.379 | 0.992 | 0.963 | B.6.2, Formula (B.16) |  |
| 1.4404 | EN normal | 132.0 x 132.0 x 5.4 | class 1 | 21.28 | 0.509 | 0.985 | 1.200 | 8.2.3(1), Formula (8.7) |  |
| 1.4404 | CSM best-of | 100.0 x 100.0 x 6.0 | lambda 0.233 | 17.30 | 0.379 | 0.992 | 0.975 | B.6.2, Formula (B.16) |  |
| 1.4404 | CSM pure | 100.0 x 100.0 x 6.0 | lambda 0.233 | 17.30 | 0.379 | 0.992 | 0.975 | B.6.2, Formula (B.16) |  |
| 1.4162 | EN normal | 72.0 x 72.0 x 4.8 | class 1 | 9.47 | 0.272 | 0.993 | 0.534 | 8.2.3(1), Formula (8.7) |  |
| 1.4162 | CSM best-of | 63.5 x 63.5 x 4.5 | lambda 0.277 | 7.78 | 0.238 | 0.953 | 0.439 | B.6.2, Formula (B.16) |  |
| 1.4162 | CSM pure | 63.5 x 63.5 x 4.5 | lambda 0.277 | 7.78 | 0.238 | 0.953 | 0.439 | B.6.2, Formula (B.16) |  |
| 1.4462 | EN normal | 72.0 x 72.0 x 4.8 | class 1 | 9.60 | 0.272 | 0.993 | 0.541 | 8.2.3(1), Formula (8.7) |  |
| 1.4462 | CSM best-of | 63.5 x 63.5 x 4.5 | lambda 0.277 | 7.88 | 0.238 | 0.953 | 0.444 | B.6.2, Formula (B.16) |  |
| 1.4462 | CSM pure | 63.5 x 63.5 x 4.5 | lambda 0.277 | 7.88 | 0.238 | 0.953 | 0.444 | B.6.2, Formula (B.16) |  |

Plate box

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | PB 100x75x7 | class 1 | 17.69 | 0.350 | 0.976 | 1.000 | 14.1.2, 14.3.2 |  |
| 1.4301 | EN normal | PB 120x60x8 | class 1 | 20.73 | 0.360 | 0.998 | 1.172 | 8.2.3(1), Formula (8.7) |  |
| 1.4301 | CSM best-of | PB 110x82.5x6 | lambda 0.261 | 17.11 | 0.385 | 0.990 | 0.967 | B.6.2, Formula (B.16) |  |
| 1.4301 | CSM pure | PB 110x82.5x6 | lambda 0.261 | 17.11 | 0.385 | 0.990 | 0.967 | B.6.2, Formula (B.16) |  |
| 1.4404 | EN normal | PB 120x60x8 | class 1 | 20.99 | 0.360 | 0.998 | 1.186 | 8.2.3(1), Formula (8.7) |  |
| 1.4404 | CSM best-of | PB 110x82.5x6 | lambda 0.261 | 17.33 | 0.385 | 0.990 | 0.979 | B.6.2, Formula (B.16) |  |
| 1.4404 | CSM pure | PB 110x82.5x6 | lambda 0.261 | 17.33 | 0.385 | 0.990 | 0.979 | B.6.2, Formula (B.16) |  |
| 1.4162 | EN normal | PB 110x55x4 | class 2 | 9.67 | 0.330 | 0.973 | 0.547 | 8.2.3(1), Formula (8.7) |  |
| 1.4162 | CSM best-of | PB 110x55x4 | lambda 0.611 | 9.67 | 0.330 | 0.963 | 0.547 | B.6.2, Formula (B.16) |  |
| 1.4162 | CSM pure | PB 110x55x4 | lambda 0.611 | 9.67 | 0.330 | 0.963 | 0.547 | B.6.2, Formula (B.16) |  |
| 1.4462 | EN normal | PB 110x55x4 | class 2 | 9.80 | 0.330 | 0.973 | 0.554 | 8.2.3(1), Formula (8.7) |  |
| 1.4462 | CSM best-of | PB 110x55x4 | lambda 0.611 | 9.80 | 0.330 | 0.963 | 0.554 | B.6.2, Formula (B.16) |  |
| 1.4462 | CSM pure | PB 110x55x4 | lambda 0.611 | 9.80 | 0.330 | 0.963 | 0.554 | B.6.2, Formula (B.16) |  |

### 1000 kN

Catalogue

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | ISHB 150 | class 1 | 34.60 | 0.876 | 0.998 | 1.000 | 14.1.2, 14.3.2 |  |
| 1.4301 | EN normal | 180 x 180 x 8 | class 1 | 42.77 | 0.693 | 0.968 | 1.236 | 8.2.3(1), Formula (8.7) |  |
| 1.4301 | CSM best-of | ISHB 200 | lambda 0.503 | 40.26 | 1.184 | 0.997 | 1.163 | B.6.2, Formula (B.16) |  |
| 1.4301 | CSM pure | ISHB 200 | lambda 0.503 | 40.26 | 1.184 | 0.997 | 1.163 | B.6.2, Formula (B.16) |  |
| 1.4404 | EN normal | 180 x 180 x 8 | class 1 | 43.31 | 0.693 | 0.968 | 1.252 | 8.2.3(1), Formula (8.7) |  |
| 1.4404 | CSM best-of | ISHB 200 | lambda 0.503 | 40.76 | 1.184 | 0.997 | 1.178 | B.6.2, Formula (B.16) |  |
| 1.4404 | CSM pure | ISHB 200 | lambda 0.503 | 40.76 | 1.184 | 0.997 | 1.178 | B.6.2, Formula (B.16) |  |
| 1.4162 | EN normal | ISMB 175 | class 2 | 18.93 | 0.699 | 0.993 | 0.547 | 8.2.3(1), Formula (8.7) |  |
| 1.4162 | CSM best-of | 100.0 x 100.0 x 6.0 | lambda 0.341 | 16.66 | 0.379 | 0.915 | 0.481 | B.6.2, Formula (B.16) |  |
| 1.4162 | CSM pure | 100.0 x 100.0 x 6.0 | lambda 0.341 | 16.66 | 0.379 | 0.915 | 0.481 | B.6.2, Formula (B.16) |  |
| 1.4462 | EN normal | ISMB 175 | class 2 | 19.18 | 0.699 | 0.993 | 0.554 | 8.2.3(1), Formula (8.7) |  |
| 1.4462 | CSM best-of | 100.0 x 100.0 x 6.0 | lambda 0.341 | 16.87 | 0.379 | 0.915 | 0.488 | B.6.2, Formula (B.16) |  |
| 1.4462 | CSM pure | 100.0 x 100.0 x 6.0 | lambda 0.341 | 16.87 | 0.379 | 0.915 | 0.488 | B.6.2, Formula (B.16) |  |

Plate box

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | PB 150x112.5x9 | class 1 | 34.55 | 0.525 | 1.000 | 1.000 | 14.1.2, 14.3.2 |  |
| 1.4301 | EN normal | PB 130x97.5x13 | class 1 | 41.39 | 0.455 | 1.000 | 1.198 | 8.2.3(1), Formula (8.7) |  |
| 1.4301 | CSM best-of | PB 110x82.5x13 | lambda 0.093 | 34.20 | 0.385 | 0.991 | 0.990 | B.6.2, Formula (B.16) |  |
| 1.4301 | CSM pure | PB 110x82.5x13 | lambda 0.093 | 34.20 | 0.385 | 0.991 | 0.990 | B.6.2, Formula (B.16) |  |
| 1.4404 | EN normal | PB 130x97.5x13 | class 1 | 41.91 | 0.455 | 1.000 | 1.213 | 8.2.3(1), Formula (8.7) |  |
| 1.4404 | CSM best-of | PB 110x82.5x13 | lambda 0.093 | 34.63 | 0.385 | 0.991 | 1.002 | B.6.2, Formula (B.16) |  |
| 1.4404 | CSM pure | PB 110x82.5x13 | lambda 0.093 | 34.63 | 0.385 | 0.991 | 1.002 | B.6.2, Formula (B.16) |  |
| 1.4162 | EN normal | PB 110x110x6 | class 1 | 19.22 | 0.440 | 0.979 | 0.556 | 8.2.3(1), Formula (8.7) |  |
| 1.4162 | CSM best-of | PB 110x55x7 | lambda 0.317 | 16.28 | 0.330 | 0.911 | 0.471 | B.6.2, Formula (B.16) |  |
| 1.4162 | CSM pure | PB 110x55x7 | lambda 0.317 | 16.28 | 0.330 | 0.911 | 0.471 | B.6.2, Formula (B.16) |  |
| 1.4462 | EN normal | PB 110x110x6 | class 1 | 19.47 | 0.440 | 0.979 | 0.564 | 8.2.3(1), Formula (8.7) |  |
| 1.4462 | CSM best-of | PB 110x55x7 | lambda 0.317 | 16.49 | 0.330 | 0.911 | 0.477 | B.6.2, Formula (B.16) |  |
| 1.4462 | CSM pure | PB 110x55x7 | lambda 0.317 | 16.49 | 0.330 | 0.911 | 0.477 | B.6.2, Formula (B.16) |  |

### 1500 kN

Catalogue

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | ISHB 250 | class 3 | 54.70 | 1.482 | 0.947 | 1.000 | 14.1.2, 14.3.2 |  |
| 1.4301 | EN normal | ISHB 300 | class 2 | 63.40 | 1.581 | 0.979 | 1.159 | 8.2.3(1), Formula (8.7) |  |
| 1.4301 | CSM best-of | ISMB 400 | lambda 0.651 | 61.99 | 1.342 | 0.999 | 1.133 | B.6.2, Formula (B.16) |  |
| 1.4301 | CSM pure | ISMB 400 | lambda 0.651 | 61.99 | 1.342 | 0.999 | 1.133 | B.6.2, Formula (B.16) |  |
| 1.4404 | EN normal | ISHB 300 | class 2 | 64.20 | 1.581 | 0.979 | 1.174 | 8.2.3(1), Formula (8.7) |  |
| 1.4404 | CSM best-of | ISMB 400 | lambda 0.651 | 62.78 | 1.342 | 0.999 | 1.148 | B.6.2, Formula (B.16) |  |
| 1.4404 | CSM pure | ISMB 400 | lambda 0.651 | 62.78 | 1.342 | 0.999 | 1.148 | B.6.2, Formula (B.16) |  |
| 1.4162 | EN normal | ISHB 150 | class 2 | 30.02 | 0.883 | 0.941 | 0.549 | 8.2.3(1), Formula (8.7) |  |
| 1.4162 | CSM best-of | ISWB 200 | lambda 0.671 | 28.25 | 0.948 | 0.998 | 0.516 | B.6.2, Formula (B.16) |  |
| 1.4162 | CSM pure | ISWB 200 | lambda 0.671 | 28.25 | 0.948 | 0.998 | 0.516 | B.6.2, Formula (B.16) |  |
| 1.4462 | EN normal | ISHB 150 | class 2 | 30.41 | 0.883 | 0.941 | 0.556 | 8.2.3(1), Formula (8.7) |  |
| 1.4462 | CSM best-of | ISWB 200 | lambda 0.671 | 28.62 | 0.948 | 0.998 | 0.523 | B.6.2, Formula (B.16) |  |
| 1.4462 | CSM pure | ISWB 200 | lambda 0.671 | 28.62 | 0.948 | 0.998 | 0.523 | B.6.2, Formula (B.16) |  |

Plate box

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | PB 140x140x13 | class 1 | 51.84 | 0.560 | 0.999 | 1.000 | 14.1.2, 14.3.2 |  |
| 1.4301 | EN normal | PB 290x217.5x8 | class 1 | 62.13 | 1.015 | 0.999 | 1.198 | 8.2.3(1), Formula (8.7) |  |
| 1.4301 | CSM best-of | PB 180x135x11 | lambda 0.228 | 50.92 | 0.630 | 0.998 | 0.982 | B.6.2, Formula (B.16) |  |
| 1.4301 | CSM pure | PB 180x135x11 | lambda 0.228 | 50.92 | 0.630 | 0.998 | 0.982 | B.6.2, Formula (B.16) |  |
| 1.4404 | EN normal | PB 290x217.5x8 | class 1 | 62.91 | 1.015 | 0.999 | 1.214 | 8.2.3(1), Formula (8.7) |  |
| 1.4404 | CSM best-of | PB 180x135x11 | lambda 0.228 | 51.57 | 0.630 | 0.998 | 0.995 | B.6.2, Formula (B.16) |  |
| 1.4404 | CSM pure | PB 180x135x11 | lambda 0.228 | 51.57 | 0.630 | 0.998 | 0.995 | B.6.2, Formula (B.16) |  |
| 1.4162 | EN normal | PB 160x160x6 | class 1 | 28.46 | 0.640 | 0.992 | 0.549 | 8.2.3(1), Formula (8.7) |  |
| 1.4162 | CSM best-of | PB 110x55x10 | lambda 0.200 | 22.33 | 0.330 | 0.996 | 0.431 | B.6.2, Formula (B.16) |  |
| 1.4162 | CSM pure | PB 110x55x10 | lambda 0.200 | 22.33 | 0.330 | 0.996 | 0.431 | B.6.2, Formula (B.16) |  |
| 1.4462 | EN normal | PB 160x160x6 | class 1 | 28.83 | 0.640 | 0.992 | 0.556 | 8.2.3(1), Formula (8.7) |  |
| 1.4462 | CSM best-of | PB 110x55x10 | lambda 0.200 | 22.62 | 0.330 | 0.996 | 0.436 | B.6.2, Formula (B.16) |  |
| 1.4462 | CSM pure | PB 110x55x10 | lambda 0.200 | 22.62 | 0.330 | 0.996 | 0.436 | B.6.2, Formula (B.16) |  |

### 2000 kN

Catalogue

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | ISHB 350 | class 3 | 72.40 | 1.680 | 0.954 | 1.000 | 14.1.2, 14.3.2 |  |
| 1.4301 | EN normal | ISMB 500 | class 4 | 87.45 | 1.700 | 0.979 | 1.208 | 8.2.3(1), Formula (8.7) |  |
| 1.4301 | CSM best-of | ISHB 400 | lambda 0.557 | 82.72 | 1.779 | 0.985 | 1.143 | B.6.2, Formula (B.16) |  |
| 1.4301 | CSM pure | ISHB 400 | lambda 0.557 | 82.72 | 1.779 | 0.985 | 1.143 | B.6.2, Formula (B.16) |  |
| 1.4404 | EN normal | ISMB 500 | class 4 | 88.56 | 1.700 | 0.979 | 1.223 | 8.2.3(1), Formula (8.7) |  |
| 1.4404 | CSM best-of | ISHB 400 | lambda 0.557 | 83.77 | 1.779 | 0.985 | 1.157 | B.6.2, Formula (B.16) |  |
| 1.4404 | CSM pure | ISHB 400 | lambda 0.557 | 83.77 | 1.779 | 0.985 | 1.157 | B.6.2, Formula (B.16) |  |
| 1.4162 | EN normal | ISHB 200 | class 3 | 39.24 | 1.184 | 0.960 | 0.542 | 8.2.3(1), Formula (8.7) |  |
| 1.4162 | CSM best-of | ISHB 200 | class 3 | 39.24 | 1.184 | 0.960 | 0.542 | 8.2.3(1), Formula (8.7) | CSM 1.003 above normal method 0.960 |
| 1.4162 | CSM pure | 180 x 180 x 8 | lambda 0.486 | 41.69 | 0.693 | 0.861 | 0.576 | B.6.2, Formula (B.16) |  |
| 1.4462 | EN normal | ISHB 200 | class 3 | 39.74 | 1.184 | 0.960 | 0.549 | 8.2.3(1), Formula (8.7) |  |
| 1.4462 | CSM best-of | ISHB 200 | class 3 | 39.74 | 1.184 | 0.960 | 0.549 | 8.2.3(1), Formula (8.7) | CSM 1.003 above normal method 0.960 |
| 1.4462 | CSM pure | 180 x 180 x 8 | lambda 0.486 | 42.23 | 0.693 | 0.861 | 0.583 | B.6.2, Formula (B.16) |  |

Plate box

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | PB 290x217.5x9 | class 2 | 69.17 | 1.015 | 0.999 | 1.000 | 14.1.2, 14.3.2 |  |
| 1.4301 | EN normal | PB 230x172.5x14 | class 1 | 82.84 | 0.805 | 0.999 | 1.198 | 8.2.3(1), Formula (8.7) |  |
| 1.4301 | CSM best-of | PB 170x85x20 | lambda 0.094 | 67.94 | 0.510 | 0.998 | 0.982 | B.6.2, Formula (B.16) |  |
| 1.4301 | CSM pure | PB 170x85x20 | lambda 0.094 | 67.94 | 0.510 | 0.998 | 0.982 | B.6.2, Formula (B.16) |  |
| 1.4404 | EN normal | PB 230x172.5x14 | class 1 | 83.89 | 0.805 | 0.999 | 1.213 | 8.2.3(1), Formula (8.7) |  |
| 1.4404 | CSM best-of | PB 170x85x20 | lambda 0.094 | 68.80 | 0.510 | 0.998 | 0.995 | B.6.2, Formula (B.16) |  |
| 1.4404 | CSM pure | PB 170x85x20 | lambda 0.094 | 68.80 | 0.510 | 0.998 | 0.995 | B.6.2, Formula (B.16) |  |
| 1.4162 | EN normal | PB 140x105x11 | class 1 | 37.78 | 0.490 | 0.997 | 0.546 | 8.2.3(1), Formula (8.7) |  |
| 1.4162 | CSM best-of | PB 100x75x13 | lambda 0.117 | 29.83 | 0.350 | 0.994 | 0.431 | B.6.2, Formula (B.16) |  |
| 1.4162 | CSM pure | PB 100x75x13 | lambda 0.117 | 29.83 | 0.350 | 0.994 | 0.431 | B.6.2, Formula (B.16) |  |
| 1.4462 | EN normal | PB 140x105x11 | class 1 | 38.27 | 0.490 | 0.997 | 0.553 | 8.2.3(1), Formula (8.7) |  |
| 1.4462 | CSM best-of | PB 100x75x13 | lambda 0.117 | 30.22 | 0.350 | 0.994 | 0.437 | B.6.2, Formula (B.16) |  |
| 1.4462 | CSM pure | PB 100x75x13 | lambda 0.117 | 30.22 | 0.350 | 0.994 | 0.437 | B.6.2, Formula (B.16) |  |

## Case B: major-axis bending

### 25 kN m

Catalogue

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | ISJB 225 | class 1 | 12.80 | 0.763 | 0.841 | 1.000 | 16.3.1.1, 16.3.1.2 c), Table 17 |  |
| 1.4301 | EN normal | ISLB 175 | class 1 | 16.81 | 0.700 | 0.952 | 1.313 | 8.2.4(1), Formula (8.8) |  |
| 1.4301 | CSM best-of | ISJB 225 | lambda 0.381 | 12.88 | 0.763 | 0.912 | 1.006 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4301 | CSM pure | ISJB 225 | lambda 0.381 | 12.88 | 0.763 | 0.912 | 1.006 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4404 | EN normal | ISLB 175 | class 1 | 17.02 | 0.700 | 0.952 | 1.330 | 8.2.4(1), Formula (8.8) |  |
| 1.4404 | CSM best-of | ISJB 225 | lambda 0.381 | 13.04 | 0.763 | 0.912 | 1.019 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4404 | CSM pure | ISJB 225 | lambda 0.381 | 13.04 | 0.763 | 0.912 | 1.019 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4162 | EN normal | ISJB 175 | class 1 | 7.95 | 0.544 | 0.974 | 0.621 | 8.2.4(1), Formula (8.8) |  |
| 1.4162 | CSM best-of | ISJB 175 | lambda 0.496 | 7.95 | 0.544 | 0.949 | 0.621 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4162 | CSM pure | ISJB 175 | lambda 0.496 | 7.95 | 0.544 | 0.949 | 0.621 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4462 | EN normal | ISJB 175 | class 1 | 8.05 | 0.544 | 0.974 | 0.629 | 8.2.4(1), Formula (8.8) |  |
| 1.4462 | CSM best-of | ISJB 175 | lambda 0.496 | 8.05 | 0.544 | 0.949 | 0.629 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4462 | CSM pure | ISJB 175 | lambda 0.496 | 8.05 | 0.544 | 0.949 | 0.629 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |

Plate box

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | PB 200x100x3 | class 2 | 13.85 | 0.600 | 0.968 | 1.000 | 16.3.1.1, 16.3.1.2 d), Table 17 iii |  |
| 1.4301 | EN normal | PB 220x110x3 | class 1 | 15.36 | 0.660 | 0.933 | 1.109 | 8.2.4(1), Formula (8.8) |  |
| 1.4301 | CSM best-of | PB 220x110x3 | class 1 | 15.36 | 0.660 | 0.933 | 1.109 | 8.2.4(1), Formula (8.8) | CSM 0.974 above normal method 0.933 |
| 1.4301 | CSM pure | PB 220x110x3 | lambda 0.574 | 15.36 | 0.660 | 0.974 | 1.109 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4404 | EN normal | PB 220x110x3 | class 1 | 15.55 | 0.660 | 0.933 | 1.123 | 8.2.4(1), Formula (8.8) |  |
| 1.4404 | CSM best-of | PB 220x110x3 | class 1 | 15.55 | 0.660 | 0.933 | 1.123 | 8.2.4(1), Formula (8.8) | CSM 0.974 above normal method 0.933 |
| 1.4404 | CSM pure | PB 220x110x3 | lambda 0.574 | 15.55 | 0.660 | 0.974 | 1.123 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4162 | EN normal | PB 150x75x3 | class 1 | 10.12 | 0.450 | 0.952 | 0.731 | 8.2.4(1), Formula (8.8) |  |
| 1.4162 | CSM best-of | PB 150x75x3 | class 1 | 10.12 | 0.450 | 0.952 | 0.731 | 8.2.4(1), Formula (8.8) | CSM 0.971 above normal method 0.952 |
| 1.4162 | CSM pure | PB 150x75x3 | lambda 0.549 | 10.12 | 0.450 | 0.971 | 0.731 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4462 | EN normal | PB 150x75x3 | class 1 | 10.25 | 0.450 | 0.952 | 0.740 | 8.2.4(1), Formula (8.8) |  |
| 1.4462 | CSM best-of | PB 150x75x3 | class 1 | 10.25 | 0.450 | 0.952 | 0.740 | 8.2.4(1), Formula (8.8) | CSM 0.971 above normal method 0.952 |
| 1.4462 | CSM pure | PB 150x75x3 | lambda 0.549 | 10.25 | 0.450 | 0.971 | 0.740 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |

### 50 kN m

Catalogue

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | ISLB 225 | class 1 | 23.50 | 0.838 | 0.884 | 1.000 | 16.3.1.1, 16.3.1.2 c), Table 17 |  |
| 1.4301 | EN normal | ISLB 250 | class 1 | 28.08 | 0.988 | 0.791 | 1.195 | 8.2.4(1), Formula (8.8) |  |
| 1.4301 | CSM best-of | ISLB 225 | lambda 0.221 | 23.65 | 0.838 | 0.879 | 1.006 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4301 | CSM pure | ISLB 225 | lambda 0.221 | 23.65 | 0.838 | 0.879 | 1.006 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4404 | EN normal | ISLB 250 | class 1 | 28.43 | 0.988 | 0.791 | 1.210 | 8.2.4(1), Formula (8.8) |  |
| 1.4404 | CSM best-of | ISLB 225 | lambda 0.221 | 23.95 | 0.838 | 0.879 | 1.019 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4404 | CSM pure | ISLB 225 | lambda 0.221 | 23.95 | 0.838 | 0.879 | 1.019 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4162 | EN normal | ISJB 225 | class 2 | 12.55 | 0.763 | 0.935 | 0.534 | 8.2.4(1), Formula (8.8) |  |
| 1.4162 | CSM best-of | ISJB 225 | class 2 | 12.55 | 0.763 | 0.935 | 0.534 | 8.2.4(1), Formula (8.8) | CSM 0.941 above normal method 0.935 |
| 1.4162 | CSM pure | ISJB 225 | lambda 0.557 | 12.55 | 0.763 | 0.941 | 0.534 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4462 | EN normal | ISJB 225 | class 2 | 12.72 | 0.763 | 0.935 | 0.541 | 8.2.4(1), Formula (8.8) |  |
| 1.4462 | CSM best-of | ISJB 225 | class 2 | 12.72 | 0.763 | 0.935 | 0.541 | 8.2.4(1), Formula (8.8) | CSM 0.941 above normal method 0.935 |
| 1.4462 | CSM pure | ISJB 225 | lambda 0.557 | 12.72 | 0.763 | 0.941 | 0.541 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |

Plate box

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | PB 250x125x4 | class 2 | 23.05 | 0.750 | 0.932 | 1.000 | 16.3.1.1, 16.3.1.2 d), Table 17 iii |  |
| 1.4301 | EN normal | PB 270x135x4 | class 1 | 25.09 | 0.810 | 0.932 | 1.089 | 8.2.4(1), Formula (8.8) |  |
| 1.4301 | CSM best-of | PB 270x135x4 | class 1 | 25.09 | 0.810 | 0.932 | 1.089 | 8.2.4(1), Formula (8.8) | CSM 0.939 above normal method 0.932 |
| 1.4301 | CSM pure | PB 270x135x4 | lambda 0.524 | 25.09 | 0.810 | 0.939 | 1.089 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4404 | EN normal | PB 270x135x4 | class 1 | 25.41 | 0.810 | 0.932 | 1.102 | 8.2.4(1), Formula (8.8) |  |
| 1.4404 | CSM best-of | PB 270x135x4 | class 1 | 25.41 | 0.810 | 0.932 | 1.102 | 8.2.4(1), Formula (8.8) | CSM 0.939 above normal method 0.932 |
| 1.4404 | CSM pure | PB 270x135x4 | lambda 0.524 | 25.41 | 0.810 | 0.939 | 1.102 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4162 | EN normal | PB 180x90x4 | class 1 | 16.14 | 0.540 | 0.998 | 0.700 | 8.2.4(1), Formula (8.8) |  |
| 1.4162 | CSM best-of | PB 180x90x4 | lambda 0.486 | 16.14 | 0.540 | 0.974 | 0.700 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4162 | CSM pure | PB 180x90x4 | lambda 0.486 | 16.14 | 0.540 | 0.974 | 0.700 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4462 | EN normal | PB 180x90x4 | class 1 | 16.35 | 0.540 | 0.998 | 0.709 | 8.2.4(1), Formula (8.8) |  |
| 1.4462 | CSM best-of | PB 180x90x4 | lambda 0.486 | 16.35 | 0.540 | 0.974 | 0.709 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4462 | CSM pure | PB 180x90x4 | lambda 0.486 | 16.35 | 0.540 | 0.974 | 0.709 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |

### 100 kN m

Catalogue

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | ISMB 250 | class 1 | 37.30 | 0.986 | 0.960 | 1.000 | 16.3.1.1, 16.3.1.2 c), Table 17 |  |
| 1.4301 | EN normal | ISLB 300 | class 1 | 37.94 | 1.187 | 0.966 | 1.017 | 8.2.4(1), Formula (8.8) |  |
| 1.4301 | CSM best-of | ISMB 250 | lambda 0.201 | 37.54 | 0.986 | 0.954 | 1.006 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4301 | CSM pure | ISMB 250 | lambda 0.201 | 37.54 | 0.986 | 0.954 | 1.006 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4404 | EN normal | ISLB 300 | class 1 | 38.42 | 1.187 | 0.966 | 1.030 | 8.2.4(1), Formula (8.8) |  |
| 1.4404 | CSM best-of | ISMB 250 | lambda 0.201 | 38.01 | 0.986 | 0.954 | 1.019 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4404 | CSM pure | ISMB 250 | lambda 0.201 | 38.01 | 0.986 | 0.954 | 1.019 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4162 | EN normal | ISLB 225 | class 1 | 23.05 | 0.838 | 0.983 | 0.618 | 8.2.4(1), Formula (8.8) |  |
| 1.4162 | CSM best-of | ISLB 225 | lambda 0.323 | 23.05 | 0.838 | 0.792 | 0.618 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4162 | CSM pure | ISLB 225 | lambda 0.323 | 23.05 | 0.838 | 0.792 | 0.618 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4462 | EN normal | ISLB 225 | class 1 | 23.35 | 0.838 | 0.983 | 0.626 | 8.2.4(1), Formula (8.8) |  |
| 1.4462 | CSM best-of | ISLB 225 | lambda 0.323 | 23.35 | 0.838 | 0.792 | 0.626 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4462 | CSM pure | ISLB 225 | lambda 0.323 | 23.35 | 0.838 | 0.792 | 0.626 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |

Plate box

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | PB 310x155x5 | class 2 | 35.72 | 0.930 | 0.971 | 1.000 | 16.3.1.1, 16.3.1.2 d), Table 17 iii |  |
| 1.4301 | EN normal | PB 330x165x5 | class 1 | 38.31 | 0.990 | 0.999 | 1.073 | 8.2.4(1), Formula (8.8) |  |
| 1.4301 | CSM best-of | PB 330x165x5 | lambda 0.511 | 38.31 | 0.990 | 0.999 | 1.073 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4301 | CSM pure | PB 330x165x5 | lambda 0.511 | 38.31 | 0.990 | 0.999 | 1.073 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4404 | EN normal | PB 330x165x5 | class 1 | 38.80 | 0.990 | 0.999 | 1.086 | 8.2.4(1), Formula (8.8) |  |
| 1.4404 | CSM best-of | PB 330x165x5 | lambda 0.511 | 38.80 | 0.990 | 0.999 | 1.086 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4404 | CSM pure | PB 330x165x5 | lambda 0.511 | 38.80 | 0.990 | 0.999 | 1.086 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4162 | EN normal | PB 230x115x5 | class 1 | 25.80 | 0.690 | 0.976 | 0.722 | 8.2.4(1), Formula (8.8) |  |
| 1.4162 | CSM best-of | PB 230x115x5 | lambda 0.499 | 25.80 | 0.690 | 0.961 | 0.722 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4162 | CSM pure | PB 230x115x5 | lambda 0.499 | 25.80 | 0.690 | 0.961 | 0.722 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4462 | EN normal | PB 230x115x5 | class 1 | 26.13 | 0.690 | 0.976 | 0.732 | 8.2.4(1), Formula (8.8) |  |
| 1.4462 | CSM best-of | PB 230x115x5 | lambda 0.499 | 26.13 | 0.690 | 0.961 | 0.732 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4462 | CSM pure | PB 230x115x5 | lambda 0.499 | 26.13 | 0.690 | 0.961 | 0.732 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |

### 200 kN m

Catalogue

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | ISWB 350 | class 2 | 56.90 | 1.484 | 0.892 | 1.000 | 16.3.1.1, 16.3.1.2 c), Table 17 |  |
| 1.4301 | EN normal | ISLB 400 | class 1 | 57.26 | 1.444 | 0.970 | 1.006 | 8.2.4(1), Formula (8.8) |  |
| 1.4301 | CSM best-of | ISMB 350 | lambda 0.253 | 52.73 | 1.244 | 0.999 | 0.927 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4301 | CSM pure | ISMB 350 | lambda 0.253 | 52.73 | 1.244 | 0.999 | 0.927 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4404 | EN normal | ISLB 400 | class 1 | 57.99 | 1.444 | 0.970 | 1.019 | 8.2.4(1), Formula (8.8) |  |
| 1.4404 | CSM best-of | ISMB 350 | lambda 0.253 | 53.40 | 1.244 | 0.999 | 0.939 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4404 | CSM pure | ISMB 350 | lambda 0.253 | 53.40 | 1.244 | 0.999 | 0.939 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4162 | EN normal | ISLB 300 | class 1 | 36.98 | 1.187 | 0.902 | 0.650 | 8.2.4(1), Formula (8.8) |  |
| 1.4162 | CSM best-of | ISMB 250 | lambda 0.294 | 36.59 | 0.986 | 0.859 | 0.643 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4162 | CSM pure | ISMB 250 | lambda 0.294 | 36.59 | 0.986 | 0.859 | 0.643 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4462 | EN normal | ISLB 300 | class 1 | 37.46 | 1.187 | 0.902 | 0.658 | 8.2.4(1), Formula (8.8) |  |
| 1.4462 | CSM best-of | ISMB 250 | lambda 0.294 | 37.06 | 0.986 | 0.859 | 0.651 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4462 | CSM pure | ISMB 250 | lambda 0.294 | 37.06 | 0.986 | 0.859 | 0.651 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |

Plate box

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | PB 400x200x6 | class 2 | 55.39 | 1.200 | 0.968 | 1.000 | 16.3.1.1, 16.3.1.2 d), Table 17 iii |  |
| 1.4301 | EN normal | PB 430x215x6 | class 1 | 60.01 | 1.290 | 0.978 | 1.083 | 8.2.4(1), Formula (8.8) |  |
| 1.4301 | CSM best-of | PB 430x215x6 | class 1 | 60.01 | 1.290 | 0.978 | 1.083 | 8.2.4(1), Formula (8.8) | CSM 1.009 above normal method 0.978 |
| 1.4301 | CSM pure | PB 440x220x6 | lambda 0.574 | 61.43 | 1.320 | 0.974 | 1.109 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4404 | EN normal | PB 430x215x6 | class 1 | 60.77 | 1.290 | 0.978 | 1.097 | 8.2.4(1), Formula (8.8) |  |
| 1.4404 | CSM best-of | PB 430x215x6 | class 1 | 60.77 | 1.290 | 0.978 | 1.097 | 8.2.4(1), Formula (8.8) | CSM 1.009 above normal method 0.978 |
| 1.4404 | CSM pure | PB 440x220x6 | lambda 0.574 | 62.21 | 1.320 | 0.974 | 1.123 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4162 | EN normal | PB 300x150x6 | class 1 | 40.47 | 0.900 | 0.952 | 0.731 | 8.2.4(1), Formula (8.8) |  |
| 1.4162 | CSM best-of | PB 300x150x6 | class 1 | 40.47 | 0.900 | 0.952 | 0.731 | 8.2.4(1), Formula (8.8) | CSM 0.971 above normal method 0.952 |
| 1.4162 | CSM pure | PB 300x150x6 | lambda 0.549 | 40.47 | 0.900 | 0.971 | 0.731 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4462 | EN normal | PB 300x150x6 | class 1 | 41.00 | 0.900 | 0.952 | 0.740 | 8.2.4(1), Formula (8.8) |  |
| 1.4462 | CSM best-of | PB 300x150x6 | class 1 | 41.00 | 0.900 | 0.952 | 0.740 | 8.2.4(1), Formula (8.8) | CSM 0.971 above normal method 0.952 |
| 1.4462 | CSM pure | PB 300x150x6 | lambda 0.549 | 41.00 | 0.900 | 0.971 | 0.740 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |

### 300 kN m

Catalogue

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | ISLB 450 | class 1 | 65.30 | 1.563 | 0.957 | 1.000 | 16.3.1.1, 16.3.1.2 c), Table 17 |  |
| 1.4301 | EN normal | ISLB 500 | class 1 | 75.48 | 1.702 | 0.900 | 1.156 | 8.2.4(1), Formula (8.8) |  |
| 1.4301 | CSM best-of | ISLB 450 | lambda 0.317 | 65.72 | 1.563 | 0.953 | 1.006 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4301 | CSM pure | ISLB 450 | lambda 0.317 | 65.72 | 1.563 | 0.953 | 1.006 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4404 | EN normal | ISLB 500 | class 1 | 76.43 | 1.702 | 0.900 | 1.171 | 8.2.4(1), Formula (8.8) |  |
| 1.4404 | CSM best-of | ISLB 450 | lambda 0.317 | 66.55 | 1.563 | 0.953 | 1.019 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4404 | CSM pure | ISLB 450 | lambda 0.317 | 66.55 | 1.563 | 0.953 | 1.019 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4162 | EN normal | ISLB 350 | class 1 | 48.55 | 1.345 | 0.878 | 0.744 | 8.2.4(1), Formula (8.8) |  |
| 1.4162 | CSM best-of | ISMB 300 | lambda 0.336 | 43.35 | 1.145 | 0.937 | 0.664 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4162 | CSM pure | ISMB 300 | lambda 0.336 | 43.35 | 1.145 | 0.937 | 0.664 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4462 | EN normal | ISLB 350 | class 1 | 49.19 | 1.345 | 0.878 | 0.753 | 8.2.4(1), Formula (8.8) |  |
| 1.4462 | CSM best-of | ISMB 300 | lambda 0.336 | 43.92 | 1.145 | 0.937 | 0.673 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4462 | CSM pure | ISMB 300 | lambda 0.336 | 43.92 | 1.145 | 0.937 | 0.673 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |

Plate box

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | PB 450x225x7 | class 2 | 72.64 | 1.350 | 0.985 | 1.000 | 16.3.1.1, 16.3.1.2 d), Table 17 iii |  |
| 1.4301 | EN normal | PB 490x245x7 | class 1 | 79.74 | 1.470 | 0.969 | 1.098 | 8.2.4(1), Formula (8.8) |  |
| 1.4301 | CSM best-of | PB 490x245x7 | class 1 | 79.74 | 1.470 | 0.969 | 1.098 | 8.2.4(1), Formula (8.8) | CSM 0.990 above normal method 0.969 |
| 1.4301 | CSM pure | PB 490x245x7 | lambda 0.545 | 79.74 | 1.470 | 0.990 | 1.098 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4404 | EN normal | PB 490x245x7 | class 1 | 80.75 | 1.470 | 0.969 | 1.112 | 8.2.4(1), Formula (8.8) |  |
| 1.4404 | CSM best-of | PB 490x245x7 | class 1 | 80.75 | 1.470 | 0.969 | 1.112 | 8.2.4(1), Formula (8.8) | CSM 0.990 above normal method 0.969 |
| 1.4404 | CSM pure | PB 490x245x7 | lambda 0.545 | 80.75 | 1.470 | 0.990 | 1.112 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4162 | EN normal | PB 340x170x7 | class 1 | 53.47 | 1.020 | 0.955 | 0.736 | 8.2.4(1), Formula (8.8) |  |
| 1.4162 | CSM best-of | PB 300x150x8 | lambda 0.393 | 53.47 | 0.900 | 0.987 | 0.736 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4162 | CSM pure | PB 300x150x8 | lambda 0.393 | 53.47 | 0.900 | 0.987 | 0.736 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4462 | EN normal | PB 340x170x7 | class 1 | 54.16 | 1.020 | 0.955 | 0.746 | 8.2.4(1), Formula (8.8) |  |
| 1.4462 | CSM best-of | PB 300x150x8 | lambda 0.393 | 54.16 | 0.900 | 0.987 | 0.746 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |
| 1.4462 | CSM pure | PB 300x150x8 | lambda 0.393 | 54.16 | 0.900 | 0.987 | 0.746 | B.6.3.2, Formula (B.20), alpha = 2 (Table B.2) |  |

## Case C: axial tension

Case C (identical to A at cross-section level): kept for completeness.

### 200 kN

Catalogue

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | 75.0 x 75.0 x 3.2 |  | 7.01 | 0.289 | 0.985 | 1.000 | 13.2 |  |
| 1.4301 | EN normal | 75.0 x 75.0 x 4.0 |  | 8.64 | 0.286 | 0.957 | 1.233 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4301 | CSM best-of | 75.0 x 75.0 x 3.2 | lambda 0.348 | 7.05 | 0.289 | 0.961 | 1.006 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4301 | CSM pure | 75.0 x 75.0 x 3.2 | lambda 0.348 | 7.05 | 0.289 | 0.961 | 1.006 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4404 | EN normal | 75.0 x 75.0 x 4.0 |  | 8.75 | 0.286 | 0.957 | 1.249 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4404 | CSM best-of | 75.0 x 75.0 x 3.2 | lambda 0.348 | 7.14 | 0.289 | 0.961 | 1.019 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4404 | CSM pure | 75.0 x 75.0 x 3.2 | lambda 0.348 | 7.14 | 0.289 | 0.961 | 1.019 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4162 | EN normal | 40.0 x 40.0 x 3.6 |  | 3.78 | 0.148 | 0.996 | 0.539 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4162 | CSM best-of | 38.0 x 38.0 x 2.9 | lambda 0.252 | 2.97 | 0.142 | 0.997 | 0.424 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4162 | CSM pure | 38.0 x 38.0 x 2.9 | lambda 0.252 | 2.97 | 0.142 | 0.997 | 0.424 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4462 | EN normal | 40.0 x 40.0 x 3.6 |  | 3.83 | 0.148 | 0.996 | 0.546 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4462 | CSM best-of | 38.0 x 38.0 x 2.9 | lambda 0.252 | 3.01 | 0.142 | 0.997 | 0.429 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4462 | CSM pure | 38.0 x 38.0 x 2.9 | lambda 0.252 | 3.01 | 0.142 | 0.997 | 0.429 | B.6.1, Formulas (B.12) to (B.14) |  |

Plate box

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | PB 110x55x3 |  | 7.49 | 0.330 | 0.922 | 1.000 | 13.2 |  |
| 1.4301 | EN normal | PB 110x82.5x3 |  | 8.84 | 0.385 | 0.936 | 1.180 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4301 | CSM best-of | PB 100x50x3 | lambda 0.517 | 6.83 | 0.300 | 0.993 | 0.911 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4301 | CSM pure | PB 100x50x3 | lambda 0.517 | 6.83 | 0.300 | 0.993 | 0.911 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4404 | EN normal | PB 110x82.5x3 |  | 8.95 | 0.385 | 0.936 | 1.195 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4404 | CSM best-of | PB 100x50x3 | lambda 0.517 | 6.91 | 0.300 | 0.993 | 0.923 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4404 | CSM pure | PB 100x50x3 | lambda 0.517 | 6.91 | 0.300 | 0.993 | 0.923 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4162 | EN normal | PB 100x50x3 |  | 6.65 | 0.300 | 0.566 | 0.888 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4162 | CSM best-of | PB 100x50x3 | lambda 0.757 | 6.65 | 0.300 | 0.446 | 0.888 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4162 | CSM pure | PB 100x50x3 | lambda 0.757 | 6.65 | 0.300 | 0.446 | 0.888 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4462 | EN normal | PB 100x50x3 |  | 6.74 | 0.300 | 0.566 | 0.900 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4462 | CSM best-of | PB 100x50x3 | lambda 0.757 | 6.74 | 0.300 | 0.446 | 0.900 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4462 | CSM pure | PB 100x50x3 | lambda 0.757 | 6.74 | 0.300 | 0.446 | 0.900 | B.6.1, Formulas (B.12) to (B.14) |  |

### 500 kN

Catalogue

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | 113.5 x 113.5 x 5.4 |  | 17.74 | 0.435 | 0.974 | 1.000 | 13.2 |  |
| 1.4301 | EN normal | 132.0 x 132.0 x 5.4 |  | 21.01 | 0.509 | 0.985 | 1.185 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4301 | CSM best-of | 100.0 x 100.0 x 6.0 | lambda 0.233 | 17.09 | 0.379 | 0.992 | 0.963 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4301 | CSM pure | 100.0 x 100.0 x 6.0 | lambda 0.233 | 17.09 | 0.379 | 0.992 | 0.963 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4404 | EN normal | 132.0 x 132.0 x 5.4 |  | 21.28 | 0.509 | 0.985 | 1.200 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4404 | CSM best-of | 100.0 x 100.0 x 6.0 | lambda 0.233 | 17.30 | 0.379 | 0.992 | 0.975 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4404 | CSM pure | 100.0 x 100.0 x 6.0 | lambda 0.233 | 17.30 | 0.379 | 0.992 | 0.975 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4162 | EN normal | 72.0 x 72.0 x 4.8 |  | 9.47 | 0.272 | 0.993 | 0.534 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4162 | CSM best-of | 63.5 x 63.5 x 4.5 | lambda 0.277 | 7.78 | 0.238 | 0.953 | 0.439 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4162 | CSM pure | 63.5 x 63.5 x 4.5 | lambda 0.277 | 7.78 | 0.238 | 0.953 | 0.439 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4462 | EN normal | 72.0 x 72.0 x 4.8 |  | 9.60 | 0.272 | 0.993 | 0.541 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4462 | CSM best-of | 63.5 x 63.5 x 4.5 | lambda 0.277 | 7.88 | 0.238 | 0.953 | 0.444 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4462 | CSM pure | 63.5 x 63.5 x 4.5 | lambda 0.277 | 7.88 | 0.238 | 0.953 | 0.444 | B.6.1, Formulas (B.12) to (B.14) |  |

Plate box

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | PB 250x125x3 |  | 17.38 | 0.750 | 0.994 | 1.000 | 13.2 |  |
| 1.4301 | EN normal | PB 120x60x8 |  | 20.73 | 0.360 | 0.998 | 1.193 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4301 | CSM best-of | PB 150x75x5 | lambda 0.460 | 16.98 | 0.450 | 0.998 | 0.977 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4301 | CSM pure | PB 150x75x5 | lambda 0.460 | 16.98 | 0.450 | 0.998 | 0.977 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4404 | EN normal | PB 120x60x8 |  | 20.99 | 0.360 | 0.998 | 1.208 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4404 | CSM best-of | PB 150x75x5 | lambda 0.460 | 17.20 | 0.450 | 0.998 | 0.990 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4404 | CSM pure | PB 150x75x5 | lambda 0.460 | 17.20 | 0.450 | 0.998 | 0.990 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4162 | EN normal | PB 120x90x3 |  | 9.43 | 0.420 | 0.999 | 0.542 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4162 | CSM best-of | PB 100x75x3 | lambda 0.757 | 7.81 | 0.350 | 0.949 | 0.449 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4162 | CSM pure | PB 100x75x3 | lambda 0.757 | 7.81 | 0.350 | 0.949 | 0.449 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4462 | EN normal | PB 120x90x3 |  | 9.55 | 0.420 | 0.999 | 0.549 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4462 | CSM best-of | PB 100x75x3 | lambda 0.757 | 7.91 | 0.350 | 0.949 | 0.455 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4462 | CSM pure | PB 100x75x3 | lambda 0.757 | 7.91 | 0.350 | 0.949 | 0.455 | B.6.1, Formulas (B.12) to (B.14) |  |

### 1000 kN

Catalogue

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | ISHB 150 |  | 34.60 | 0.876 | 0.998 | 1.000 | 13.2 |  |
| 1.4301 | EN normal | 180 x 180 x 8 |  | 42.77 | 0.693 | 0.968 | 1.236 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4301 | CSM best-of | ISWB 225 | lambda 0.498 | 34.12 | 1.037 | 0.992 | 0.986 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4301 | CSM pure | ISWB 225 | lambda 0.498 | 34.12 | 1.037 | 0.992 | 0.986 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4404 | EN normal | 180 x 180 x 8 |  | 43.31 | 0.693 | 0.968 | 1.252 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4404 | CSM best-of | ISWB 225 | lambda 0.498 | 34.55 | 1.037 | 0.992 | 0.999 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4404 | CSM pure | ISWB 225 | lambda 0.498 | 34.55 | 1.037 | 0.992 | 0.999 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4162 | EN normal | ISMB 175 |  | 18.93 | 0.699 | 0.993 | 0.547 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4162 | CSM best-of | 113.5 x 113.5 x 4.8 | lambda 0.515 | 15.62 | 0.438 | 0.949 | 0.451 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4162 | CSM pure | 113.5 x 113.5 x 4.8 | lambda 0.515 | 15.62 | 0.438 | 0.949 | 0.451 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4462 | EN normal | ISMB 175 |  | 19.18 | 0.699 | 0.993 | 0.554 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4462 | CSM best-of | 113.5 x 113.5 x 4.8 | lambda 0.515 | 15.82 | 0.438 | 0.949 | 0.457 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4462 | CSM pure | 113.5 x 113.5 x 4.8 | lambda 0.515 | 15.82 | 0.438 | 0.949 | 0.457 | B.6.1, Formulas (B.12) to (B.14) |  |

Plate box

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | PB 150x112.5x9 |  | 34.55 | 0.525 | 1.000 | 1.000 | 13.2 |  |
| 1.4301 | EN normal | PB 130x97.5x13 |  | 41.39 | 0.455 | 1.000 | 1.198 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4301 | CSM best-of | PB 220x220x5 | lambda 0.699 | 33.97 | 0.880 | 0.998 | 0.983 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4301 | CSM pure | PB 220x220x5 | lambda 0.699 | 33.97 | 0.880 | 0.998 | 0.983 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4404 | EN normal | PB 130x97.5x13 |  | 41.91 | 0.455 | 1.000 | 1.213 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4404 | CSM best-of | PB 220x220x5 | lambda 0.699 | 34.40 | 0.880 | 0.998 | 0.996 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4404 | CSM pure | PB 220x220x5 | lambda 0.699 | 34.40 | 0.880 | 0.998 | 0.996 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4162 | EN normal | PB 170x85x5 |  | 18.86 | 0.510 | 0.998 | 0.546 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4162 | CSM best-of | PB 100x75x6 | lambda 0.341 | 15.06 | 0.350 | 0.984 | 0.436 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4162 | CSM pure | PB 100x75x6 | lambda 0.341 | 15.06 | 0.350 | 0.984 | 0.436 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4462 | EN normal | PB 170x85x5 |  | 19.11 | 0.510 | 0.998 | 0.553 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4462 | CSM best-of | PB 100x75x6 | lambda 0.341 | 15.26 | 0.350 | 0.984 | 0.442 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4462 | CSM pure | PB 100x75x6 | lambda 0.341 | 15.26 | 0.350 | 0.984 | 0.442 | B.6.1, Formulas (B.12) to (B.14) |  |

### 1500 kN

Catalogue

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | ISMB 350 |  | 52.40 | 1.244 | 0.989 | 1.000 | 13.2 |  |
| 1.4301 | EN normal | ISHB 300 |  | 63.40 | 1.581 | 0.979 | 1.210 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4301 | CSM best-of | ISHB 250 | lambda 0.598 | 51.33 | 1.486 | 0.990 | 0.980 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4301 | CSM pure | ISHB 250 | lambda 0.598 | 51.33 | 1.486 | 0.990 | 0.980 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4404 | EN normal | ISHB 300 |  | 64.20 | 1.581 | 0.979 | 1.225 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4404 | CSM best-of | ISHB 250 | lambda 0.598 | 51.98 | 1.486 | 0.990 | 0.992 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4404 | CSM pure | ISHB 250 | lambda 0.598 | 51.98 | 1.486 | 0.990 | 0.992 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4162 | EN normal | ISWB 200 |  | 28.25 | 0.948 | 0.999 | 0.539 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4162 | CSM best-of | 132.0 x 132.0 x 6.0 | lambda 0.474 | 22.57 | 0.507 | 0.985 | 0.431 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4162 | CSM pure | 132.0 x 132.0 x 6.0 | lambda 0.474 | 22.57 | 0.507 | 0.985 | 0.431 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4462 | EN normal | ISWB 200 |  | 28.62 | 0.948 | 0.999 | 0.546 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4462 | CSM best-of | 132.0 x 132.0 x 6.0 | lambda 0.474 | 22.86 | 0.507 | 0.985 | 0.436 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4462 | CSM pure | 132.0 x 132.0 x 6.0 | lambda 0.474 | 22.86 | 0.507 | 0.985 | 0.436 | B.6.1, Formulas (B.12) to (B.14) |  |

Plate box

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | PB 140x140x13 |  | 51.84 | 0.560 | 0.999 | 1.000 | 13.2 |  |
| 1.4301 | EN normal | PB 290x217.5x8 |  | 62.13 | 1.015 | 0.999 | 1.198 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4301 | CSM best-of | PB 180x135x11 | lambda 0.228 | 50.92 | 0.630 | 0.998 | 0.982 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4301 | CSM pure | PB 180x135x11 | lambda 0.228 | 50.92 | 0.630 | 0.998 | 0.982 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4404 | EN normal | PB 290x217.5x8 |  | 62.91 | 1.015 | 0.999 | 1.214 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4404 | CSM best-of | PB 180x135x11 | lambda 0.228 | 51.57 | 0.630 | 0.998 | 0.995 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4404 | CSM pure | PB 180x135x11 | lambda 0.228 | 51.57 | 0.630 | 0.998 | 0.995 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4162 | EN normal | PB 310x310x3 |  | 28.37 | 1.240 | 0.995 | 0.547 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4162 | CSM best-of | PB 110x55x10 | lambda 0.200 | 22.33 | 0.330 | 0.996 | 0.431 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4162 | CSM pure | PB 110x55x10 | lambda 0.200 | 22.33 | 0.330 | 0.996 | 0.431 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4462 | EN normal | PB 310x310x3 |  | 28.73 | 1.240 | 0.995 | 0.554 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4462 | CSM best-of | PB 110x55x10 | lambda 0.200 | 22.62 | 0.330 | 0.996 | 0.436 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4462 | CSM pure | PB 110x55x10 | lambda 0.200 | 22.62 | 0.330 | 0.996 | 0.436 | B.6.1, Formulas (B.12) to (B.14) |  |

### 2000 kN

Catalogue

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | ISHB 350 |  | 72.40 | 1.680 | 0.954 | 1.000 | 13.2 |  |
| 1.4301 | EN normal | ISLB 550 |  | 86.85 | 1.840 | 0.953 | 1.200 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4301 | CSM best-of | ISHB 350 | lambda 0.622 | 67.83 | 1.683 | 0.999 | 0.937 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4301 | CSM pure | ISHB 350 | lambda 0.622 | 67.83 | 1.683 | 0.999 | 0.937 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4404 | EN normal | ISLB 550 |  | 87.95 | 1.840 | 0.953 | 1.215 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4404 | CSM best-of | ISHB 350 | lambda 0.622 | 68.69 | 1.683 | 0.999 | 0.949 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4404 | CSM pure | ISHB 350 | lambda 0.622 | 68.69 | 1.683 | 0.999 | 0.949 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4162 | EN normal | ISHB 200 |  | 39.24 | 1.184 | 0.960 | 0.542 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4162 | CSM best-of | ISHB 150 | lambda 0.531 | 30.02 | 0.883 | 0.988 | 0.415 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4162 | CSM pure | ISHB 150 | lambda 0.531 | 30.02 | 0.883 | 0.988 | 0.415 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4462 | EN normal | ISHB 200 |  | 39.74 | 1.184 | 0.960 | 0.549 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4462 | CSM best-of | ISHB 150 | lambda 0.531 | 30.41 | 0.883 | 0.988 | 0.420 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4462 | CSM pure | ISHB 150 | lambda 0.531 | 30.41 | 0.883 | 0.988 | 0.420 | B.6.1, Formulas (B.12) to (B.14) |  |

Plate box

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Utilisation | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | PB 290x217.5x9 |  | 69.17 | 1.015 | 0.999 | 1.000 | 13.2 |  |
| 1.4301 | EN normal | PB 230x172.5x14 |  | 82.84 | 0.805 | 0.999 | 1.198 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4301 | CSM best-of | PB 330x165x9 | lambda 0.574 | 67.83 | 0.990 | 0.999 | 0.981 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4301 | CSM pure | PB 330x165x9 | lambda 0.574 | 67.83 | 0.990 | 0.999 | 0.981 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4404 | EN normal | PB 230x172.5x14 |  | 83.89 | 0.805 | 0.999 | 1.213 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4404 | CSM best-of | PB 330x165x9 | lambda 0.574 | 68.69 | 0.990 | 0.999 | 0.993 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4404 | CSM pure | PB 330x165x9 | lambda 0.574 | 68.69 | 0.990 | 0.999 | 0.993 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4162 | EN normal | PB 210x210x6 |  | 37.70 | 0.840 | 0.999 | 0.545 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4162 | CSM best-of | PB 100x75x13 | lambda 0.117 | 29.83 | 0.350 | 0.994 | 0.431 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4162 | CSM pure | PB 100x75x13 | lambda 0.117 | 29.83 | 0.350 | 0.994 | 0.431 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4462 | EN normal | PB 210x210x6 |  | 38.19 | 0.840 | 0.999 | 0.552 | 8.2.1(1), form of Formula (8.7) |  |
| 1.4462 | CSM best-of | PB 100x75x13 | lambda 0.117 | 30.22 | 0.350 | 0.994 | 0.437 | B.6.1, Formulas (B.12) to (B.14) |  |
| 1.4462 | CSM pure | PB 100x75x13 | lambda 0.117 | 30.22 | 0.350 | 0.994 | 0.437 | B.6.1, Formulas (B.12) to (B.14) |  |

## Case D: compression with major-axis moment M_Ed = 0.1 m x N_Ed

### 200 kN

Catalogue

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Interaction ratio | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | ISLB 175 | class 2 | 16.70 | 0.700 | 0.982 | 1.000 | 16.3.1.1, 16.3.1.2 c), Table 17 |  |
| 1.4301 | EN normal | ISMB 175 | class 1 | 19.42 | 0.699 | 0.911 | 1.163 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4301 | CSM best-of | ISLB 175 | lambda 0.475 | 16.81 | 0.700 | 0.951 | 1.006 | B.6.4, Formula (B.25) |  |
| 1.4301 | CSM pure | ISLB 175 | lambda 0.475 | 16.81 | 0.700 | 0.951 | 1.006 | B.6.4, Formula (B.25) |  |
| 1.4404 | EN normal | ISMB 175 | class 1 | 19.67 | 0.699 | 0.911 | 1.178 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4404 | CSM best-of | ISLB 175 | lambda 0.475 | 17.02 | 0.700 | 0.951 | 1.019 | B.6.4, Formula (B.25) |  |
| 1.4404 | CSM pure | ISLB 175 | lambda 0.475 | 17.02 | 0.700 | 0.951 | 1.019 | B.6.4, Formula (B.25) |  |
| 1.4162 | EN normal | 127.0 x 50.0 x 4.6 | class 2 | 11.47 | 0.338 | 0.964 | 0.687 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4162 | CSM best-of | ISMB 100 | lambda 0.422 | 11.28 | 0.492 | 0.858 | 0.675 | B.6.4, Formula (B.25) |  |
| 1.4162 | CSM pure | ISMB 100 | lambda 0.422 | 11.28 | 0.492 | 0.858 | 0.675 | B.6.4, Formula (B.25) |  |
| 1.4462 | EN normal | 127.0 x 50.0 x 4.6 | class 2 | 11.62 | 0.338 | 0.964 | 0.696 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4462 | CSM best-of | ISMB 100 | lambda 0.422 | 11.43 | 0.492 | 0.858 | 0.684 | B.6.4, Formula (B.25) |  |
| 1.4462 | CSM pure | ISMB 100 | lambda 0.422 | 11.43 | 0.492 | 0.858 | 0.684 | B.6.4, Formula (B.25) |  |

Plate box

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Interaction ratio | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | PB 160x80x5 | class 2 | 18.05 | 0.480 | 0.935 | 1.000 | 16.3.1.1, 16.3.1.2 d), Table 17 iii |  |
| 1.4301 | EN normal | PB 160x160x4 | class 2 | 19.72 | 0.640 | 0.935 | 1.092 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4301 | CSM best-of | PB 170x85x5 | lambda 0.528 | 19.36 | 0.510 | 0.854 | 1.072 | B.6.4, Formula (B.21) |  |
| 1.4301 | CSM pure | PB 170x85x5 | lambda 0.528 | 19.36 | 0.510 | 0.854 | 1.072 | B.6.4, Formula (B.21) |  |
| 1.4404 | EN normal | PB 160x160x4 | class 2 | 19.97 | 0.640 | 0.935 | 1.106 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4404 | CSM best-of | PB 170x85x5 | lambda 0.528 | 19.60 | 0.510 | 0.854 | 1.086 | B.6.4, Formula (B.21) |  |
| 1.4404 | CSM pure | PB 170x85x5 | lambda 0.528 | 19.60 | 0.510 | 0.854 | 1.086 | B.6.4, Formula (B.21) |  |
| 1.4162 | EN normal | PB 110x82.5x4 | class 2 | 11.37 | 0.385 | 0.983 | 0.629 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4162 | CSM best-of | PB 110x82.5x4 | class 2 | 11.37 | 0.385 | 0.983 | 0.629 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) | CSM 1.154 above normal method 0.983 |
| 1.4162 | CSM pure | PB 130x65x4 | lambda 0.736 | 11.52 | 0.390 | 0.986 | 0.638 | B.6.4, Formula (B.24) |  |
| 1.4462 | EN normal | PB 110x82.5x4 | class 2 | 11.51 | 0.385 | 0.983 | 0.638 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4462 | CSM best-of | PB 110x82.5x4 | class 2 | 11.51 | 0.385 | 0.983 | 0.638 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) | CSM 1.154 above normal method 0.983 |
| 1.4462 | CSM pure | PB 130x65x4 | lambda 0.736 | 11.67 | 0.390 | 0.986 | 0.646 | B.6.4, Formula (B.24) |  |

### 500 kN

Catalogue

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Interaction ratio | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | ISMB 250 | class 2 | 37.30 | 0.986 | 0.805 | 1.000 | 16.3.1.1, 16.3.1.2 c), Table 17 |  |
| 1.4301 | EN normal | ISWB 250 | class 2 | 41.16 | 1.287 | 0.851 | 1.103 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4301 | CSM best-of | ISMB 250 | lambda 0.491 | 37.54 | 0.986 | 0.845 | 1.006 | B.6.4, Formula (B.25) |  |
| 1.4301 | CSM pure | ISMB 250 | lambda 0.491 | 37.54 | 0.986 | 0.845 | 1.006 | B.6.4, Formula (B.25) |  |
| 1.4404 | EN normal | ISWB 250 | class 2 | 41.68 | 1.287 | 0.851 | 1.117 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4404 | CSM best-of | ISMB 250 | lambda 0.491 | 38.01 | 0.986 | 0.845 | 1.019 | B.6.4, Formula (B.25) |  |
| 1.4404 | CSM pure | ISMB 250 | lambda 0.491 | 38.01 | 0.986 | 0.845 | 1.019 | B.6.4, Formula (B.25) |  |
| 1.4162 | EN normal | ISWB 175 | class 2 | 21.68 | 0.838 | 0.933 | 0.581 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4162 | CSM best-of | ISWB 175 | class 2 | 21.68 | 0.838 | 0.933 | 0.581 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) | CSM 1.060 above normal method 0.933 |
| 1.4162 | CSM pure | ISLB 225 | lambda 0.791 | 23.05 | 0.838 | 0.842 | 0.618 | B.6.4, Formula (B.24) |  |
| 1.4462 | EN normal | ISWB 175 | class 2 | 21.96 | 0.838 | 0.933 | 0.589 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4462 | CSM best-of | ISWB 175 | class 2 | 21.96 | 0.838 | 0.933 | 0.589 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) | CSM 1.060 above normal method 0.933 |
| 1.4462 | CSM pure | ISLB 225 | lambda 0.791 | 23.35 | 0.838 | 0.842 | 0.626 | B.6.4, Formula (B.24) |  |

Plate box

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Interaction ratio | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | PB 230x115x7 | class 2 | 36.38 | 0.690 | 0.947 | 1.000 | 16.3.1.1, 16.3.1.2 d), Table 17 iii |  |
| 1.4301 | EN normal | PB 220x220x6 | class 1 | 40.57 | 0.880 | 0.981 | 1.115 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4301 | CSM best-of | PB 240x120x7 | lambda 0.533 | 38.27 | 0.720 | 0.945 | 1.052 | B.6.4, Formula (B.21) |  |
| 1.4301 | CSM pure | PB 240x120x7 | lambda 0.533 | 38.27 | 0.720 | 0.945 | 1.052 | B.6.4, Formula (B.21) |  |
| 1.4404 | EN normal | PB 220x220x6 | class 1 | 41.09 | 0.880 | 0.981 | 1.129 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4404 | CSM best-of | PB 240x120x7 | lambda 0.533 | 38.75 | 0.720 | 0.945 | 1.065 | B.6.4, Formula (B.21) |  |
| 1.4404 | CSM pure | PB 240x120x7 | lambda 0.533 | 38.75 | 0.720 | 0.945 | 1.065 | B.6.4, Formula (B.21) |  |
| 1.4162 | EN normal | PB 160x80x7 | class 1 | 24.36 | 0.480 | 0.932 | 0.670 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4162 | CSM best-of | PB 160x80x6 | lambda 0.590 | 21.07 | 0.480 | 0.966 | 0.579 | B.6.4, Formula (B.21) |  |
| 1.4162 | CSM pure | PB 160x80x6 | lambda 0.590 | 21.07 | 0.480 | 0.966 | 0.579 | B.6.4, Formula (B.21) |  |
| 1.4462 | EN normal | PB 160x80x7 | class 1 | 24.68 | 0.480 | 0.932 | 0.678 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4462 | CSM best-of | PB 160x80x6 | lambda 0.590 | 21.34 | 0.480 | 0.966 | 0.587 | B.6.4, Formula (B.21) |  |
| 1.4462 | CSM pure | PB 160x80x6 | lambda 0.590 | 21.34 | 0.480 | 0.966 | 0.587 | B.6.4, Formula (B.21) |  |

### 1000 kN

Catalogue

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Interaction ratio | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | ISLB 450 | class 4 | 65.30 | 1.563 | 0.954 | 1.000 | 16.3.1.3 applied to effective properties (reading of the standard) |  |
| 1.4301 | EN normal | ISHB 350 | class 2 | 67.83 | 1.683 | 0.934 | 1.039 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4301 | CSM best-of | ISLB 450 | lambda 0.775 | 65.72 | 1.563 | 0.997 | 1.006 | B.6.4, Formula (B.24) |  |
| 1.4301 | CSM pure | ISLB 450 | lambda 0.775 | 65.72 | 1.563 | 0.997 | 1.006 | B.6.4, Formula (B.24) |  |
| 1.4404 | EN normal | ISHB 350 | class 2 | 68.69 | 1.683 | 0.934 | 1.052 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4404 | CSM best-of | ISLB 450 | lambda 0.775 | 66.55 | 1.563 | 0.997 | 1.019 | B.6.4, Formula (B.24) |  |
| 1.4404 | CSM pure | ISLB 450 | lambda 0.775 | 66.55 | 1.563 | 0.997 | 1.019 | B.6.4, Formula (B.24) |  |
| 1.4162 | EN normal | 180 x 180 x 8 | class 1 | 41.69 | 0.693 | 0.988 | 0.638 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4162 | CSM best-of | ISMB 250 | lambda 0.720 | 36.59 | 0.986 | 0.960 | 0.560 | B.6.4, Formula (B.24) |  |
| 1.4162 | CSM pure | ISMB 250 | lambda 0.720 | 36.59 | 0.986 | 0.960 | 0.560 | B.6.4, Formula (B.24) |  |
| 1.4462 | EN normal | 180 x 180 x 8 | class 1 | 42.23 | 0.693 | 0.988 | 0.647 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4462 | CSM best-of | ISMB 250 | lambda 0.720 | 37.06 | 0.986 | 0.960 | 0.568 | B.6.4, Formula (B.24) |  |
| 1.4462 | CSM pure | ISMB 250 | lambda 0.720 | 37.06 | 0.986 | 0.960 | 0.568 | B.6.4, Formula (B.24) |  |

Plate box

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Interaction ratio | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | PB 310x155x9 | class 2 | 63.16 | 0.930 | 0.935 | 1.000 | 16.3.1.1, 16.3.1.2 d), Table 17 iii |  |
| 1.4301 | EN normal | PB 340x170x9 | class 1 | 69.96 | 1.020 | 0.988 | 1.108 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4301 | CSM best-of | PB 330x165x9 | lambda 0.574 | 67.83 | 0.990 | 0.916 | 1.074 | B.6.4, Formula (B.21) |  |
| 1.4301 | CSM pure | PB 330x165x9 | lambda 0.574 | 67.83 | 0.990 | 0.916 | 1.074 | B.6.4, Formula (B.21) |  |
| 1.4404 | EN normal | PB 340x170x9 | class 1 | 70.85 | 1.020 | 0.988 | 1.122 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4404 | CSM best-of | PB 330x165x9 | lambda 0.574 | 68.69 | 0.990 | 0.916 | 1.087 | B.6.4, Formula (B.21) |  |
| 1.4404 | CSM pure | PB 330x165x9 | lambda 0.574 | 68.69 | 0.990 | 0.916 | 1.087 | B.6.4, Formula (B.21) |  |
| 1.4162 | EN normal | PB 200x150x8 | class 1 | 41.15 | 0.700 | 0.924 | 0.651 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4162 | CSM best-of | PB 210x105x8 | lambda 0.580 | 36.84 | 0.630 | 0.948 | 0.583 | B.6.4, Formula (B.21) |  |
| 1.4162 | CSM pure | PB 210x105x8 | lambda 0.580 | 36.84 | 0.630 | 0.948 | 0.583 | B.6.4, Formula (B.21) |  |
| 1.4462 | EN normal | PB 200x150x8 | class 1 | 41.68 | 0.700 | 0.924 | 0.660 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4462 | CSM best-of | PB 210x105x8 | lambda 0.580 | 37.31 | 0.630 | 0.948 | 0.591 | B.6.4, Formula (B.21) |  |
| 1.4462 | CSM pure | PB 210x105x8 | lambda 0.580 | 37.31 | 0.630 | 0.948 | 0.591 | B.6.4, Formula (B.21) |  |

### 1500 kN

Catalogue

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Interaction ratio | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | ISHB 450 | class 4 | 92.50 | 1.877 | 0.930 | 1.000 | 16.3.1.3 applied to effective properties (reading of the standard) |  |
| 1.4301 | EN normal | ISHB 450 | class 1 | 93.09 | 1.877 | 0.932 | 1.006 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4301 | CSM best-of | ISHB 450 | lambda 0.592 | 93.09 | 1.877 | 0.843 | 1.006 | B.6.4, Formula (B.25) |  |
| 1.4301 | CSM pure | ISHB 450 | lambda 0.592 | 93.09 | 1.877 | 0.843 | 1.006 | B.6.4, Formula (B.25) |  |
| 1.4404 | EN normal | ISHB 450 | class 1 | 94.27 | 1.877 | 0.932 | 1.019 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4404 | CSM best-of | ISHB 450 | lambda 0.592 | 94.27 | 1.877 | 0.843 | 1.019 | B.6.4, Formula (B.25) |  |
| 1.4404 | CSM pure | ISHB 450 | lambda 0.592 | 94.27 | 1.877 | 0.843 | 1.019 | B.6.4, Formula (B.25) |  |
| 1.4162 | EN normal | ISWB 350 | class 4 | 55.81 | 1.484 | 0.970 | 0.603 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4162 | CSM best-of | ISWB 350 | class 4 | 55.81 | 1.484 | 0.970 | 0.603 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) | CSM 0.998 above normal method 0.970 |
| 1.4162 | CSM pure | ISWB 350 | lambda 0.946 | 55.81 | 1.484 | 0.998 | 0.603 | B.6.4, Formula (B.24) |  |
| 1.4462 | EN normal | ISWB 350 | class 4 | 56.54 | 1.484 | 0.970 | 0.611 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4462 | CSM best-of | ISWB 350 | class 4 | 56.54 | 1.484 | 0.970 | 0.611 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) | CSM 0.998 above normal method 0.970 |
| 1.4462 | CSM pure | ISWB 350 | lambda 0.946 | 56.54 | 1.484 | 0.998 | 0.611 | B.6.4, Formula (B.24) |  |

Plate box

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Interaction ratio | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | PB 330x247.5x10 | class 2 | 87.53 | 1.155 | 0.953 | 1.000 | 16.3.1.1, 16.3.1.2 d), Table 17 iii |  |
| 1.4301 | EN normal | PB 370x277.5x10 | class 1 | 99.14 | 1.295 | 0.978 | 1.133 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4301 | CSM best-of | PB 300x150x14 | lambda 0.314 | 93.35 | 0.900 | 0.985 | 1.067 | B.6.4, Formula (B.21) |  |
| 1.4301 | CSM pure | PB 300x150x14 | lambda 0.314 | 93.35 | 0.900 | 0.985 | 1.067 | B.6.4, Formula (B.21) |  |
| 1.4404 | EN normal | PB 370x277.5x10 | class 1 | 100.40 | 1.295 | 0.978 | 1.147 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4404 | CSM best-of | PB 300x150x14 | lambda 0.314 | 94.53 | 0.900 | 0.985 | 1.080 | B.6.4, Formula (B.21) |  |
| 1.4404 | CSM pure | PB 300x150x14 | lambda 0.314 | 94.53 | 0.900 | 0.985 | 1.080 | B.6.4, Formula (B.21) |  |
| 1.4162 | EN normal | PB 240x180x9 | class 1 | 55.72 | 0.840 | 0.935 | 0.637 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4162 | CSM best-of | PB 220x110x11 | lambda 0.424 | 52.17 | 0.660 | 0.957 | 0.596 | B.6.4, Formula (B.21) |  |
| 1.4162 | CSM pure | PB 220x110x11 | lambda 0.424 | 52.17 | 0.660 | 0.957 | 0.596 | B.6.4, Formula (B.21) |  |
| 1.4462 | EN normal | PB 240x180x9 | class 1 | 56.44 | 0.840 | 0.935 | 0.645 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4462 | CSM best-of | PB 220x110x11 | lambda 0.424 | 52.85 | 0.660 | 0.957 | 0.604 | B.6.4, Formula (B.21) |  |
| 1.4462 | CSM pure | PB 220x110x11 | lambda 0.424 | 52.85 | 0.660 | 0.957 | 0.604 | B.6.4, Formula (B.21) |  |

### 2000 kN

Catalogue

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Interaction ratio | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | ISMB 600 | class 4 | 122.60 | 2.016 | 0.938 | 1.000 | 16.3.1.3 applied to effective properties (reading of the standard) |  |
| 1.4301 | EN normal | ISWB 600 | class 4 | 134.55 | 2.178 | 0.946 | 1.097 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4301 | CSM best-of | ISMB 600 | lambda 0.736 | 123.38 | 2.016 | 0.954 | 1.006 | B.6.4, Formula (B.24) |  |
| 1.4301 | CSM pure | ISMB 600 | lambda 0.736 | 123.38 | 2.016 | 0.954 | 1.006 | B.6.4, Formula (B.24) |  |
| 1.4404 | EN normal | ISWB 600 | class 4 | 136.25 | 2.178 | 0.946 | 1.111 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4404 | CSM best-of | ISMB 600 | lambda 0.736 | 124.94 | 2.016 | 0.954 | 1.019 | B.6.4, Formula (B.24) |  |
| 1.4404 | CSM pure | ISMB 600 | lambda 0.736 | 124.94 | 2.016 | 0.954 | 1.019 | B.6.4, Formula (B.24) |  |
| 1.4162 | EN normal | ISHB 350 | class 4 | 71.02 | 1.680 | 0.983 | 0.579 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4162 | CSM best-of | ISHB 350 | class 4 | 71.02 | 1.680 | 0.983 | 0.579 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) | CSM 1.001 above normal method 0.983 |
| 1.4162 | CSM pure | ISMB 450 | lambda 1.022 | 71.02 | 1.481 | 0.986 | 0.579 | B.6.4, Formula (B.24) |  |
| 1.4462 | EN normal | ISHB 350 | class 4 | 71.94 | 1.680 | 0.983 | 0.587 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4462 | CSM best-of | ISHB 350 | class 4 | 71.94 | 1.680 | 0.983 | 0.587 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) | CSM 1.001 above normal method 0.983 |
| 1.4462 | CSM pure | ISMB 450 | lambda 1.022 | 71.94 | 1.481 | 0.986 | 0.587 | B.6.4, Formula (B.24) |  |

Plate box

| Material | Method | Section | Class / slenderness | kg/m | m2/m | Interaction ratio | x E250 | Governing clause | Fall-back |
|---|---|---|---|---|---|---|---|---|---|
| E250 | IS 800 | PB 380x285x11 | class 2 | 111.05 | 1.330 | 0.938 | 1.000 | 16.3.1.1, 16.3.1.2 d), Table 17 iii |  |
| 1.4301 | EN normal | PB 460x230x12 | class 2 | 126.27 | 1.380 | 0.959 | 1.137 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4301 | CSM best-of | PB 350x262.5x13 | lambda 0.408 | 120.47 | 1.225 | 0.989 | 1.085 | B.6.4, Formula (B.21) |  |
| 1.4301 | CSM pure | PB 350x262.5x13 | lambda 0.408 | 120.47 | 1.225 | 0.989 | 1.085 | B.6.4, Formula (B.21) |  |
| 1.4404 | EN normal | PB 460x230x12 | class 2 | 127.87 | 1.380 | 0.959 | 1.151 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4404 | CSM best-of | PB 350x262.5x13 | lambda 0.408 | 121.99 | 1.225 | 0.989 | 1.099 | B.6.4, Formula (B.21) |  |
| 1.4404 | CSM pure | PB 350x262.5x13 | lambda 0.408 | 121.99 | 1.225 | 0.989 | 1.099 | B.6.4, Formula (B.21) |  |
| 1.4162 | EN normal | PB 270x202.5x10 | class 2 | 69.69 | 0.945 | 0.951 | 0.627 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4162 | CSM best-of | PB 200x150x13 | lambda 0.309 | 64.86 | 0.700 | 0.988 | 0.584 | B.6.4, Formula (B.21) |  |
| 1.4162 | CSM pure | PB 200x150x13 | lambda 0.309 | 64.86 | 0.700 | 0.988 | 0.584 | B.6.4, Formula (B.21) |  |
| 1.4462 | EN normal | PB 270x202.5x10 | class 2 | 70.59 | 0.945 | 0.951 | 0.636 | 8.2.3(1), 8.2.4(1), 8.2.9 (Formulas 8.43, 8.57, 8.58) |  |
| 1.4462 | CSM best-of | PB 200x150x13 | lambda 0.309 | 65.71 | 0.700 | 0.988 | 0.592 | B.6.4, Formula (B.21) |  |
| 1.4462 | CSM pure | PB 200x150x13 | lambda 0.309 | 65.71 | 0.700 | 0.988 | 0.592 | B.6.4, Formula (B.21) |  |

