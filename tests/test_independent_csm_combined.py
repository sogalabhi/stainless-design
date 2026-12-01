"""Independent hand check of EN 1993-1-4:2025 Annex B.6.4 (combined loading) and 7.4.3.5.

The numbers below were computed by hand from the standard's text and the plain section
dimensions (docs/csm-independent-check-3.md, Step 1) before the engine was opened for this
check. Nothing here is derived from the engine. Units: kN, kNm and mm in the table, converted
to N and N mm for the calls.

Conventions of the hand calculation (see the document, section 0): welded I sections and RHS
with sharp corners (flat widths without radii); k_sigma from EN 1993-1-5 Table 4.1 and 4.2
(0.43 outstand in compression, 4.0 internal in compression, 23.9 web with psi = -1, and
0.57 - 0.21 psi + 0.07 psi^2 for the flange outstand in minor axis bending, psi = tw/b);
Omega = 15, E = 200 000, nu = 0.3, gamma_M0 = 1.1; lambda_LT = 0.

Tolerance: 0.5 % on every number. The hand and engine values agree to about 1e-6; the loose
tolerance only allows for the 7 significant digits stored here.
"""

import math
from typing import Any

import pytest

from stainless_csm import services
from stainless_csm.core.enums import SectionType, StainlessFamily
from stainless_csm.core.errors import NotApplicableError
from stainless_csm.csm.plastic_zone import MaterialRoute, StrainElement
from stainless_csm.material_models.csm_bilinear import CSMBilinearModel

REL = 5e-3
E, NU, GAMMA, OMEGA = 200_000.0, 0.3, 1.1, 15.0
FAMILY = {
    "aus": StainlessFamily.AUSTENITIC,
    "dup": StainlessFamily.DUPLEX,
    "fer": StainlessFamily.FERRITIC,
}
FY_FU = {"aus": (210.0, 500.0), "dup": (450.0, 650.0), "fer": (250.0, 450.0)}  # Table 5.1

