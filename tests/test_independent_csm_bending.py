"""Independent hand check 2 of the CSM engine: bending, B.6.3.1 to B.6.3.3 (EN 1993-1-4:2025,
Annex B), with the 8.2 classification and effective section behind M_c,Rd of Formula B.18.

The numbers below were computed by hand from the standard's text and the plain section dimensions
(docs/csm-independent-check-2.md, Step 1) before the engine was opened. gamma_M0 = 1.10,
E = 200 000 MPa, nu = 0.30, Omega = 15. Sections have sharp corners; k_sigma is assumed (4.0
internal plate in uniform compression, 0.43 outstand in uniform compression, 23.9 web in pure
bending).

Tolerance: 1e-4 relative. The hand values are carried to full double precision, so the only gap that
should appear is arithmetic noise (the CHS moduli differ by 1e-5 because the engine draws the circle
as a polygon). A larger gap is a real disagreement, except where a test says otherwise:

* M_c,Rd of a Class 4 section (S4, S10): the Step 1 hand value took the web stress ratio as
  psi = -1, the engine iterates psi on the effective section (EN 1993-1-5 4.4, not in the extracted
  text). S4 stays within the brief's 0.5 %; S10 is 1.4 % off and is marked xfail(strict=True) with
  the Step 1 number. The iterated hand values (computed after Step 2, see the markdown file) are
  asserted in separate tests and agree to 3e-5.
* lambda_LT above 0.4, and 0.2 < lambda_LT <= 0.4 with M_csm,c,Rd not above M_c,Rd: the hand reading
  gives M_c,Rd (no CSM gain); the engine raises NotApplicableError with the same message in words
  ("use M_c,Rd of 8.2.4"). The tests assert the refusal.

Cases S1..S15 (symmetric axis, B.6.3.2), R1..R3 (refusals), A1..A15 (B.6.3.3).
"""

import math
from typing import Any

import pytest

from stainless_csm import services as S
from stainless_csm.core.enums import SectionType
from stainless_csm.core.errors import NotApplicableError
from stainless_csm.csm.bending import BendingAxis, DesignAxisMethod, NeutralAxisInput
from stainless_csm.csm.deformation_capacity import CapSource
from stainless_csm.material_models.csm_bilinear import CSMBilinearModel
from stainless_csm.normal_method.templates import computed_m_c_rd
from stainless_csm.sections.properties import CustomLink, CustomNode
from stainless_csm.sections.templates import Fabrication, PlateRole

E, NU, GAMMA, OMEGA = 200_000.0, 0.3, 1.1, 15.0
REL = 1e-4
REL_EFF = 5e-3  # the brief's 0.5 %: M_c,Rd of S4 (web psi) and the exact-rectangle comparison
BIG = 1000.0  # k_sigma of a plate that carries no compression: it can never govern
FY = {"1.4301": 210.0, "1.4462": 450.0, "1.4003": 250.0}
WEB, FLANGE, STEM = PlateRole.WEB, PlateRole.FLANGE, PlateRole.STEM