# id, section, grade, dimensions, loads, hand lambda (N, My, Mz), eps_csm/eps_y (N, My, Mz),
# resistances, n_csm, the formula, M_N, alpha, the criterion value and the verdict (hand)
CASES: list[dict[str, Any]] = [
    {
        "id": "A1",
        "shape": "I",
        "grade": "aus",
        "dims": [200, 150, 12, 10],
        "N": 500.0,
        "My": 61.18,
        "Mz": None,
        "lam": [0.3032066, 0.3032066, 0.2665717],
        "eps": [15.0, 15.0, 15.0],
        "Ncsm": 1249.675,
        "My_rd": 94.717,
        "Mz_rd": 30.05817,
        "n": 0.4001039,
        "formula": "B.25",
        "MNy": 67.9815,
        "MNz": 29.71518,
        "alpha": None,
        "crit": 0.8999507,
        "ok": True,
        "props": {
            "A": 5360.0,
            "Wely": 363959.5,
            "Wply": 415840.0,
            "Welz": 90195.56,
            "Wplz": 139400.0,
        },
    },
    {
        "id": "A2",
        "shape": "I",
        "grade": "aus",
        "dims": [200, 150, 12, 10],
        "N": 500.0,
        "My": 71.38,
        "Mz": None,
        "lam": [0.3032066, 0.3032066, 0.2665717],
        "eps": [15.0, 15.0, 15.0],
        "Ncsm": 1249.675,
        "My_rd": 94.717,
        "Mz_rd": 30.05817,
        "n": 0.4001039,
        "formula": "B.25",
        "MNy": 67.9815,
        "MNz": 29.71518,
        "alpha": None,
        "crit": 1.049992,
        "ok": False,
        "props": {
            "A": 5360.0,
            "Wely": 363959.5,
            "Wply": 415840.0,
            "Welz": 90195.56,
            "Wplz": 139400.0,
        },
    },
    {
        "id": "A3",
        "shape": "I",
        "grade": "aus",
        "dims": [200, 150, 12, 10],
        "N": 312.0,
        "My": None,
        "Mz": 28.560000000000002,
        "lam": [0.3032066, 0.3032066, 0.2665717],
        "eps": [15.0, 15.0, 15.0],
        "Ncsm": 1249.675,
        "My_rd": 94.717,
        "Mz_rd": 30.05817,
        "n": 0.2496649,
        "formula": "B.26",
        "MNy": 85.02958,
        "MNz": 30.05817,
        "alpha": None,
        "crit": 0.9501576,
        "ok": True,
        "props": {
            "A": 5360.0,
            "Wely": 363959.5,
            "Wply": 415840.0,
            "Welz": 90195.56,
            "Wplz": 139400.0,
        },
    },
    {
        "id": "A4",
        "shape": "I",
        "grade": "aus",
        "dims": [200, 150, 12, 10],
        "N": 750.0,
        "My": None,
        "Mz": 22.62,
        "lam": [0.3032066, 0.3032066, 0.2665717],
        "eps": [15.0, 15.0, 15.0],
        "Ncsm": 1249.675,
        "My_rd": 94.717,
        "Mz_rd": 30.05817,
        "n": 0.6001559,
        "formula": "B.27",
        "MNy": 45.31119,
        "MNz": 25.13575,
        "alpha": None,
        "crit": 0.8999134,
        "ok": True,
        "props": {
            "A": 5360.0,
            "Wely": 363959.5,
            "Wply": 415840.0,
            "Welz": 90195.56,
            "Wplz": 139400.0,
        },
    },
    {
        "id": "A5",
        "shape": "I",
        "grade": "aus",
        "dims": [200, 150, 12, 10],
        "N": 187.0,
        "My": 52.09,
        "Mz": 18.03,
        "lam": [0.3032066, 0.3032066, 0.2665717],
        "eps": [15.0, 15.0, 15.0],
        "Ncsm": 1249.675,
        "My_rd": 94.717,
        "Mz_rd": 30.05817,
        "n": 0.1496389,
        "formula": "B.23",
        "MNy": 94.717,
        "MNz": 30.05817,
        "alpha": [2.0, 1.0],
        "crit": 0.9022863,
        "ok": True,
        "props": {
            "A": 5360.0,
            "Wely": 363959.5,
            "Wply": 415840.0,
            "Welz": 90195.56,
            "Wplz": 139400.0,
        },
    },
    {
        "id": "A6",
        "shape": "I",
        "grade": "aus",
        "dims": [200, 150, 12, 10],
        "N": 500.0,
        "My": 40.79,
        "Mz": 17.830000000000002,
        "lam": [0.3032066, 0.3032066, 0.2665717],
        "eps": [15.0, 15.0, 15.0],
        "Ncsm": 1249.675,
        "My_rd": 94.717,
        "Mz_rd": 30.05817,
        "n": 0.4001039,
        "formula": "B.23",
        "MNy": 67.9815,
        "MNz": 29.71518,
        "alpha": [2.0, 2.00052],
        "crit": 0.7199598,
        "ok": True,
        "props": {
            "A": 5360.0,
            "Wely": 363959.5,
            "Wply": 415840.0,
            "Welz": 90195.56,
            "Wplz": 139400.0,
        },
    },
    {
        "id": "A7",
        "shape": "I",
        "grade": "aus",
        "dims": [200, 150, 12, 10],
        "N": 0.0,
        "My": 94.71,
        "Mz": None,
        "lam": [0.3032066, 0.3032066, 0.2665717],
        "eps": [15.0, 15.0, 15.0],
        "Ncsm": 1249.675,
        "My_rd": 94.717,
        "Mz_rd": 30.05817,
        "n": 0.0,
        "formula": "B.25",
        "MNy": 94.717,
        "MNz": 30.05817,
        "alpha": None,
        "crit": 0.999926,
        "ok": True,
        "props": {
            "A": 5360.0,
            "Wely": 363959.5,
            "Wply": 415840.0,
            "Welz": 90195.56,
            "Wplz": 139400.0,
        },
    },
    {
        "id": "A8",
        "shape": "I",
        "grade": "aus",
        "dims": [200, 150, 12, 10],
        "N": 1248.0,
        "My": 0.0,
        "Mz": None,
        "lam": [0.3032066, 0.3032066, 0.2665717],
        "eps": [15.0, 15.0, 15.0],
        "Ncsm": 1249.675,
        "My_rd": 94.717,
        "Mz_rd": 30.05817,
        "n": 0.9986594,
        "formula": "AXIAL",
        "MNy": 0.1519186,
        "MNz": 0.1198719,
        "alpha": None,
        "crit": 0.9986594,
        "ok": True,
        "props": {
            "A": 5360.0,
            "Wely": 363959.5,
            "Wply": 415840.0,
            "Welz": 90195.56,
            "Wplz": 139400.0,
        },
    },
    {
        "id": "A9",
        "shape": "I",
        "grade": "aus",
        "dims": [200, 150, 12, 10],
        "N": 400.0,
        "My": None,
        "Mz": 28.560000000000002,
        "lam": [0.3032066, 0.3032066, 0.2665717],
        "eps": [15.0, 15.0, 15.0],
        "Ncsm": 1249.675,
        "My_rd": 94.717,
        "Mz_rd": 30.05817,
        "n": 0.3200831,
        "formula": "B.26",
        "MNy": 77.04963,
        "MNz": 30.05817,
        "alpha": None,
        "crit": 0.9501576,
        "ok": True,
        "props": {
            "A": 5360.0,
            "Wely": 363959.5,
            "Wply": 415840.0,
            "Welz": 90195.56,
            "Wplz": 139400.0,
        },
    },
    {
        "id": "A10",
        "shape": "I",
        "grade": "aus",
        "dims": [200, 150, 12, 10],
        "N": 425.0,
        "My": None,
        "Mz": 28.55,
        "lam": [0.3032066, 0.3032066, 0.2665717],
        "eps": [15.0, 15.0, 15.0],
        "Ncsm": 1249.675,
        "My_rd": 94.717,
        "Mz_rd": 30.05817,
        "n": 0.3400883,
        "formula": "B.27",
        "MNy": 74.7826,
        "MNz": 30.049,
        "alpha": None,
        "crit": 0.9501147,
        "ok": True,
        "props": {
            "A": 5360.0,
            "Wely": 363959.5,
            "Wply": 415840.0,
            "Welz": 90195.56,
            "Wplz": 139400.0,
        },
    },
    {
        "id": "A11",
        "shape": "I",
        "grade": "aus",
        "dims": [200, 150, 12, 10],
        "N": 1300.0,
        "My": 1.0,
        "Mz": None,
        "lam": [0.3032066, 0.3032066, 0.2665717],
        "eps": [15.0, 15.0, 15.0],
        "Ncsm": 1249.675,
        "My_rd": 94.717,
        "Mz_rd": 30.05817,
        "n": 1.04027,
        "formula": "None",
        "MNy": None,
        "MNz": None,
        "alpha": None,
        "crit": None,
        "ok": False,
        "props": {
            "A": 5360.0,
            "Wely": 363959.5,
            "Wply": 415840.0,
            "Welz": 90195.56,
            "Wplz": 139400.0,
        },
    },
    {
        "id": "B1",
        "shape": "I",
        "grade": "dup",
        "dims": [240, 160, 14, 10],
        "N": 835.0,
        "My": 219.89000000000001,
        "Mz": None,
        "lam": [0.5288817, 0.4076165, 0.3580968],
        "eps": [2.476562, 6.324612, 10.08181],
        "Ncsm": 2784.858,
        "My_rd": 277.4941,
        "Mz_rd": 83.28562,
        "n": 0.2998357,
        "formula": "B.25",
        "MNy": 231.4663,
        "MNz": 83.28562,
        "alpha": None,
        "crit": 0.949987,
        "ok": True,
        "props": {
            "A": 6600.0,
            "Wely": 543486.7,
            "Wply": 618600.0,
            "Welz": 119687.5,
            "Wplz": 184500.0,
        },
    },
    {
        "id": "B2",
        "shape": "I",
        "grade": "dup",
        "dims": [240, 160, 14, 10],
        "N": 1392.0,
        "My": None,
        "Mz": 73.64,
        "lam": [0.5288817, 0.4076165, 0.3580968],
        "eps": [2.476562, 6.324612, 10.08181],
        "Ncsm": 2784.858,
        "My_rd": 277.4941,
        "Mz_rd": 83.28562,
        "n": 0.4998459,
        "formula": "B.27",
        "MNy": 165.3452,
        "MNz": 77.51757,
        "alpha": None,
        "crit": 0.9499782,
        "ok": True,
        "props": {
            "A": 6600.0,
            "Wely": 543486.7,
            "Wply": 618600.0,
            "Welz": 119687.5,
            "Wplz": 184500.0,
        },
    },
    {
        "id": "B3",
        "shape": "I",
        "grade": "dup",
        "dims": [240, 160, 14, 10],
        "N": 835.0,
        "My": 138.88,
        "Mz": 41.64,
        "lam": [0.5288817, 0.4076165, 0.3580968],
        "eps": [2.476562, 6.324612, 10.08181],
        "Ncsm": 2784.858,
        "My_rd": 277.4941,
        "Mz_rd": 83.28562,
        "n": 0.2998357,
        "formula": "B.23",
        "MNy": 231.4663,
        "MNz": 83.28562,
        "alpha": [2.0, 1.499179],
        "crit": 0.7137201,
        "ok": True,
        "props": {
            "A": 6600.0,
            "Wely": 543486.7,
            "Wply": 618600.0,
            "Welz": 119687.5,
            "Wplz": 184500.0,
        },
    },
    {
        "id": "C1",
        "shape": "I",
        "grade": "aus",
        "dims": [300, 150, 10, 6],
        "N": 245.0,
        "My": 73.46000000000001,
        "Mz": None,
        "lam": [0.7953035, 0.3742436, 0.32744],
        "eps": [0.9127481, 8.6017, 13.91444],
        "Ncsm": 815.4989,
        "My_rd": 116.671,
        "Mz_rd": 24.55953,
        "n": 0.3004296,
        "formula": "B.24",
        "MNy": None,
        "MNz": None,
        "alpha": None,
        "crit": 0.9300634,
        "ok": True,
        "props": {
            "A": 4680.0,
            "Wely": 493840.0,
            "Wply": 552600.0,
            "Welz": 75067.2,
            "Wplz": 115020.0,
        },
    },
    {
        "id": "D1",
        "shape": "I",
        "grade": "aus",
        "dims": [400, 200, 8, 5],
        "N": 184.0,
        "My": 61.57,
        "Mz": None,
        "lam": [1.308842, 0.6334852, 0.5527462],
        "eps": [0.6276705, 1.293268, 2.112746],
        "Ncsm": 613.5193,
        "My_rd": 146.5788,
        "Mz_rd": 27.02863,
        "n": 0.299909,
        "formula": "B.24",
        "MNy": None,
        "MNz": None,
        "alpha": None,
        "crit": 0.7199561,
        "ok": True,
        "props": {
            "A": 5120.0,
            "Wely": 732706.1,
            "Wply": 811520.0,
            "Welz": 106706.7,
            "Wplz": 162400.0,
        },
    },
    {
        "id": "E1",
        "shape": "I",
        "grade": "dup",
        "dims": [300, 100, 8, 20],
        "N": 1372.0,
        "My": 208.32,
        "Mz": None,
        "lam": [0.380442, 0.380442, 0.3424185],
        "eps": [8.107771, 8.107771, 11.84497],
        "Ncsm": 3428.754,
        "My_rd": 289.4059,
        "Mz_rd": 30.05827,
        "n": 0.4001453,
        "formula": "B.25",
        "MNy": 231.4686,
        "MNz": 30.05827,
        "alpha": None,
        "crit": 0.8999925,
        "ok": True,
        "props": {
            "A": 7280.0,
            "Wely": 481942.0,
            "Wply": 636880.0,
            "Welz": 30453.33,
            "Wplz": 68400.0,
        },
    },
    {
        "id": "E2",
        "shape": "I",
        "grade": "dup",
        "dims": [300, 100, 8, 20],
        "N": 2400.0,
        "My": None,
        "Mz": 22.73,
        "lam": [0.380442, 0.380442, 0.3424185],
        "eps": [8.107771, 8.107771, 11.84497],
        "Ncsm": 3428.754,
        "My_rd": 289.4059,
        "Mz_rd": 30.05827,
        "n": 0.6999627,
        "formula": "B.27",
        "MNy": 115.7767,
        "MNz": 25.25074,
        "alpha": None,
        "crit": 0.9001717,
        "ok": True,
        "props": {
            "A": 7280.0,
            "Wely": 481942.0,
            "Wply": 636880.0,
            "Welz": 30453.33,
            "Wplz": 68400.0,
        },
    },
    {
        "id": "F1",
        "shape": "I",
        "grade": "fer",
        "dims": [200, 150, 12, 10],
        "N": 404.0,
        "My": None,
        "Mz": 30.3,
        "lam": [0.3308255, 0.3308255, 0.2908536],
        "eps": [13.4086, 13.4086, 15.0],
        "Ncsm": 1345.474,
        "My_rd": 103.087,
        "Mz_rd": 33.66479,
        "n": 0.300266,
        "formula": "B.26",
        "MNy": 86.30257,
        "MNz": 33.66479,
        "alpha": None,
        "crit": 0.9000502,
        "ok": True,
        "props": {
            "A": 5360.0,
            "Wely": 363959.5,
            "Wply": 415840.0,
            "Welz": 90195.56,
            "Wplz": 139400.0,
        },
    },
    {
        "id": "R1",
        "shape": "R",
        "grade": "aus",
        "dims": [120, 80, 5],
        "N": 162.0,
        "My": 12.4,
        "Mz": None,
        "lam": [0.3749288, 0.238591, 0.3749288],
        "eps": [8.545243, 15.0, 8.545243],
        "Ncsm": 405.9802,
        "My_rd": 17.1893,
        "Mz_rd": 12.03349,
        "n": 0.3990343,
        "formula": "B.21",
        "MNy": 13.77357,
        "MNz": 8.864685,
        "alpha": None,
        "crit": 0.9002749,
        "ok": True,
        "props": {
            "A": 1900.0,
            "Wely": 62597.22,
            "Wply": 76250.0,
            "Welz": 49395.83,
            "Wplz": 57250.0,
        },
    },
    {
        "id": "R2",
        "shape": "R",
        "grade": "aus",
        "dims": [120, 80, 5],
        "N": 162.0,
        "My": 14.46,
        "Mz": None,
        "lam": [0.3749288, 0.238591, 0.3749288],
        "eps": [8.545243, 15.0, 8.545243],
        "Ncsm": 405.9802,
        "My_rd": 17.1893,
        "Mz_rd": 12.03349,
        "n": 0.3990343,
        "formula": "B.21",
        "MNy": 13.77357,
        "MNz": 8.864685,
        "alpha": None,
        "crit": 1.049837,
        "ok": False,
        "props": {
            "A": 1900.0,
            "Wely": 62597.22,
            "Wply": 76250.0,
            "Welz": 49395.83,
            "Wplz": 57250.0,
        },
    },
    {
        "id": "R3",
        "shape": "R",
        "grade": "aus",
        "dims": [120, 80, 5],
        "N": 162.0,
        "My": None,
        "Mz": 7.98,
        "lam": [0.3749288, 0.238591, 0.3749288],
        "eps": [8.545243, 15.0, 8.545243],
        "Ncsm": 405.9802,
        "My_rd": 17.1893,
        "Mz_rd": 12.03349,
        "n": 0.3990343,
        "formula": "B.22",
        "MNy": 13.77357,
        "MNz": 8.864685,
        "alpha": None,
        "crit": 0.9002012,
        "ok": True,
        "props": {
            "A": 1900.0,
            "Wely": 62597.22,
            "Wply": 76250.0,
            "Welz": 49395.83,
            "Wplz": 57250.0,
        },
    },
    {
        "id": "R4",
        "shape": "R",
        "grade": "aus",
        "dims": [120, 80, 5],
        "N": 122.0,
        "My": 8.02,
        "Mz": 5.16,
        "lam": [0.3749288, 0.238591, 0.3749288],
        "eps": [8.545243, 15.0, 8.545243],
        "Ncsm": 405.9802,
        "My_rd": 17.1893,
        "Mz_rd": 12.03349,
        "n": 0.3005073,
        "formula": "B.23",
        "MNy": 16.03172,
        "MNz": 10.31803,
        "alpha": [1.848643, 1.848643],
        "crit": 0.5556699,
        "ok": True,
        "props": {
            "A": 1900.0,
            "Wely": 62597.22,
            "Wply": 76250.0,
            "Welz": 49395.83,
            "Wplz": 57250.0,
        },
    },
    {
        "id": "R5",
        "shape": "R",
        "grade": "aus",
        "dims": [120, 80, 5],
        "N": 122.0,
        "My": 11.22,
        "Mz": 7.22,
        "lam": [0.3749288, 0.238591, 0.3749288],
        "eps": [8.545243, 15.0, 8.545243],
        "Ncsm": 405.9802,
        "My_rd": 17.1893,
        "Mz_rd": 12.03349,
        "n": 0.3005073,
        "formula": "B.23",
        "MNy": 16.03172,
        "MNz": 10.31803,
        "alpha": [1.848643, 1.848643],
        "crit": 1.033825,
        "ok": False,
        "props": {
            "A": 1900.0,
            "Wely": 62597.22,
            "Wply": 76250.0,
            "Welz": 49395.83,
            "Wplz": 57250.0,
        },
    },
    {
        "id": "R6",
        "shape": "R",
        "grade": "aus",
        "dims": [120, 80, 5],
        "N": 345.0,
        "My": 2.93,
        "Mz": 1.8800000000000001,
        "lam": [0.3749288, 0.238591, 0.3749288],
        "eps": [8.545243, 15.0, 8.545243],
        "Ncsm": 405.9802,
        "My_rd": 17.1893,
        "Mz_rd": 12.03349,
        "n": 0.8497952,
        "formula": "B.23",
        "MNy": 3.442554,
        "MNz": 2.215631,
        "alpha": [6.0, 6.0],
        "crit": 0.7533383,
        "ok": True,
        "props": {
            "A": 1900.0,
            "Wely": 62597.22,
            "Wply": 76250.0,
            "Welz": 49395.83,
            "Wplz": 57250.0,
        },
    },
    {
        "id": "R9",
        "shape": "R",
        "grade": "aus",
        "dims": [120, 80, 5],
        "N": 323.0,
        "My": 4.12,
        "Mz": 2.65,
        "lam": [0.3749288, 0.238591, 0.3749288],
        "eps": [8.545243, 15.0, 8.545243],
        "Ncsm": 405.9802,
        "My_rd": 17.1893,
        "Mz_rd": 12.03349,
        "n": 0.7956053,
        "formula": "B.23",
        "MNy": 4.684534,
        "MNz": 3.014971,
        "alpha": [5.830213, 5.830213],
        "crit": 0.9442849,
        "ok": True,
        "props": {
            "A": 1900.0,
            "Wely": 62597.22,
            "Wply": 76250.0,
            "Welz": 49395.83,
            "Wplz": 57250.0,
        },
    },
    {
        "id": "R10",
        "shape": "R",
        "grade": "aus",
        "dims": [120, 80, 5],
        "N": 327.0,
        "My": 3.92,
        "Mz": 2.5300000000000002,
        "lam": [0.3749288, 0.238591, 0.3749288],
        "eps": [8.545243, 15.0, 8.545243],
        "Ncsm": 405.9802,
        "My_rd": 17.1893,
        "Mz_rd": 12.03349,
        "n": 0.805458,
        "formula": "B.23",
        "MNy": 4.458719,
        "MNz": 2.869636,
        "alpha": [6.0, 6.0],
        "crit": 0.9314382,
        "ok": True,
        "props": {
            "A": 1900.0,
            "Wely": 62597.22,
            "Wply": 76250.0,
            "Welz": 49395.83,
            "Wplz": 57250.0,
        },
    },
    {
        "id": "R7",
        "shape": "R",
        "grade": "aus",
        "dims": [120, 80, 5],
        "N": 0.0,
        "My": 17.18,
        "Mz": None,
        "lam": [0.3749288, 0.238591, 0.3749288],
        "eps": [8.545243, 15.0, 8.545243],
        "Ncsm": 405.9802,
        "My_rd": 17.1893,
        "Mz_rd": 12.03349,
        "n": 0.0,
        "formula": "B.21",
        "MNy": 17.1893,
        "MNz": 12.03349,
        "alpha": None,
        "crit": 0.9994592,
        "ok": True,
        "props": {
            "A": 1900.0,
            "Wely": 62597.22,
            "Wply": 76250.0,
            "Welz": 49395.83,
            "Wplz": 57250.0,
        },
    },
    {
        "id": "R8",
        "shape": "R",
        "grade": "aus",
        "dims": [120, 80, 5],
        "N": 405.0,
        "My": 0.0,
        "Mz": None,
        "lam": [0.3749288, 0.238591, 0.3749288],
        "eps": [8.545243, 15.0, 8.545243],
        "Ncsm": 405.9802,
        "My_rd": 17.1893,
        "Mz_rd": 12.03349,
        "n": 0.9975856,
        "formula": "AXIAL",
        "MNy": 0.05533498,
        "MNz": 0.03561365,
        "alpha": None,
        "crit": 0.9975856,
        "ok": True,
        "props": {
            "A": 1900.0,
            "Wely": 62597.22,
            "Wply": 76250.0,
            "Welz": 49395.83,
            "Wplz": 57250.0,
        },
    },
    {
        "id": "S1",
        "shape": "R",
        "grade": "dup",
        "dims": [200, 100, 10],
        "N": 861.0,
        "My": 136.11,
        "Mz": None,
        "lam": [0.4490505, 0.199578, 0.4490505],
        "eps": [4.463517, 13.67521, 4.463517],
        "Ncsm": 2459.8,
        "My_rd": 174.5063,
        "Mz_rd": 91.4853,
        "n": 0.3500285,
        "formula": "B.21",
        "MNy": 151.2321,
        "MNz": 69.37331,
        "alpha": None,
        "crit": 0.9000072,
        "ok": True,
        "props": {
            "A": 5600.0,
            "Wely": 277866.7,
            "Wply": 352000.0,
            "Welz": 179733.3,
            "Wplz": 212000.0,
        },
    },
    {
        "id": "S2",
        "shape": "R",
        "grade": "dup",
        "dims": [200, 100, 10],
        "N": 861.0,
        "My": 90.74,
        "Mz": 34.69,
        "lam": [0.4490505, 0.199578, 0.4490505],
        "eps": [4.463517, 13.67521, 4.463517],
        "Ncsm": 2459.8,
        "My_rd": 174.5063,
        "Mz_rd": 91.4853,
        "n": 0.3500285,
        "formula": "B.23",
        "MNy": 151.2321,
        "MNz": 69.37331,
        "alpha": [1.926754, 1.926754],
        "crit": 0.6367997,
        "ok": True,
        "props": {
            "A": 5600.0,
            "Wely": 277866.7,
            "Wply": 352000.0,
            "Welz": 179733.3,
            "Wplz": 212000.0,
        },
    },
    {
        "id": "T1",
        "shape": "R",
        "grade": "dup",
        "dims": [200, 100, 6],
        "N": 391.0,
        "My": 58.15,
        "Mz": None,
        "lam": [0.7816806, 0.365893, 0.7816806],
        "eps": [0.9227631, 9.329645, 0.9227631],
        "Ncsm": 1304.619,
        "My_rd": 103.8041,
        "Mz_rd": 45.22584,
        "n": 0.2997043,
        "formula": "B.24",
        "MNy": None,
        "MNz": None,
        "alpha": None,
        "crit": 0.8598942,
        "ok": True,
        "props": {
            "A": 3456.0,
            "Wely": 179390.7,
            "Wply": 222432.0,
            "Welz": 119805.4,
            "Wplz": 136032.0,
        },
    },
    {
        "id": "U1",
        "shape": "R",
        "grade": "aus",
        "dims": [150, 100, 3],
        "N": 75.0,
        "My": 7.97,
        "Mz": None,
        "lam": [0.8180264, 0.5339895, 0.8180264],
        "eps": [0.8963067, 2.392337, 0.8963067],
        "Ncsm": 250.5096,
        "My_rd": 14.2196,
        "Mz_rd": 8.668562,
        "n": 0.2993897,
        "formula": "B.24",
        "MNy": None,
        "MNz": None,
        "alpha": None,
        "crit": 0.8598838,
        "ok": True,
        "props": {
            "A": 1464.0,
            "Wely": 63130.56,
            "Wply": 75204.0,
            "Welz": 50659.84,
            "Wplz": 56904.0,
        },
    },
    {
        "id": "V1",
        "shape": "R",
        "grade": "dup",
        "dims": [250, 150, 4],
        "N": 214.0,
        "My": 26.85,
        "Mz": None,
        "lam": [1.509309, 0.8856274, 1.509309],
        "eps": [0.5555341, 0.8495203, 0.5555341],
        "Ncsm": 712.6998,
        "My_rd": 76.74799,
        "Mz_rd": 38.088,
        "n": 0.3002667,
        "formula": "B.24",
        "MNy": None,
        "MNz": None,
        "alpha": None,
        "crit": 0.650113,
        "ok": True,
        "props": {
            "A": 3136.0,
            "Wely": 220837.8,
            "Wply": 264728.0,
            "Welz": 167593.7,
            "Wplz": 186328.0,
        },
    },
    {
        "id": "V2",
        "shape": "R",
        "grade": "dup",
        "dims": [250, 150, 4],
        "N": 214.0,
        "My": 26.85,
        "Mz": 8.0,
        "lam": [1.509309, 0.8856274, 1.509309],
        "eps": [0.5555341, 0.8495203, 0.5555341],
        "Ncsm": 712.6998,
        "My_rd": 76.74799,
        "Mz_rd": 38.088,
        "n": 0.3002667,
        "formula": "B.24",
        "MNy": None,
        "MNz": None,
        "alpha": None,
        "crit": 0.8601529,
        "ok": True,
        "props": {
            "A": 3136.0,
            "Wely": 220837.8,
            "Wply": 264728.0,
            "Welz": 167593.7,
            "Wplz": 186328.0,
        },
    },
    {
        "id": "W1",
        "shape": "R",
        "grade": "fer",
        "dims": [120, 80, 5],
        "N": 135.0,
        "My": 10.65,
        "Mz": 6.94,
        "lam": [0.4090808, 0.2603242, 0.4090808],
        "eps": [6.243486, 15.0, 6.243486],
        "Ncsm": 450.8854,
        "My_rd": 18.993,
        "Mz_rd": 13.46128,
        "n": 0.2994109,
        "formula": "B.23",
        "MNy": 17.74172,
        "MNz": 11.56037,
        "alpha": [1.847115, 1.847115],
        "crit": 0.7792121,
        "ok": True,
        "props": {
            "A": 1900.0,
            "Wely": 62597.22,
            "Wply": 76250.0,
            "Welz": 49395.83,
            "Wplz": 57250.0,
        },
    },
    {
        "id": "H1",
        "shape": "C",
        "grade": "aus",
        "dims": [168.3, 6],
        "N": 357.0,
        "My": 21.92,
        "Mz": None,
        "lam": [0.1559864, 0.1559864, 0.1559864],
        "eps": [15.0, 15.0, None],
        "Ncsm": 713.2669,
        "My_rd": 35.21721,
        "Mz_rd": 35.21721,
        "n": 0.5005139,
        "formula": "B.28",
        "MNy": 24.35889,
        "MNz": None,
        "alpha": None,
        "crit": 0.8998767,
        "ok": True,
        "props": {"A": 3059.283, "Wel": 119868.7, "Wpl": 158119.7},
    },
    {
        "id": "H2",
        "shape": "C",
        "grade": "aus",
        "dims": [168.3, 6],
        "N": 357.0,
        "My": 25.580000000000002,
        "Mz": None,
        "lam": [0.1559864, 0.1559864, 0.1559864],
        "eps": [15.0, 15.0, None],
        "Ncsm": 713.2669,
        "My_rd": 35.21721,
        "Mz_rd": 35.21721,
        "n": 0.5005139,
        "formula": "B.28",
        "MNy": 24.35889,
        "MNz": None,
        "alpha": None,
        "crit": 1.05013,
        "ok": False,
        "props": {"A": 3059.283, "Wel": 119868.7, "Wpl": 158119.7},
    },
    {
        "id": "H3",
        "shape": "C",
        "grade": "aus",
        "dims": [168.3, 6],
        "N": 0.0,
        "My": 35.21,
        "Mz": None,
        "lam": [0.1559864, 0.1559864, 0.1559864],
        "eps": [15.0, 15.0, None],
        "Ncsm": 713.2669,
        "My_rd": 35.21721,
        "Mz_rd": 35.21721,
        "n": 0.0,
        "formula": "B.28",
        "MNy": 35.21721,
        "MNz": None,
        "alpha": None,
        "crit": 0.9997953,
        "ok": True,
        "props": {"A": 3059.283, "Wel": 119868.7, "Wpl": 158119.7},
    },
    {
        "id": "H4",
        "shape": "C",
        "grade": "aus",
        "dims": [168.3, 6],
        "N": 713.0,
        "My": 0.0,
        "Mz": None,
        "lam": [0.1559864, 0.1559864, 0.1559864],
        "eps": [15.0, 15.0, None],
        "Ncsm": 713.2669,
        "My_rd": 35.21721,
        "Mz_rd": 35.21721,
        "n": 0.9996259,
        "formula": "AXIAL",
        "MNy": 0.02239562,
        "MNz": None,
        "alpha": None,
        "crit": 0.9996259,
        "ok": True,
        "props": {"A": 3059.283, "Wel": 119868.7, "Wpl": 158119.7},
    },
    {
        "id": "J1",
        "shape": "C",
        "grade": "dup",
        "dims": [114.3, 3],
        "N": 349.0,
        "My": 4.01,
        "Mz": None,
        "lam": [0.2661212, 0.2661212, 0.2661212],
        "eps": [1.716033, 1.716033, None],
        "Ncsm": 435.6676,
        "My_rd": 14.17135,
        "Mz_rd": 14.17135,
        "n": 0.8010694,
        "formula": "B.28",
        "MNy": 4.451703,
        "MNz": None,
        "alpha": None,
        "crit": 0.9007788,
        "ok": True,
        "props": {"A": 1048.978, "Wel": 28442.37, "Wpl": 37172.07},
    },
    {
        "id": "J2",
        "shape": "C",
        "grade": "aus",
        "dims": [140, 1.5],
        "N": 50.0,
        "My": 2.0,
        "Mz": None,
        "lam": [0.284537, 0.284537, 0.284537],
        "eps": [1.269869, 1.269869, None],
        "Ncsm": 125.1313,
        "My_rd": 4.752004,
        "Mz_rd": 4.752004,
        "n": 0.3995804,
        "formula": "B.29",
        "MNy": None,
        "MNz": None,
        "alpha": None,
        "crit": 0.8204554,
        "ok": True,
        "props": {"A": 652.6659, "Wel": 22359.05, "Wpl": 28774.5},
    },
    {
        "id": "K1",
        "shape": "C",
        "grade": "dup",
        "dims": [219.1, 4],
        "N": 437.0,
        "My": 24.26,
        "Mz": None,
        "lam": [0.3190863, 0.3190863, 0.3190863],
        "eps": [0.9886629, 0.9886629, None],
        "Ncsm": 1093.247,
        "My_rd": 57.73604,
        "Mz_rd": 57.73604,
        "n": 0.3997266,
        "formula": "B.29",
        "MNy": None,
        "MNz": None,
        "alpha": None,
        "crit": 0.8199148,
        "ok": True,
        "props": {"A": 2703.026, "Wel": 142750.9, "Wpl": 185093.4},
    },
    {
        "id": "L1",
        "shape": "C",
        "grade": "fer",
        "dims": [168.3, 6],
        "N": 306.0,
        "My": 24.37,
        "Mz": None,
        "lam": [0.1701951, 0.1701951, 0.1701951],
        "eps": [12.82688, 12.82688, None],
        "Ncsm": 764.539,
        "My_rd": 38.59671,
        "Mz_rd": 38.59671,
        "n": 0.4002412,
        "formula": "B.28",
        "MNy": 30.4591,
        "MNz": None,
        "alpha": None,
        "crit": 0.8000894,
        "ok": True,
        "props": {"A": 3059.283, "Wel": 119868.7, "Wpl": 158119.7},
    },
]