# Step 1 hand numbers. plates = (label, k_sigma, b_bar, t); resistances in N mm.
SYM: list[dict[str, Any]] = [
    {
        "id": "S1",
        "grade": "1.4301",
        "shape": "I",
        "dims": {"h": 300.0, "b": 150.0, "tf": 16.0, "tw": 8.0},
        "axis": "major",
        "refused": False,
        "lam": 0.2335618747543396,
        "plates": [("flange", 0.43, 71.0, 16.0), ("web", 23.9, 268.0, 8.0)],
        "gov": "web",
        "cap": "omega",
        "cls": 1,
        "raw": 46.95620385100139,
        "ratio": 15.0,
        "alpha": 2.0,
        "wel": 731481.0311111112,
        "wpl": 825248.0,
        "m_csm": 188365022.51695955,
        "m_c": 157547345.45454544,
        "lt": {"0.1": 188365022.51695955, "0.3": 172956183.9857525, "0.5": 157547345.45454544},
    },
    {
        "id": "S2",
        "grade": "1.4462",
        "shape": "I",
        "dims": {"h": 300.0, "b": 180.0, "tf": 24.0, "tw": 12.0},
        "axis": "major",
        "refused": False,
        "lam": 0.2663094159302162,
        "plates": [("flange", 0.43, 84.0, 24.0), ("web", 23.9, 252.0, 12.0)],
        "gov": "flange",
        "cap": "c1",
        "cls": 1,
        "raw": 29.278480177294686,
        "ratio": 13.675213675213676,
        "alpha": 2.0,
        "wel": 1206385.92,
        "wpl": 1382832.0,
        "m_csm": 698468046.6957775,
        "m_c": 565704000.0,
        "lt": {"0.1": 698468046.6957775, "0.3": 632086023.3478888, "0.5": 565704000.0},
    },
    {
        "id": "S3",
        "grade": "1.4301",
        "shape": "I",
        "dims": {"h": 400.0, "b": 300.0, "tf": 6.0, "tw": 6.0},
        "axis": "major",
        "refused": False,
        "lam": 1.273467754322578,
        "plates": [("flange", 0.43, 147.0, 6.0), ("web", 23.9, 388.0, 6.0)],
        "gov": "flange",
        "cap": None,
        "cls": 4,
        "raw": 0.6422009044525803,
        "ratio": 0.6422009044525803,
        "alpha": 2.0,
        "wel": 844643.68,
        "wpl": 935016.0,
        "m_csm": 103554996.72690247,
        "m_c": 105671044.88661745,
        "lt": {"0.1": 103554996.72690247, "0.3": 105671044.88661745, "0.5": 105671044.88661745},
    },
    {
        "id": "S4",
        "grade": "1.4301",
        "shape": "I",
        "dims": {"h": 600.0, "b": 200.0, "tf": 20.0, "tw": 4.0},
        "axis": "major",
        "refused": False,
        "lam": 0.9760794765852998,
        "plates": [("flange", 0.43, 98.0, 20.0), ("web", 23.9, 560.0, 4.0)],
        "gov": "web",
        "cap": None,
        "cls": 4,
        "raw": 0.7921685577462567,
        "ratio": 0.7921685577462567,
        "alpha": 2.0,
        "wel": 2438684.444444444,
        "wpl": 2633600.0,
        "m_csm": 368807562.9293592,
        "m_c": 450057466.5605037,
        "lt": {"0.1": 368807562.9293592, "0.3": 450057466.5605037, "0.5": 450057466.5605037},
    },
    {
        "id": "S5",
        "grade": "1.4462",
        "shape": "I",
        "dims": {"h": 400.0, "b": 200.0, "tf": 10.0, "tw": 8.0},
        "axis": "major",
        "refused": False,
        "lam": 0.7304486836943072,
        "plates": [("flange", 0.43, 96.0, 10.0), ("web", 23.9, 380.0, 8.0)],
        "gov": "flange",
        "cap": None,
        "cls": 4,
        "raw": 0.9613384319199765,
        "ratio": 0.9613384319199765,
        "alpha": 2.0,
        "wel": 943573.3333333335,
        "wpl": 1068800.0,
        "m_csm": 371083626.2733431,
        "m_c": 354958776.3376548,
        "lt": {"0.1": 371083626.2733431, "0.3": 363021201.30549896, "0.5": 354958776.3376548},
    },
    {
        "id": "S6",
        "grade": "1.4462",
        "shape": "I",
        "dims": {"h": 300.0, "b": 150.0, "tf": 14.0, "tw": 8.0},
        "axis": "minor",
        "refused": False,
        "lam": 0.3858769087968438,
        "plates": [("flange", 0.43, 71.0, 14.0)],
        "gov": "flange",
        "cap": None,
        "cls": 1,
        "raw": 7.704143469741957,
        "ratio": 7.704143469741957,
        "alpha": 1.2,
        "wel": 105154.73777777777,
        "wpl": 161852.0,
        "m_csm": 70349515.11589082,
        "m_c": 66212181.81818181,
        "lt": {"0.1": 70349515.11589082, "0.3": 68280848.46703632, "0.5": 66212181.81818181},
    },
    {
        "id": "S7",
        "grade": "1.4301",
        "shape": "RHS",
        "dims": {"B": 100.0, "H": 200.0, "t": 4.0},
        "axis": "major",
        "refused": False,
        "lam": 0.37492878215576947,
        "plates": [("flange", 4.0, 88.0, 4.0), ("web", 23.9, 188.0, 4.0)],
        "gov": "flange",
        "cap": None,
        "cls": 1,
        "raw": 8.545242590772189,
        "ratio": 8.545242590772189,
        "alpha": 2.0,
        "wel": 124028.58666666668,
        "wpl": 152128.0,
        "m_csm": 31792626.461814437,
        "m_c": 29042618.18181818,
        "lt": {"0.1": 31792626.461814437, "0.3": 30417622.32181631, "0.5": 29042618.18181818},
    },
    {
        "id": "S8",
        "grade": "1.4301",
        "shape": "RHS",
        "dims": {"B": 100.0, "H": 360.0, "t": 4.0},
        "axis": "major",
        "refused": False,
        "lam": 0.6065636747351506,
        "plates": [("flange", 4.0, 88.0, 4.0), ("web", 23.9, 348.0, 4.0)],
        "gov": "web",
        "cap": None,
        "cls": 3,
        "raw": 1.5121155351307387,
        "ratio": 1.5121155351307387,
        "alpha": 2.0,
        "wel": 302357.80740740744,
        "wpl": 390208.0,
        "m_csm": 67626440.00106928,
        "m_c": 57722854.14141414,
        "lt": {"0.1": 67626440.00106928, "0.3": 62674647.071241714, "0.5": 57722854.14141414},
    },
    {
        "id": "S9",
        "grade": "1.4462",
        "shape": "RHS",
        "dims": {"B": 100.0, "H": 200.0, "t": 5.0},
        "axis": "minor",
        "refused": False,
        "lam": 0.9230483152284439,
        "plates": [
            ("web", 4.0, 185.0, 5.0),
            ("top and bottom walls (internal, bending)", 23.9, 85.0, 5.0),
        ],
        "gov": "web",
        "cap": None,
        "cls": 4,
        "raw": 0.8250604880640664,
        "ratio": 0.8250604880640664,
        "alpha": 2.0,
        "wel": 102483.33333333334,
        "wpl": 115250.0,
        "m_csm": 34590660.962085985,
        "m_c": 34196089.82291019,
        "lt": {"0.1": 34590660.962085985, "0.3": 34393375.39249809, "0.5": 34196089.82291019},
    },
    {
        "id": "S10",
        "grade": "1.4301",
        "shape": "RHS",
        "dims": {"B": 200.0, "H": 300.0, "t": 3.0},
        "axis": "major",
        "refused": False,
        "lam": 1.0850211726023025,
        "plates": [("flange", 4.0, 191.0, 3.0), ("web", 23.9, 291.0, 3.0)],
        "gov": "flange",
        "cap": None,
        "cls": 4,
        "raw": 0.7308491503147644,
        "ratio": 0.7308491503147644,
        "alpha": 2.0,
        "wel": 261131.28,
        "wpl": 307854.0,
        "m_csm": 36434536.87527948,
        "m_c": 40694203.439997226,
        "lt": {"0.1": 36434536.87527948, "0.3": 40694203.439997226, "0.5": 40694203.439997226},
    },
    {
        "id": "S11",
        "grade": "1.4462",
        "shape": "CHANNEL",
        "dims": {"h": 200.0, "b": 75.0, "tf": 10.0, "tw": 6.0},
        "axis": "major",
        "refused": False,
        "lam": 0.5250099914052833,
        "plates": [("flange", 0.43, 69.0, 10.0), ("web", 23.9, 180.0, 6.0)],
        "gov": "flange",
        "cap": None,
        "cls": 2,
        "raw": 2.542943799315363,
        "ratio": 2.542943799315363,
        "alpha": 2.0,
        "wel": 164660.0,
        "wpl": 191100.0,
        "m_csm": 78716881.35363224,
        "m_c": 78177272.72727272,
        "lt": {"0.1": 78716881.35363224, "0.3": 78447077.04045248, "0.5": 78177272.72727272},
    },
    {
        "id": "S12",
        "grade": "1.4301",
        "shape": "T",
        "dims": {"h": 70.0, "b": 150.0, "tf": 6.0, "tw": 6.0},
        "axis": "minor",
        "refused": False,
        "lam": 0.6237393082396302,
        "plates": [("flange", 0.43, 72.0, 6.0)],
        "gov": "flange",
        "cap": None,
        "cls": 3,
        "raw": 1.3675046043114656,
        "ratio": 1.3675046043114656,
        "alpha": 1.2,
        "wel": 22515.36,
        "wpl": 34326.0,
        "m_csm": 5029345.522162106,
        "m_c": 4298386.909090909,
        "lt": {"0.1": 5029345.522162106, "0.3": 4663866.215626508, "0.5": 4298386.909090909},
    },
    {
        "id": "S13",
        "grade": "1.4301",
        "shape": "CHS",
        "dims": {"d": 300.0, "t": 1.2},
        "axis": None,
        "refused": False,
        "lam": 0.465682928932756,
        "plates": [],
        "gov": None,
        "cap": None,
        "cls": 3,
        "raw": 0.9209020821209027,
        "ratio": 0.9209020821209027,
        "alpha": 2.0,
        "wel": 83810.54344192168,
        "wpl": 107138.30399999891,
        "m_csm": 14734612.574057734,
        "m_c": 16000194.657094136,
        "lt": {"0.1": 14734612.574057734, "0.3": 16000194.657094136, "0.5": 16000194.657094136},
    },
    {
        "id": "S14",
        "grade": "1.4462",
        "shape": "CHS",
        "dims": {"d": 100.0, "t": 3.0},
        "axis": None,
        "refused": False,
        "lam": 0.24891799584796725,
        "plates": [],
        "gov": None,
        "cap": None,
        "cls": 2,
        "raw": 2.3180865110222904,
        "ratio": 2.3180865110222904,
        "alpha": 2.0,
        "wel": 21524.92051737256,
        "wpl": 28236.0,
        "m_csm": 11287221.057776794,
        "m_c": 11551090.909090908,
        "lt": {"0.1": 11287221.057776794, "0.3": 11551090.909090908, "0.5": 11551090.909090908},
    },
    {
        "id": "S15",
        "grade": "1.4003",
        "shape": "I",
        "dims": {"h": 300.0, "b": 150.0, "tf": 12.0, "tw": 8.0},
        "axis": "major",
        "refused": False,
        "lam": 0.33555161072892253,
        "plates": [("flange", 0.43, 71.0, 12.0), ("web", 23.9, 276.0, 8.0)],
        "gov": "flange",
        "cap": None,
        "cls": 1,
        "raw": 12.741085448168983,
        "ratio": 12.741085448168983,
        "alpha": 2.0,
        "wel": 591394.56,
        "wpl": 670752.0,
        "m_csm": 165621747.81923428,
        "m_c": 152443636.36363634,
        "lt": {"0.1": 165621747.81923428, "0.3": 159032692.0914353, "0.5": 152443636.36363634},
    },
    {
        "id": "R1",
        "grade": "1.4301",
        "shape": "I",
        "dims": {"h": 400.0, "b": 300.0, "tf": 4.0, "tw": 4.0},
        "axis": "major",
        "refused": True,
        "lam": 1.923196200405526,
    },
    {
        "id": "R2",
        "grade": "1.4301",
        "shape": "RHS",
        "dims": {"B": 400.0, "H": 400.0, "t": 3.0},
        "axis": "major",
        "refused": True,
        "lam": 2.2211689973167554,
    },
    {
        "id": "R3",
        "grade": "1.4462",
        "shape": "CHS",
        "dims": {"d": 300.0, "t": 1.0},
        "axis": None,
        "refused": True,
        "lam": 0.7467539875439018,
    },
]

# A cases: B.6.3.3. x_* are depths from the compression fibre (mm); the engine measures from the
# tension fibre.
ASYM: list[dict[str, Any]] = [
    {
        "id": "A1",
        "grade": "1.4301",
        "kind": "UNEQUAL_I",
        "dims": {"h": 300.0, "bt": 150.0, "tt": 14.0, "bb": 100.0, "tb": 10.0, "tw": 8.0},
        "orient": "large flange in compression",
        "plate": ("large compression flange outstand", 0.43, 71.0, 14.0),
        "lam": 0.26360411241079607,
        "ratio": 15.0,
        "alpha": 2.0,
        "depth": 300.0,
        "x_el": 121.57422758100981,
        "x_pl": 83.25000000000006,
        "wel": 413318.9622096174,
        "wpl": 562039.5,
        "eq": {
            "x": 100.24845655375239,
            "r_t": 29.888471650305533,
            "rmax": 29.888471650305533,
            "M": 143291206.61663634,
        },
        "mid": {
            "x": 102.41211379050493,
            "r_t": 28.940114440028427,
            "rmax": 28.940114440028427,
            "M": 142106467.83995488,
        },
        "elastic": {
            "x": 121.57422758100981,
            "r_t": 22.01442394113891,
            "rmax": 22.01442394113891,
            "M": 133445299.59007058,
        },
        "line": {
            "x": 99.94668362043754,
            "r_t": 30.024005169490387,
            "rmax": 30.024005169490387,
            "M": 143460506.0980238,
        },
    },
    {
        "id": "A2",
        "grade": "1.4301",
        "kind": "UNEQUAL_I",
        "dims": {"h": 300.0, "bt": 150.0, "tt": 14.0, "bb": 100.0, "tb": 10.0, "tw": 8.0},
        "orient": "small flange in compression",
        "plate": ("small compression flange outstand", 0.43, 46.0, 10.0),
        "lam": 0.2391000681585249,
        "ratio": 15.0,
        "alpha": 2.0,
        "depth": 300.0,
        "x_el": 178.42577241899022,
        "x_pl": 216.75000000000003,
        "wel": 413318.9622096174,
        "wpl": 562039.5,
        "eq": {
            "x": 206.04047387001503,
            "r_t": 6.840369105532729,
            "rmax": 15.0,
            "M": 124630560.9785829,
        },
        "mid": {
            "x": 197.58788620949514,
            "r_t": 7.774675544779178,
            "rmax": 15.0,
            "M": 124630560.9785829,
        },
        "elastic": {
            "x": 178.42577241899022,
            "r_t": 10.220571776104334,
            "rmax": 15.0,
            "M": 124630560.9785829,
        },
        "line": {
            "x": 206.60824041771326,
            "r_t": 6.78035102037585,
            "rmax": 15.0,
            "M": 124630560.9785829,
        },
    },
    {
        "id": "A3",
        "grade": "1.4462",
        "kind": "UNEQUAL_I",
        "dims": {"h": 300.0, "bt": 150.0, "tt": 14.0, "bb": 100.0, "tb": 10.0, "tw": 8.0},
        "orient": "large flange in compression",
        "plate": ("large compression flange outstand", 0.43, 71.0, 14.0),
        "lam": 0.3858769087968438,
        "ratio": 7.704143469741957,
        "alpha": 2.0,
        "depth": 300.0,
        "x_el": 121.57422758100981,
        "x_pl": 83.25000000000006,
        "wel": 413318.9622096174,
        "wpl": 562039.5,
        "eq": {
            "x": 97.19343823685526,
            "r_t": 16.07568244083248,
            "rmax": 16.07568244083248,
            "M": 283947604.8479188,
        },
        "mid": {
            "x": 102.41211379050493,
            "r_t": 14.863919578448662,
            "rmax": 14.863919578448662,
            "M": 279546488.2079823,
        },
        "elastic": {
            "x": 121.57422758100981,
            "r_t": 11.30681869641709,
            "rmax": 11.30681869641709,
            "M": 266543869.2005799,
        },
        "line": {
            "x": 96.80003374738018,
            "r_t": 16.17232590168674,
            "rmax": 16.17232590168674,
            "M": 284298232.5370409,
        },
    },
    {
        "id": "A4",
        "grade": "1.4462",
        "kind": "UNEQUAL_I",
        "dims": {"h": 300.0, "bt": 150.0, "tt": 14.0, "bb": 100.0, "tb": 10.0, "tw": 8.0},
        "orient": "small flange in compression",
        "plate": ("small compression flange outstand", 0.43, 46.0, 10.0),
        "lam": 0.3500066609368555,
        "ratio": 10.946248285594212,
        "alpha": 2.0,
        "depth": 300.0,
        "x_el": 178.42577241899022,
        "x_pl": 216.75000000000003,
        "wel": 413318.9622096174,
        "wpl": 562039.5,
        "eq": {
            "x": 206.13403305681072,
            "r_t": 4.984524702159949,
            "rmax": 10.946248285594212,
            "M": 265214298.4346247,
        },
        "mid": {
            "x": 197.58788620949514,
            "r_t": 5.673568590206022,
            "rmax": 10.946248285594212,
            "M": 265214298.4346247,
        },
        "elastic": {
            "x": 178.42577241899022,
            "r_t": 7.458461085464977,
            "rmax": 10.946248285594212,
            "M": 265214298.4346247,
        },
        "line": {
            "x": 206.70528949626436,
            "r_t": 4.94049797852406,
            "rmax": 10.946248285594212,
            "M": 265214298.4346247,
        },
    },
    {
        "id": "A5",
        "grade": "1.4301",
        "kind": "T",
        "dims": {"h": 70.0, "b": 150.0, "tf": 6.0, "tw": 6.0},
        "orient": "flange in compression",
        "plate": ("flange outstand", 0.43, 72.0, 6.0),
        "lam": 0.6237393082396302,
        "ratio": 1.3675046043114656,
        "alpha": 1.0,
        "depth": 70.0,
        "x_el": 13.467289719626166,
        "x_pl": 4.280000000000001,
        "wel": 8198.645065300048,
        "wpl": 14544.24,
        "eq": {
            "x": 4.825083275167314,
            "r_t": 18.471598027234975,
            "rmax": 18.471598027234975,
            "M": 3143222.747240497,
        },
        "mid": {
            "x": 8.873644859813083,
            "r_t": 9.42009438281083,
            "rmax": 9.42009438281083,
            "M": 2856306.8343287543,
        },
        "elastic": {
            "x": 13.467289719626166,
            "r_t": 5.740482547869575,
            "rmax": 5.740482547869575,
            "M": 2682855.435449253,
        },
    },
    {
        "id": "A6",
        "grade": "1.4301",
        "kind": "T",
        "dims": {"h": 70.0, "b": 150.0, "tf": 6.0, "tw": 6.0},
        "orient": "stem tip in compression",
        "plate": ("stem outstand", 0.43, 64.0, 6.0),
        "lam": 0.554434940657449,
        "ratio": 2.0896708188446396,
        "alpha": 1.0,
        "depth": 70.0,
        "x_el": 56.532710280373834,
        "x_pl": 65.72,
        "wel": 8198.645065300048,
        "wpl": 14544.239999999998,
        "eq": {
            "x": 58.686210539803795,
            "r_t": 0.40285606223439585,
            "rmax": 2.0896708188446396,
            "M": 2223858.0758671667,
        },
        "mid": {
            "x": 61.12635514018692,
            "r_t": 0.3033551841560928,
            "rmax": 2.0896708188446396,
            "M": 2223858.0758671667,
        },
        "elastic": {
            "x": 56.532710280373834,
            "r_t": 0.4978038766664118,
            "rmax": 2.0896708188446396,
            "M": 2223858.0758671667,
        },
    },
    {
        "id": "A7",
        "grade": "1.4462",
        "kind": "T",
        "dims": {"h": 70.0, "b": 150.0, "tf": 6.0, "tw": 6.0},
        "orient": "flange in compression",
        "plate": ("flange outstand", 0.43, 72.0, 6.0),
        "lam": 0.913060854617884,
        "ratio": 0.8314870400524838,
        "alpha": 1.0,
        "depth": 70.0,
        "x_el": 13.467289719626166,
        "x_pl": 4.280000000000001,
        "wel": 8198.645065300048,
        "wpl": 14544.24,
        "eq": {
            "x": 6.218278199174801,
            "r_t": 8.528675200903198,
            "rmax": 8.528675200903198,
            "M": 6183017.806645226,
        },
        "mid": {
            "x": 8.873644859813083,
            "r_t": 5.72772213759539,
            "rmax": 5.72772213759539,
            "M": 5834210.6558179865,
        },
        "elastic": {
            "x": 13.467289719626166,
            "r_t": 3.4903991015110862,
            "rmax": 3.4903991015110862,
            "M": 5383974.701421139,
        },
    },
    {
        "id": "A8",
        "grade": "1.4462",
        "kind": "T",
        "dims": {"h": 70.0, "b": 150.0, "tf": 6.0, "tw": 6.0},
        "orient": "stem tip in compression",
        "plate": ("stem outstand", 0.43, 64.0, 6.0),
        "lam": 0.8116096485492302,
        "ratio": 0.9009150744943497,
        "alpha": 1.0,
        "depth": 70.0,
        "x_el": 56.532710280373834,
        "x_pl": 65.72,
        "wel": 8198.645065300048,
        "wpl": 14544.239999999998,
        "eq": {
            "x": 56.532710280373834,
            "r_t": 0.21461706436540876,
            "rmax": 0.9009150744943497,
            "M": 3021661.198537169,
        },
        "mid": {
            "x": 56.532710280373834,
            "r_t": 0.21461706436540876,
            "rmax": 0.9009150744943497,
            "M": 3021661.198537169,
        },
        "elastic": {
            "x": 56.532710280373834,
            "r_t": 0.21461706436540876,
            "rmax": 0.9009150744943497,
            "M": 3021661.198537169,
        },
    },
    {
        "id": "A9",
        "grade": "1.4301",
        "kind": "T",
        "dims": {"h": 100.0, "b": 90.0, "tf": 8.0, "tw": 8.0},
        "orient": "flange in compression",
        "plate": ("flange outstand", 0.43, 41.0, 8.0),
        "lam": 0.2663886628940087,
        "ratio": 15.0,
        "alpha": 1.5,
        "depth": 100.0,
        "x_el": 29.27472527472527,
        "x_pl": 9.0,
        "wel": 20259.45390511705,
        "wpl": 36728.0,
        "eq": {
            "x": 19.68230657864192,
            "r_t": 61.21057999511661,
            "rmax": 61.21057999511661,
            "M": 10685493.66072267,
        },
        "mid": {
            "x": 19.137362637362635,
            "r_t": 63.38070628768305,
            "rmax": 63.38070628768305,
            "M": 10818476.113402719,
        },
        "elastic": {
            "x": 29.27472527472527,
            "r_t": 36.23873873873875,
            "rmax": 36.23873873873875,
            "M": 9151252.174801378,
        },
    },
    {
        "id": "A10",
        "grade": "1.4301",
        "kind": "T",
        "dims": {"h": 100.0, "b": 90.0, "tf": 8.0, "tw": 8.0},
        "orient": "stem tip in compression",
        "plate": ("stem outstand", 0.43, 92.0, 8.0),
        "lam": 0.5977501703963122,
        "ratio": 1.5939293137298716,
        "alpha": 1.5,
        "depth": 100.0,
        "x_el": 70.72527472527473,
        "x_pl": 91.0,
        "wel": 20259.45390511705,
        "wpl": 36728.0,
        "eq": {
            "x": 72.70999801109883,
            "r_t": 0.598244193806968,
            "rmax": 1.5939293137298716,
            "M": 5485662.979566875,
        },
        "mid": {
            "x": 80.86263736263737,
            "r_t": 0.3772274104587307,
            "rmax": 1.5939293137298716,
            "M": 5485662.979566875,
        },
        "elastic": {
            "x": 70.72527472527473,
            "r_t": 0.659761916062209,
            "rmax": 1.5939293137298716,
            "M": 5485662.979566875,
        },
    },
    {
        "id": "A11",
        "grade": "1.4462",
        "kind": "CHANNEL",
        "dims": {"h": 200.0, "b": 75.0, "tf": 10.0, "tw": 6.0},
        "orient": "back (web) in compression",
        "plate": ("web (internal, uniform)", 4.0, 180.0, 6.0),
        "lam": 0.7484175528879276,
        "ratio": 0.9476628673980194,
        "alpha": 1.0,
        "depth": 75.0,
        "x_el": 23.058139534883722,
        "x_pl": 10.500000000000007,
        "wel": 27987.662860980527,
        "wpl": 50805.0,
        "eq": {
            "x": 16.91986305585864,
            "r_t": 3.2530044087027323,
            "rmax": 3.2530044087027323,
            "M": 18463474.734720647,
        },
        "mid": {
            "x": 16.779069767441865,
            "r_t": 3.28825223635612,
            "rmax": 3.28825223635612,
            "M": 18502823.50106871,
        },
        "elastic": {
            "x": 23.058139534883722,
            "r_t": 2.1347503926711813,
            "rmax": 2.1347503926711813,
            "M": 16687829.97675489,
        },
    },
    {
        "id": "A12",
        "grade": "1.4462",
        "kind": "CHANNEL",
        "dims": {"h": 200.0, "b": 75.0, "tf": 10.0, "tw": 6.0},
        "orient": "flange tips in compression",
        "plate": ("flange outstands (tip free)", 0.43, 69.0, 10.0),
        "lam": 0.5250099914052833,
        "ratio": 2.542943799315363,
        "alpha": 1.0,
        "depth": 75.0,
        "x_el": 51.94186046511628,
        "x_pl": 64.5,
        "wel": 27987.662860980527,
        "wpl": 50805.0,
        "eq": {
            "x": 56.381362111714836,
            "r_t": 0.8397482429725714,
            "rmax": 2.542943799315363,
            "M": 17489195.71827895,
        },
        "mid": {
            "x": 58.22093023255814,
            "r_t": 0.7328675658901675,
            "rmax": 2.542943799315363,
            "M": 17489195.71827895,
        },
        "elastic": {
            "x": 51.94186046511628,
            "r_t": 1.1288689397900975,
            "rmax": 2.542943799315363,
            "M": 17489195.71827895,
        },
    },
    {
        "id": "A13",
        "grade": "1.4301",
        "kind": "CHANNEL",
        "dims": {"h": 150.0, "b": 100.0, "tf": 10.0, "tw": 8.0},
        "orient": "back (web) in compression",
        "plate": ("web (internal, uniform)", 4.0, 130.0, 8.0),
        "lam": 0.2769360322741479,
        "ratio": 15.0,
        "alpha": 1.5,
        "depth": 100.0,
        "x_el": 34.26315789473684,
        "x_pl": 24.000000000000007,
        "wel": 47462.01227648787,
        "wpl": 84320.0,
        "eq": {
            "x": 28.05264600105471,
            "r_t": 38.470891834716895,
            "rmax": 38.470891834716895,
            "M": 21433694.329235483,
        },
        "mid": {
            "x": 29.131578947368425,
            "r_t": 36.49051490514904,
            "rmax": 36.49051490514904,
            "M": 21147676.91608266,
        },
        "elastic": {
            "x": 34.26315789473684,
            "r_t": 28.778801843317968,
            "rmax": 28.778801843317968,
            "M": 20029725.29514499,
        },
    },
    {
        "id": "A14",
        "grade": "1.4301",
        "kind": "CHANNEL",
        "dims": {"h": 150.0, "b": 100.0, "tf": 10.0, "tw": 8.0},
        "orient": "flange tips in compression",
        "plate": ("flange outstands (tip free)", 0.43, 92.0, 10.0),
        "lam": 0.4782001363170498,
        "ratio": 3.5591402714049147,
        "alpha": 1.5,
        "depth": 100.0,
        "x_el": 65.73684210526315,
        "x_pl": 76.0,
        "wel": 47462.01227648787,
        "wpl": 84320.0,
        "eq": {
            "x": 74.54324574698842,
            "r_t": 1.2154576626389026,
            "rmax": 3.5591402714049147,
            "M": 15415966.373460148,
        },
        "mid": {
            "x": 70.86842105263158,
            "r_t": 1.4630405794449466,
            "rmax": 3.5591402714049147,
            "M": 15415966.373460148,
        },
        "elastic": {
            "x": 65.73684210526315,
            "r_t": 1.8550843208043235,
            "rmax": 3.5591402714049147,
            "M": 15415966.373460148,
        },
    },
    {
        "id": "A15",
        "grade": "1.4301",
        "kind": "T",
        "dims": {"h": 70.0, "b": 100.0, "tf": 10.0, "tw": 8.0},
        "orient": "flange in compression",
        "plate": ("flange outstand", 0.43, 46.0, 10.0),
        "lam": 0.2391000681585249,
        "ratio": 15.0,
        "alpha": 1.0,
        "depth": 70.0,
        "x_el": 16.351351351351354,
        "x_pl": 7.400000000000006,
        "wel": 10245.004198152814,
        "wpl": 18724.0,
        "eq": {
            "x": 8.894352286427978,
            "r_t": 103.05244116563838,
            "rmax": 103.05244116563838,
            "M": 6713327.231979178,
        },
        "mid": {
            "x": 11.87567567567568,
            "r_t": 73.41602184797448,
            "rmax": 73.41602184797448,
            "M": 5790921.12659653,
        },
        "elastic": {
            "x": 16.351351351351354,
            "r_t": 49.21487603305784,
            "rmax": 49.21487603305784,
            "M": 5032018.567709208,
        },
    },
]