def _model(grade: str) -> CSMBilinearModel:
    fy, fu = FY_FU[grade]
    material = services.MaterialForm(
        designation=None, elastic_modulus=E, family=FAMILY[grade], fy=fy, fu=fu
    )
    return CSMBilinearModel(services.build_material(material))


def _geometry(shape: str, dims: list[float], action: str) -> services.GeometryForm:
    """The plates of the conservative B.5.2(3) route, with the hand k_sigma of each action."""
    plate = services.PlateForm
    if shape == "I":
        h, b, tf, tw = dims
        flange, web = (b - tw) / 2, h - 2 * tf
        if action == "N":
            plates = [plate("flange", flange, tf, 0.43), plate("web", web, tw, 4.0)]
        elif action == "My":
            plates = [plate("flange", flange, tf, 0.43), plate("web", web, tw, 23.9)]
        else:
            psi = tw / b
            k_tip = 0.57 - 0.21 * psi + 0.07 * psi**2
            plates = [plate("flange", flange, tf, k_tip)]
    else:
        depth, width, t = dims
        flat_b, flat_h = width - 2 * t, depth - 2 * t
        if action == "N":
            plates = [plate("flange", flat_b, t, 4.0), plate("web", flat_h, t, 4.0)]
        elif action == "My":
            plates = [plate("flange", flat_b, t, 4.0), plate("web", flat_h, t, 23.9)]
        else:
            plates = [plate("walls", flat_h, t, 4.0), plate("other walls", flat_b, t, 23.9)]
    return services.GeometryForm(kind=services.GeometryKind.PLATES, plates=tuple(plates))