SYM_OK = [c for c in SYM if not c["refused"]]
SYM_REFUSED = [c for c in SYM if c["refused"]]
ASYM_TEMPLATE = [c for c in ASYM if c["kind"] != "UNEQUAL_I"]
ASYM_UNEQUAL = [c for c in ASYM if c["kind"] == "UNEQUAL_I"]


def _ids(cases: list[dict[str, Any]]) -> list[str]:
    return [c["id"] for c in cases]


def _model(grade: str) -> CSMBilinearModel:
    return CSMBilinearModel(S.build_material(S.MaterialForm(designation=grade, elastic_modulus=E)))


def _axis(case: dict[str, Any]) -> BendingAxis | None:
    return {None: None, "major": BendingAxis.MAJOR, "minor": BendingAxis.MINOR}[case["axis"]]


def _template(case: dict[str, Any]) -> tuple[SectionType, S.GeometryForm]:
    d, shape, minor = case["dims"], case["shape"], case["axis"] == "minor"
    kind = S.GeometryKind.TEMPLATE
    if shape == "I":
        return SectionType.I_SECTION, S.GeometryForm(
            kind, shape=SectionType.I_SECTION, fabrication=Fabrication.WELDED,
            h=d["h"], b=d["b"], tw=d["tw"], tf=d["tf"], s=0.0,
            k_sigma={WEB: 23.9, FLANGE: 0.43},
        )  # fmt: skip
    if shape == "RHS":
        k = {WEB: 4.0, FLANGE: 23.9} if minor else {WEB: 23.9, FLANGE: 4.0}
        return SectionType.RHS, S.GeometryForm(
            kind, shape=SectionType.RHS, h=d["H"], b=d["B"], t=d["t"], r_o=0.0, k_sigma=k
        )  # fmt: skip
    if shape == "CHANNEL":
        return SectionType.CHANNEL, S.GeometryForm(
            kind, shape=SectionType.CHANNEL, fabrication=Fabrication.WELDED,
            h=d["h"], b=d["b"], tw=d["tw"], tf=d["tf"], s=0.0,
            k_sigma={WEB: 23.9, FLANGE: 0.43},
        )  # fmt: skip
    if shape == "T":
        return SectionType.T_SECTION, S.GeometryForm(
            kind, shape=SectionType.T_SECTION, fabrication=Fabrication.WELDED,
            h=d["h"], b=d["b"], tw=d["tw"], tf=d["tf"], s=0.0, c_stem=d["h"] - d["tf"],
            k_sigma={FLANGE: 0.43, STEM: 0.43},
        )  # fmt: skip
    return SectionType.CHS, S.GeometryForm(kind, shape=SectionType.CHS, d=d["d"], t=d["t"])


def _plate_geometry(case: dict[str, Any]) -> S.GeometryForm:
    if case["shape"] == "CHS":
        return S.GeometryForm(S.GeometryKind.CHS, d=case["dims"]["d"], t=case["dims"]["t"])
    plates = tuple(S.PlateForm(lab, b, t, k) for lab, k, b, t in case["plates"])
    return S.GeometryForm(S.GeometryKind.PLATES, plates=plates)


def _section_type(case: dict[str, Any]) -> SectionType:
    return _template(case)[0]


def _template_form(case: dict[str, Any], lam_lt: float) -> S.BendingForm:
    section_type, geometry = _template(case)
    deformation = S.DeformationForm(geometry, OMEGA, NU)
    # W_el and W_pl left out: the engine takes them from the template (sharp corners)
    return S.BendingForm(deformation, section_type, _axis(case), None, None, GAMMA, lam_lt)


def _plate_form(case: dict[str, Any], lam_lt: float, m_c_rd: float | None = None) -> S.BendingForm:
    deformation = S.DeformationForm(_plate_geometry(case), OMEGA, NU)
    return S.BendingForm(
        deformation, _section_type(case), _axis(case), case["wel"], case["wpl"], GAMMA, lam_lt,
        m_c_rd=m_c_rd,
    )  # fmt: skip