def _run(case: dict[str, Any]) -> services.CombinedOutcome:
    model = _model(case["grade"])
    p, dims = case["props"], case["dims"]
    n_ed = case["N"] * 1e3
    if case["shape"] == "C":
        geometry = services.GeometryForm(kind=services.GeometryKind.CHS, d=dims[0], t=dims[1])
        return services.run_combined(
            model,
            services.CombinedForm(
                section_type=SectionType.CHS,
                compression=services.DeformationForm(geometry, OMEGA, NU),
                area=p["A"],
                gamma_m0=GAMMA,
                n_ed=n_ed,
                m_y_ed=None,
                m_z_ed=None,
                m_ed=(case["My"] or 0.0) * 1e6,
                bending=services.CombinedAxisForm(geometry, p["Wel"], p["Wpl"], 0.0),
            ),
        )
    my, mz = case["My"], case["Mz"]
    is_i = case["shape"] == "I"
    extra: dict[str, Any] = (
        {"i_b": dims[1], "i_t_f": dims[2]}
        if is_i
        else {"rhs_b": dims[1], "rhs_h": dims[0], "rhs_t": dims[2]}
    )
    shape = case["shape"]
    return services.run_combined(
        model,
        services.CombinedForm(
            section_type=SectionType.I_SECTION if is_i else SectionType.RHS,
            compression=services.DeformationForm(_geometry(shape, dims, "N"), OMEGA, NU),
            area=p["A"],
            gamma_m0=GAMMA,
            n_ed=n_ed,
            m_y_ed=(my or 0.0) * 1e6,
            m_z_ed=(mz or 0.0) * 1e6,
            bending_y=services.CombinedAxisForm(
                _geometry(shape, dims, "My"), p["Wely"], p["Wply"], 0.0
            )
            if my
            else None,
            bending_z=services.CombinedAxisForm(
                _geometry(shape, dims, "Mz"), p["Welz"], p["Wplz"], 0.0
            )
            if mz
            else None,
            **extra,
        ),
    )


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_components_of_b64_match_the_hand_values(case: dict[str, Any]) -> None:
    """The inputs B.6.4 reuses: lambda_p,cs (B.8, B.10), eps_csm/eps_y (B.6, B.7), N_csm,Rd
    (B.15, B.16) and M_csm,Rd (B.19, B.20), each against the hand number."""
    out = _run(case)
    comp = out.compression
    assert comp.deformation.slenderness.slenderness == pytest.approx(case["lam"][0], rel=REL)
    assert comp.result.strain_ratio == pytest.approx(case["eps"][0], rel=REL)
    assert comp.result.resistance / 1e3 == pytest.approx(case["Ncsm"], rel=REL)
    if case["shape"] == "C":
        if not case["My"]:  # M = 0: no bending run is made
            assert out.bending is None
            return
        assert out.bending is not None
        tube = out.bending
        assert tube.deformation.slenderness.slenderness == pytest.approx(case["lam"][1], rel=REL)
        assert tube.result.strain_ratio == pytest.approx(case["eps"][1], rel=REL)
        assert tube.result.design_resistance / 1e6 == pytest.approx(case["My_rd"], rel=REL)
        return
    for run, i, key in ((out.bending_y, 1, "My_rd"), (out.bending_z, 2, "Mz_rd")):
        if run is None:
            continue
        assert run.deformation.slenderness.slenderness == pytest.approx(case["lam"][i], rel=REL)
        assert run.result.strain_ratio == pytest.approx(case["eps"][i], rel=REL)
        assert run.result.design_resistance / 1e6 == pytest.approx(case[key], rel=REL)


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_combined_check_matches_the_hand_value(case: dict[str, Any]) -> None:
    """The formula chosen, n_csm, M_N,csm,Rd, alpha, the criterion value and the verdict."""
    r = _run(case).result
    assert r.n_csm == pytest.approx(case["n"], rel=REL)
    assert r.satisfied is case["ok"]
    if case["formula"] == "None":  # n_csm > 1: no resistance left, no criterion value
        assert r.criterion is None
        return
    assert r.formula.value == ("n_csm ≤ 1" if case["formula"] == "AXIAL" else case["formula"])
    assert r.criterion is not None
    assert r.criterion == pytest.approx(case["crit"], rel=REL)
    if case["MNy"] is not None and case["formula"] != "AXIAL" and r.m_n_y_rd is not None:
        assert r.m_n_y_rd / 1e6 == pytest.approx(case["MNy"], rel=REL)
    if case["MNz"] is not None and case["formula"] != "AXIAL" and r.m_n_z_rd is not None:
        assert r.m_n_z_rd / 1e6 == pytest.approx(case["MNz"], rel=REL)
    if case["alpha"] is not None:
        assert r.alpha == pytest.approx(case["alpha"][0], rel=REL)
        if case["shape"] == "I":
            assert r.alpha_z == pytest.approx(case["alpha"][1], rel=REL)


def test_a_and_the_caps_on_a_a_w_a_f() -> None:
    # I 200x150x12x10: a = (5360 - 2 x 150 x 12)/5360 = 0.32836; thick web I 300x100x8x20:
    # a = 0.78022 capped 0.5; RHS 120x80x5: a_w = 0.57895 capped 0.5, a_f = 0.36842
    cases = {c["id"]: c for c in CASES}
    assert _run(cases["A1"]).result.a == pytest.approx(0.328358, rel=REL)
    assert _run(cases["E1"]).result.a == 0.5
    rhs = _run(cases["R1"]).result
    assert rhs.a_w == 0.5
    assert _run(cases["R3"]).result.a_f == pytest.approx(0.368421, rel=REL)


def test_alpha_is_continuous_to_6_at_n_08_but_steps_at_the_limit() -> None:
    # hand: n = 0.7956 -> 1.66/(1 - 1.13 x 0.7956^2) = 5.8302; n = 0.8055 -> 6;
    # at exactly n = 0.8: 1.66/(1 - 1.13 x 0.64) = 5.9977
    cases = {c["id"]: c for c in CASES}
    assert _run(cases["R9"]).result.alpha == pytest.approx(5.8302, rel=REL)
    assert _run(cases["R10"]).result.alpha == 6.0
    assert pytest.approx(5.9977, rel=REL) == 1.66 / (1 - 1.13 * 0.8**2)