def _expect_b18(case: dict[str, Any]) -> float | None:
    """Hand design value at lambda_LT = 0.3: B.18, or None where M_csm,c,Rd is not above M_c,Rd."""
    return case["lt"]["0.3"] if case["m_csm"] > case["m_c"] else None


# --- B.6.3.2 with lambda_LT = 0.1: B.5 slenderness, strain limit, Table B.2, B.19 / B.20 -------


def _check_b6(case: dict[str, Any], out: S.BendingOutcome, with_label: bool) -> None:
    fy = FY[case["grade"]]
    d = out.deformation
    assert d.slenderness.slenderness == pytest.approx(case["lam"], rel=REL)
    if with_label and case["gov"]:
        assert d.slenderness.governing_label == case["gov"]
    cap = d.capacity
    assert cap.raw_ratio == pytest.approx(case["raw"], rel=REL)
    assert cap.strain_ratio == pytest.approx(case["ratio"], rel=REL)
    assert cap.capped is (case["cap"] is not None)
    if case["cap"] == "omega":
        assert cap.cap_source is CapSource.OMEGA
    if case["cap"] == "c1":
        assert cap.cap_source is CapSource.MATERIAL_DUCTILITY
    r = out.result
    assert r.formula.value == ("B.19" if case["ratio"] < 1 else "B.20")
    assert r.alpha == case["alpha"]
    assert out.w_el == pytest.approx(case["wel"], rel=REL)
    assert out.w_pl == pytest.approx(case["wpl"], rel=REL)
    assert r.elastic_moment == pytest.approx(case["wel"] * fy / GAMMA, rel=REL)
    assert r.plastic_moment == pytest.approx(case["wpl"] * fy / GAMMA, rel=REL)
    assert r.resistance == pytest.approx(case["m_csm"], rel=REL)
    assert r.design_resistance == pytest.approx(case["lt"]["0.1"], rel=REL)


@pytest.mark.parametrize("case", SYM_OK, ids=_ids(SYM_OK))
def test_b19_b20_template_route(case: dict[str, Any]) -> None:
    _check_b6(case, S.run_bending(_model(case["grade"]), _template_form(case, 0.1)), True)


@pytest.mark.parametrize("case", SYM_OK, ids=_ids(SYM_OK))
def test_b19_b20_plate_route_with_typed_moduli(case: dict[str, Any]) -> None:
    _check_b6(case, S.run_bending(_model(case["grade"]), _plate_form(case, 0.1)), False)


def test_governing_plate_is_the_web_in_s1_s4_s8_and_the_flange_elsewhere() -> None:
    """S1: web 0.23356 against flange 0.23065 (1 % apart); S4, S8 web; S9 the full-height wall."""
    labels = {c["id"]: c["gov"] for c in SYM_OK if c["gov"]}
    assert [i for i, g in labels.items() if g == "web"] == ["S1", "S4", "S8", "S9"]


# --- B.6.3.1: the lambda_LT gate and Formula B.18 -----------------------------------------------


@pytest.mark.parametrize("case", SYM_OK, ids=_ids(SYM_OK))
def test_b18_with_m_c_rd_computed_from_8_2_4(case: dict[str, Any]) -> None:
    expected = _expect_b18(case)
    model, form = _model(case["grade"]), _template_form(case, 0.3)
    if expected is None:
        with pytest.raises(NotApplicableError, match="not greater than"):
            S.run_bending(model, form)
        return
    out = S.run_bending(model, form)
    assert out.m_c_rd_computed is not None
    assert out.m_c_rd_computed.section_class == case["cls"]
    assert out.result.design_resistance == pytest.approx(expected, rel=REL_EFF)
    assert out.result.m_c_rd == pytest.approx(case["m_c"], rel=REL_EFF)
    assert out.result.resistance == pytest.approx(case["m_csm"], rel=REL)


@pytest.mark.parametrize("case", SYM_OK, ids=_ids(SYM_OK))
def test_b18_with_typed_m_c_rd(case: dict[str, Any]) -> None:
    expected = _expect_b18(case)
    model, form = _model(case["grade"]), _plate_form(case, 0.3, m_c_rd=case["m_c"])
    if expected is None:
        with pytest.raises(NotApplicableError, match="not greater than"):
            S.run_bending(model, form)
        return
    out = S.run_bending(model, form)
    assert out.result.interpolated_resistance == pytest.approx(expected, rel=REL)