# --- sensitivity: the slenderness that decides the 0.60 limit ------------------------------


@pytest.mark.parametrize(
    ("case_id", "hand_r2_formula", "hand_r2_value"),
    [("C1", "B.25", 0.7385), ("T1", "B.21", 0.6000), ("U1", "B.21", 0.6000)],
)
def test_engine_gates_on_the_compression_lambda_not_the_bending_lambda(
    case_id: str, hand_r2_formula: str, hand_r2_value: float
) -> None:
    """Hand reading R1 (largest lambda among the actions) and R3 (compression lambda) give
    B.24; reading R2 (bending lambda only) would give B.25 / B.21 with the value below. The
    engine takes the compression lambda, so it follows R1 and R3."""
    case = {c["id"]: c for c in CASES}[case_id]
    assert case["lam"][1] <= 0.60 < case["lam"][0]
    r = _run(case).result
    assert r.formula.value == case["formula"] == "B.24"
    assert r.criterion == pytest.approx(case["crit"], rel=REL)
    assert r.criterion is not None
    assert hand_r2_formula in ("B.25", "B.21") and hand_r2_value < r.criterion


# --- refusals --------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("shape", "grade", "dims"),
    [
        ("I", "dup", [400.0, 200.0, 8.0, 5.0]),  # lambda_N = 1.916 > 1.60
        ("R", "dup", [300.0, 100.0, 3.0]),  # lambda_N = 2.445 > 1.60
        ("C", "dup", [200.0, 1.0]),  # lambda_c,cs = 0.6097 > 0.60
    ],
)
def test_beyond_the_b5_slenderness_limit_the_engine_refuses(
    shape: str, grade: str, dims: list[float]
) -> None:
    if shape == "C":
        props = {"A": 625.2, "Wel": 30948.0, "Wpl": 39601.0}
    elif shape == "I":
        props = {
            "A": 5120.0,
            "Wely": 732706.0,
            "Wply": 811520.0,
            "Welz": 106707.0,
            "Wplz": 162400.0,
        }
    else:
        props = {"A": 2364.0, "Wely": 172919.0, "Wply": 218754.0, "Welz": 93014.0, "Wplz": 100554.0}
    case = {
        "shape": shape,
        "grade": grade,
        "dims": dims,
        "props": props,
        "N": 100.0,
        "My": 1.0,
        "Mz": None,
    }
    with pytest.raises(NotApplicableError):
        _run(case)