@pytest.mark.parametrize("lam_lt", [0.2, 0.4])
def test_the_gate_limits_are_inclusive(lam_lt: float) -> None:
    """lambda_LT = 0.2 is B.19/B.20 (no B.18); lambda_LT = 0.4 is B.18 and gives M_c,Rd exactly."""
    case = SYM_OK[0]  # S1
    out = S.run_bending(_model(case["grade"]), _template_form(case, lam_lt))
    if lam_lt == 0.2:
        assert out.result.interpolated_resistance is None
        assert out.result.design_resistance == pytest.approx(case["m_csm"], rel=REL)
    else:
        assert out.result.interpolated_resistance == pytest.approx(case["m_c"], rel=REL)


@pytest.mark.parametrize("case", SYM_OK, ids=_ids(SYM_OK))
def test_above_0_4_the_csm_is_refused(case: dict[str, Any]) -> None:
    """Hand reading: M_c,Rd (8.2.4). Engine: no CSM resistance, 'use 8.2.4' (same outcome)."""
    with pytest.raises(NotApplicableError, match=r"above 0\.4"):
        S.run_bending(_model(case["grade"]), _template_form(case, 0.5))


def _mc(case: dict[str, Any]) -> Any:
    _, geometry = _template(case)
    return computed_m_c_rd(
        S.build_template(geometry),
        f_y=FY[case["grade"]],
        gamma_m0=GAMMA,
        about="z" if case["axis"] == "minor" else "y",
        w_el=case["wel"],
        w_pl=case["wpl"],
    )


# M_c,Rd of 8.2.4: id, class, hand value (N mm), tolerance. S10 Step 1 used psi = -1 for the web.
_MC_CASES = [
    pytest.param(c["id"], c["cls"], c["m_c"], REL_EFF if c["id"] == "S4" else REL, id=c["id"])
    for c in SYM_OK
    if c["id"] != "S10"
] + [
    pytest.param(
        "S10",
        4,
        40_694_209.0,
        REL,
        marks=pytest.mark.xfail(
            strict=True,
            reason="Step 1 web psi = -1 gives 40.694 kNm, engine iterates psi on the effective "
            "section (40.120): EN 1993-1-4 8.2.2(5) with EN 1993-1-5 4.4",
        ),
        id="S10-step1",
    ),
    pytest.param("S10", 4, 40_120_700.0, REL, id="S10-iterated"),
    pytest.param("S4", 4, 449_352_000.0, REL, id="S4-iterated"),
]


@pytest.mark.parametrize(("case_id", "section_class", "expected", "rel"), _MC_CASES)
def test_m_c_rd_of_8_2_4_class_and_resistance(
    case_id: str, section_class: int, expected: float, rel: float
) -> None:
    case = next(c for c in SYM_OK if c["id"] == case_id)
    computed = _mc(case)
    assert computed.section_class == section_class
    assert computed.value == pytest.approx(expected, rel=rel)


# --- refusals above the B.5 slenderness limits ----------------------------------------------


@pytest.mark.parametrize("case", SYM_REFUSED, ids=_ids(SYM_REFUSED))
def test_refused_above_the_slenderness_limit_template_route(case: dict[str, Any]) -> None:
    with pytest.raises(NotApplicableError, match="too slender"):
        S.run_bending(_model(case["grade"]), _template_form(case, 0.1))


def test_refused_chs_above_0_60_plate_route() -> None:
    case = next(c for c in SYM_REFUSED if c["shape"] == "CHS")
    assert case["lam"] == pytest.approx(0.7468, rel=1e-3)
    form = S.BendingForm(
        S.DeformationForm(_plate_geometry(case), OMEGA, NU), SectionType.CHS, None,
        89_000.0, 89_401.0, GAMMA, 0.1,
    )  # fmt: skip
    with pytest.raises(NotApplicableError, match="too slender"):
        S.run_bending(_model(case["grade"]), form)


# --- B.6.3.3: an axis that is not one of symmetry ------------------------------------------------


def _neutral_axis(case: dict[str, Any], method: DesignAxisMethod) -> NeutralAxisInput:
    h = case["depth"]
    return NeutralAxisInput(h, h - case["x_el"], method, h - case["x_pl"])


def _template_asym_form(case: dict[str, Any], method: DesignAxisMethod) -> S.BendingForm:
    d, k = case["dims"], case["plate"][1]
    kind = S.GeometryKind.TEMPLATE
    if case["kind"] == "T":
        flange_in_compression = case["orient"].startswith("flange")
        geometry = S.GeometryForm(
            kind, shape=SectionType.T_SECTION, fabrication=Fabrication.WELDED,
            h=d["h"], b=d["b"], tw=d["tw"], tf=d["tf"], s=0.0, c_stem=d["h"] - d["tf"],
            k_sigma={FLANGE: k, STEM: BIG} if flange_in_compression else {FLANGE: BIG, STEM: k},
        )  # fmt: skip
        section_type, axis = SectionType.T_SECTION, BendingAxis.MAJOR
        hogging = not flange_in_compression  # the template draws the flange at the top
    else:
        back_in_compression = case["orient"].startswith("back")
        geometry = S.GeometryForm(
            kind, shape=SectionType.CHANNEL, fabrication=Fabrication.WELDED,
            h=d["h"], b=d["b"], tw=d["tw"], tf=d["tf"], s=0.0,
            k_sigma={WEB: k, FLANGE: BIG} if back_in_compression else {WEB: BIG, FLANGE: k},
        )  # fmt: skip
        section_type, axis = SectionType.CHANNEL, BendingAxis.MINOR
        hogging = (
            not back_in_compression
        )  # the template draws the web at y = 0, compression there when sagging
    return S.BendingForm(
        S.DeformationForm(geometry, OMEGA, NU), section_type, axis, None, None, GAMMA, 0.1,
        neutral_axis=_neutral_axis(case, method), hogging=hogging,
    )  # fmt: skip


def _unequal_drawing(case: dict[str, Any]) -> tuple[tuple[CustomNode, ...], tuple[CustomLink, ...]]:
    d = case["dims"]
    h, tw = d["h"], d["tw"]
    large_on_top = case["orient"].startswith("large")
    top_b, top_t, bot_b, bot_t = (
        (d["bt"], d["tt"], d["bb"], d["tb"])
        if large_on_top
        else (d["bb"], d["tb"], d["bt"], d["tt"])
    )
    points = [
        (0.0, bot_t / 2), (-bot_b / 2, bot_t / 2), (bot_b / 2, bot_t / 2),
        (0.0, h - top_t / 2), (-top_b / 2, h - top_t / 2), (top_b / 2, h - top_t / 2),
    ]  # fmt: skip
    nodes = tuple(CustomNode(i, x, y) for i, (x, y) in enumerate(points, start=1))
    links = (
        CustomLink(1, 4, tw), CustomLink(2, 1, bot_t), CustomLink(1, 3, bot_t),
        CustomLink(5, 4, top_t), CustomLink(4, 6, top_t),
    )  # fmt: skip
    return nodes, links