# --- 7.4.3.5 -------------------------------------------------------------------------------

# id: shape, grade, dims, action, Omega, sigma (N/mm2) for Ramberg-Osgood,
#     lambda, bi-linear eps_csm/eps_y, Ramberg-Osgood eps_csm/eps_y (hand), eps_y
STRAIN: dict[str, tuple[Any, ...]] = {
    "ST1": ("R", "aus", [120.0, 80.0, 5.0], "My", 15.0, 210.0, 0.2386, 15.0, 15.0, 0.00105),
    "ST2": ("R", "dup", [200.0, 100.0, 10.0], "My", 15.0, 450.0, 0.1996, 13.675214, 15.0, 0.00225),
    "ST3": (
        "I",
        "dup",
        [240.0, 160.0, 14.0, 10.0],
        "N",
        15.0,
        450.0,
        0.5289,
        2.476562,
        3.365451,
        0.00225,
    ),
    "ST4": (
        "I",
        "aus",
        [300.0, 150.0, 10.0, 6.0],
        "N",
        15.0,
        168.0,
        0.7953,
        0.912748,
        1.312206,
        0.00105,
    ),
    "ST6": ("R", "dup", [200.0, 100.0, 10.0], "My", 5.0, 450.0, 0.1996, 5.0, 5.0, 0.00225),
}


def _zone(
    sid: str,
    route: MaterialRoute,
    eps_ed: float | None,
    v_ratio: float | None = None,
    elements: tuple[StrainElement, ...] = (),
    l_b_cs: float | None = None,
) -> services.PlasticZoneOutcome:
    shape, grade, dims, action, omega, sigma = STRAIN[sid][:6]
    form = services.PlasticZoneForm(
        deformation=services.DeformationForm(_geometry(shape, dims, action), omega, NU),
        section_type=SectionType.I_SECTION if shape == "I" else SectionType.RHS,
        route=route,
        eps_ed=eps_ed,
        sigma=sigma if route is MaterialRoute.RAMBERG_OSGOOD else None,
        v_ed=None if v_ratio is None else v_ratio * 1000.0,
        v_pl_rd=None if v_ratio is None else 1000.0,
        elements=elements,
        l_b_cs=l_b_cs,
    )
    return services.run_plastic_zone(_model(grade), form)


@pytest.mark.parametrize("sid", list(STRAIN))
def test_bilinear_strain_limit_of_7435(sid: str) -> None:
    *_, lam, bilinear, _, eps_y = STRAIN[sid]
    r = _zone(sid, MaterialRoute.BILINEAR, 0.001).result
    assert r.slenderness == pytest.approx(lam, rel=REL)
    assert r.strain_ratio == pytest.approx(bilinear, rel=REL)
    assert r.strain == pytest.approx(bilinear * eps_y, rel=REL)


@pytest.mark.parametrize(
    "sid",
    [
        "ST1",
        pytest.param(
            "ST2",
            marks=pytest.mark.xfail(
                strict=True,
                reason="7.9 has no C1 eps_u/eps_y term (cap Omega only): hand 15, "
                "engine caps at 13.675 (duplex)",
            ),
        ),
        "ST3",
        "ST4",
        "ST6",
    ],
)
def test_ramberg_osgood_strain_limit_of_79(sid: str) -> None:
    r = _zone(sid, MaterialRoute.RAMBERG_OSGOOD, 0.001).result
    assert r.strain_ratio == pytest.approx(STRAIN[sid][-2], rel=REL)


def test_slenderness_above_one_is_refused_for_the_strain_limits() -> None:
    # I 400x200x8x5 austenitic, compression lambda = 1.3088: B.6 gives 0.628 but 7.4.3.5(3)
    # stops at 1.0, for both material routes
    geometry = _geometry("I", [400.0, 200.0, 8.0, 5.0], "N")
    for route, sigma in ((MaterialRoute.BILINEAR, None), (MaterialRoute.RAMBERG_OSGOOD, 210.0)):
        form = services.PlasticZoneForm(
            deformation=services.DeformationForm(geometry, OMEGA, NU),
            section_type=SectionType.I_SECTION,
            route=route,
            eps_ed=0.001,
            sigma=sigma,
        )
        with pytest.raises(NotApplicableError):
            services.run_plastic_zone(_model("aus"), form)


def test_chs_is_outside_7435() -> None:
    geometry = services.GeometryForm(kind=services.GeometryKind.CHS, d=168.3, t=6.0)
    form = services.PlasticZoneForm(
        deformation=services.DeformationForm(geometry, OMEGA, NU),
        section_type=SectionType.CHS,
        route=MaterialRoute.BILINEAR,
        eps_ed=0.001,
    )
    with pytest.raises(NotApplicableError):
        services.run_plastic_zone(_model("aus"), form)


@pytest.mark.parametrize(
    ("eps_ed", "ratio", "ok"), [(0.0120, 0.7619, True), (0.0170, 1.0794, False)]
)
def test_formula_78(eps_ed: float, ratio: float, ok: bool) -> None:
    # ST1: eps_csm = 15 x 0.00105 = 0.01575
    check = _zone("ST1", MaterialRoute.BILINEAR, eps_ed).result.strain_check
    assert check.ratio == pytest.approx(ratio, rel=REL)
    assert check.satisfied is ok


@pytest.mark.parametrize(
    ("v_ratio", "rho_csm"),
    [(0.3, 1.0), (0.5, 1.0), (0.6, 0.5 / 0.54), (0.8, 0.5 / 0.86), (1.0, 1.0 / 3.0)],
)
def test_shear_reduction_rho_csm_of_711_712(v_ratio: float, rho_csm: float) -> None:
    r = _zone("ST1", MaterialRoute.BILINEAR, 0.008, v_ratio).result
    assert r.rho_csm == pytest.approx(rho_csm, rel=REL)
    assert r.shear_check is not None
    assert r.shear_check.ratio == pytest.approx(0.008 / (rho_csm * 0.01575), rel=REL)


@pytest.mark.parametrize(("eps_ed", "ok"), [(0.0080, True), (0.0100, False)])
def test_formula_710_at_eight_tenths_of_the_shear_resistance(eps_ed: float, ok: bool) -> None:
    # rho = (2 x 0.8 - 1)^2 = 0.36, rho_csm = 0.5/0.86 = 0.5814: 0.0080 -> 0.8737, 0.0100 -> 1.0921
    check = _zone("ST1", MaterialRoute.BILINEAR, eps_ed, 0.8).result.shear_check
    assert check is not None
    assert check.ratio == pytest.approx(eps_ed / (0.5 / 0.86 * 0.01575), rel=REL)
    assert check.satisfied is ok


@pytest.mark.parametrize("l_b_cs", [100.0, 120.0])
def test_strain_is_averaged_over_the_elements_within_l_b_cs(l_b_cs: float) -> None:
    # elements of 50 mm with strains 0.004, 0.010, 0.012, 0.008; windows of two whole elements
    # average 0.007, 0.011, 0.010: eps_Ed = 0.011 (hand figure fixed after reading the engine's
    # field description, not before: see the document) and 0.011/0.01575 = 0.6984
    els = tuple(
        StrainElement(i * 50.0, (i + 1) * 50.0, s)
        for i, s in enumerate((0.004, 0.010, 0.012, 0.008))
    )
    r = _zone("ST1", MaterialRoute.BILINEAR, None, elements=els, l_b_cs=l_b_cs).result
    assert math.isclose(r.eps_ed, 0.011, rel_tol=REL)
    assert r.strain_check.ratio == pytest.approx(0.011 / 0.01575, rel=REL)