def _unequal_form(case: dict[str, Any], method: DesignAxisMethod, drawn: bool) -> S.BendingForm:
    label, k, b, t = case["plate"]
    geometry = S.GeometryForm(S.GeometryKind.PLATES, plates=(S.PlateForm(label, b, t, k),))
    kw: dict[str, Any] = {}
    if drawn:
        kw["custom_nodes"], kw["custom_links"] = _unequal_drawing(case)
    return S.BendingForm(
        S.DeformationForm(geometry, OMEGA, NU), SectionType.I_SECTION, BendingAxis.MAJOR,
        case["wel"], case["wpl"], GAMMA, 0.1,
        neutral_axis=_neutral_axis(case, method), symmetric_about_axis=False, **kw,
    )  # fmt: skip


def _check_b633(
    case: dict[str, Any], out: S.BendingOutcome, hand: dict[str, float], rel: float, midway: bool
) -> None:
    r, ms = out.result, out.result.max_strain
    assert ms is not None
    assert out.deformation.slenderness.slenderness == pytest.approx(case["lam"], rel=REL)
    assert out.deformation.capacity.strain_ratio == pytest.approx(case["ratio"], rel=REL)
    assert r.alpha == case["alpha"]
    assert out.w_el == pytest.approx(case["wel"], rel=REL)
    # the elastic step: eps_csm,t from the elastic axis, eps_csm,max
    assert ms.elastic_tension_ratio == pytest.approx(case["elastic"]["r_t"], rel=REL)
    elastic_max = case["elastic"]["rmax"]
    assert ms.recalculated is (elastic_max > 1.0)
    if ms.recalculated:
        assert ms.depth - ms.design_axis == pytest.approx(hand["x"], rel=rel)
    else:
        assert ms.design_axis == pytest.approx(ms.elastic_axis)
    assert ms.tension_ratio == pytest.approx(hand["r_t"], rel=rel)
    assert ms.max_ratio == pytest.approx(hand["rmax"], rel=rel)
    assert r.formula.value == ("B.19" if hand["rmax"] < 1 else "B.20")
    assert r.resistance == pytest.approx(hand["M"], rel=rel)
    assert midway or ms.method is DesignAxisMethod.EQUILIBRIUM


@pytest.mark.parametrize("case", ASYM_TEMPLATE, ids=_ids(ASYM_TEMPLATE))
def test_b633_equilibrium_axis_template_route(case: dict[str, Any]) -> None:
    form = _template_asym_form(case, DesignAxisMethod.EQUILIBRIUM)
    out = S.run_bending(_model(case["grade"]), form)
    _check_b633(case, out, case["eq"], REL, False)


@pytest.mark.parametrize("case", ASYM_TEMPLATE, ids=_ids(ASYM_TEMPLATE))
def test_b633_mid_distance_approximation_template_route(case: dict[str, Any]) -> None:
    form = _template_asym_form(case, DesignAxisMethod.MIDWAY)
    out = S.run_bending(_model(case["grade"]), form)
    _check_b633(case, out, case["mid"], REL, True)


@pytest.mark.parametrize("case", ASYM_UNEQUAL, ids=_ids(ASYM_UNEQUAL))
def test_b633_unequal_flange_i_mid_distance_typed_plate(case: dict[str, Any]) -> None:
    out = S.run_bending(_model(case["grade"]), _unequal_form(case, DesignAxisMethod.MIDWAY, False))
    _check_b633(case, out, case["mid"], REL, True)


@pytest.mark.parametrize("case", ASYM_UNEQUAL, ids=_ids(ASYM_UNEQUAL))
def test_b633_unequal_flange_i_equilibrium_on_the_drawn_line_model(case: dict[str, Any]) -> None:
    """The drawn section is the engine's thin-walled line model (links overlap at the web), so
    the hand number is the equilibrium axis of that model (length x thickness, overlap counted)."""
    out = S.run_bending(
        _model(case["grade"]), _unequal_form(case, DesignAxisMethod.EQUILIBRIUM, True)
    )
    _check_b633(case, out, case["line"], REL, False)


@pytest.mark.parametrize("case", ASYM_UNEQUAL, ids=_ids(ASYM_UNEQUAL))
def test_b633_unequal_flange_i_equilibrium_line_model_vs_exact_rectangles(
    case: dict[str, Any],
) -> None:
    """The overlap counted twice moves the axis by 0.3 to 0.6 % of its depth, the tensile strain by
    up to 0.9 % and the moment by 0.1 %: the moment and the axis stay inside the brief's 0.5 %."""
    out = S.run_bending(
        _model(case["grade"]), _unequal_form(case, DesignAxisMethod.EQUILIBRIUM, True)
    )
    ms = out.result.max_strain
    assert ms is not None
    assert ms.depth - ms.design_axis == pytest.approx(case["eq"]["x"], rel=REL_EFF)
    assert ms.tension_ratio == pytest.approx(case["eq"]["r_t"], rel=1e-2)
    assert out.result.resistance == pytest.approx(case["eq"]["M"], rel=REL_EFF)


def test_b633_tension_strain_beyond_the_material_caps_is_not_capped() -> None:
    """A15, T with the flange in compression: eps_csm,t/eps_y = 103 on the equilibrium axis, above
    C1 eps_u/eps_y = 55.2 and above 15. B.6.3.3(2) states no cap, and the engine adds none."""
    case = next(c for c in ASYM_TEMPLATE if c["id"] == "A15")
    out = S.run_bending(
        _model(case["grade"]), _template_asym_form(case, DesignAxisMethod.EQUILIBRIUM)
    )
    ms = out.result.max_strain
    assert ms is not None
    assert ms.tension_ratio == pytest.approx(103.0524, rel=1e-5)
    assert ms.tension_ratio > 55.238 > 15.0
    assert out.result.resistance == pytest.approx(case["eq"]["M"], rel=REL)


def test_the_recalculation_is_skipped_when_the_elastic_axis_stays_below_yield() -> None:
    """A8: eps_csm,max/eps_y = 0.9009 on the elastic axis, B.19, no recalculation (B.6.3.3(3))."""
    case = next(c for c in ASYM_TEMPLATE if c["id"] == "A8")
    for method in DesignAxisMethod:
        out = S.run_bending(_model(case["grade"]), _template_asym_form(case, method))
        ms = out.result.max_strain
        assert ms is not None and ms.recalculated is False
        assert out.result.formula.value == "B.19"
        assert out.result.resistance == pytest.approx(case["eq"]["M"], rel=REL)


def test_slender_flange_in_compression_switches_from_b19_to_b20_after_the_recalculation() -> None:
    """A7: eps_csm/eps_y = 0.83 (B.6, slender) but the tension fibre exceeds yield, the axis
    moves, and eps_csm,max/eps_y = 8.53 puts the section on B.20."""
    case = next(c for c in ASYM_TEMPLATE if c["id"] == "A7")
    out = S.run_bending(
        _model(case["grade"]), _template_asym_form(case, DesignAxisMethod.EQUILIBRIUM)
    )
    assert out.result.strain_ratio < 1 < out.result.design_strain_ratio
    assert out.result.formula.value == "B.20"
    assert math.isclose(out.result.design_strain_ratio, case["eq"]["rmax"], rel_tol=REL)
