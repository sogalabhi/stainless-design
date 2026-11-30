"""Average strengths f_ya and f_ua of cold-formed sections: EN 1993-1-4:2025, 5.1.2.3.

Tables 5.3 (f_ya) and 5.4 (f_ua).

B.3(3) lets f_ya and f_ua replace f_y and f_u in the CSM. 5.1.2.3(1) allows them for the strength
gained while the section is formed, except for material in the cold worked conditions CP350 and
CP500 (Table 5.2). 5.1.2.3(2) gives the rules for three products only:

* press braked sections (any open section formed by press braking): the corners are enhanced, the
  flats keep f_y;
* cold-formed rectangular hollow sections: corners and flats are enhanced;
* cold-formed circular hollow sections: the whole wall.

Hot rolled and welded sections, and structural hollow sections that are not cold-formed, have no
rule here: nothing is enhanced for them.

Inputs, all typed (nothing is assumed): the basic f_y and f_u (a Table 5.1 grade or typed values),
E, the product and its dimensions (t, the internal bend radius r, the number of 90 degree corners
n_c of a press braked section, the gross area A, b and h of an RHS, d of a CHS), and the elongation
after fracture from the product standard. The elongation caps the ultimate strain (epsilon_u <=
epsilon_f of Table 5.3); the standard writes epsilon_f for it and also for the strain induced in the
flat faces of an RHS, so this module calls the elongation epsilon_fr. The standard allows r = 2 t
when r is not known: that is an explicit choice (`bend_radius_as_2t`), never a default. The
parameters printed in the tables (0,85; 0,002; 900; the constants of Table 5.4 ...) are data in
``data/cold_formed_strength.json``.

Not part of 5.1.2.3 but stated beside it (5.1.2.1(2)): the enhancement is not used for members that
are heat treated, and within 50 mm of a weld the nominal values apply unless testing justifies
more. Both are reported in the notes; the tool cannot see them.

Units: N, mm, N/mm2.
"""

import math
from dataclasses import dataclass
from enum import Enum

from stainless_csm.core import units
from stainless_csm.core.enums import StainlessFamily
from stainless_csm.core.errors import InvalidMaterialError, InvalidSectionError, MissingInputError
from stainless_csm.core.latex import tex
from stainless_csm.core.trace import CalcStep, Source, SourceKind, user_input
from stainless_csm.data.repository import cold_formed_parameters

CLAUSE = "5.1.2.3"
TABLE_53 = "Table 5.3"
TABLE_54 = "Table 5.4"
_STRESS = r"\,\mathrm{N/mm^2}"

CITATION_53 = "EN 1993-1-4:2025, 5.1.2.3, Table 5.3"
CITATION_54 = "EN 1993-1-4:2025, 5.1.2.3, Table 5.4"

NOTES = (
    "5.1.2.1(2): the enhancement from cold working is not used for members that are heat "
    "treated, and within 50 mm of a weld the cross-sectional resistance is based on the nominal "
    "f_y and f_u unless testing of the full cross-section justifies more. The tool cannot see "
    "either.",
    "5.1.2.3(1): not for material in the cold worked conditions CP350 and CP500 (Table 5.2).",
)


class ColdFormedProduct(Enum):
    """The three products 5.1.2.3(2) gives rules for (Table 5.3 columns)."""

    PRESS_BRAKED = "press braked section"
    RHS = "cold-formed rectangular hollow section"
    CHS = "cold-formed circular hollow section"


@dataclass(frozen=True)
class ColdFormedInput:
    """The basic material and the product, typed. Which fields are needed depends on `product`."""

    product: ColdFormedProduct
    family: StainlessFamily
    fy: float  # basic material, N/mm2 (5.1.2.1(1))
    fu: float
    elastic_modulus: float
    thickness: float  # t, mm
    elongation_after_fracture: float | None  # epsilon_f of the product standard (fraction, 0.45)
    area: float | None = None  # A, gross area [mm2]: press braked sections and RHS
    corner_radius: float | None = None  # r, internal bend radius [mm]: press braked sections, RHS
    bend_radius_as_2t: bool = False  # Table 5.3: r may be taken as 2 t if not known
    corners: int | None = None  # n_c, 90 degree corners: press braked sections
    b: float | None = None  # RHS outer width [mm]
    h: float | None = None  # RHS outer depth [mm]
    d: float | None = None  # CHS outer diameter [mm]
    basic_source: Source | None = None  # where f_y and f_u came from (Table 5.1 or typed)


@dataclass(frozen=True)
class ColdFormedResult:
    fya: float
    fua: float
    steps: tuple[CalcStep, ...]
    notes: tuple[str, ...]
    product: ColdFormedProduct
    corner_area: float | None = None  # A_c, mm2 (press braked sections and RHS)


def _positive(name: str, value: float | None) -> float:
    if value is None:
        raise MissingInputError(f"5.1.2.3: please give {name}.", (name,))
    if not math.isfinite(value) or value <= 0:
        raise InvalidSectionError(f"5.1.2.3: {name} must be a positive number, got {value!r}.")
    return float(value)


def _step(
    symbol: str,
    description: str,
    clause: str,
    formula: str,
    substituted: str,
    value: float,
    unit: str,
    latex: str,
    source: Source,
) -> CalcStep:
    return CalcStep(symbol, description, clause, formula, substituted, value, unit, latex, source)


def _clip(value: float, low: float, high: float) -> float:
    return min(max(value, low), high)


def average_strengths(data: ColdFormedInput) -> ColdFormedResult:
    """f_ya of Table 5.3 and f_ua of Table 5.4, with the working. Raises a CSMError for gaps."""
    params = cold_formed_parameters()
    fy = _positive("f_y", data.fy)
    fu = _positive("f_u", data.fu)
    e = _positive("E", data.elastic_modulus)
    t = _positive("t", data.thickness)
    if fu <= fy:
        raise InvalidMaterialError(f"5.1.2.3: f_u ({fu:g}) must be greater than f_y ({fy:g}).")
    elongation = _positive(
        "the elongation after fracture ε_fr (product standard)", data.elongation_after_fracture
    )
    family, product = data.family, data.product
    k85 = params.enhancement_factor
    dimless = units.DIMENSIONLESS
    basic = data.basic_source or user_input("Entered by the user: the basic material (5.1.2.1(1))")
    typed = user_input()
    steps: list[CalcStep] = [
        _step(
            "f_y [basic]",
            "yield strength of the basic material (5.1.2.1(1))",
            "input",
            f"{fy:g}",
            f"{fy:g}",
            fy,
            units.STRESS,
            tex(r"f_y = <v>" + _STRESS, v=fy),
            basic,
        ),
        _step(
            "f_u [basic]",
            "ultimate tensile strength of the basic material (5.1.2.1(1))",
            "input",
            f"{fu:g}",
            f"{fu:g}",
            fu,
            units.STRESS,
            tex(r"f_u = <v>" + _STRESS, v=fu),
            basic,
        ),
    ]
    p02 = params.proof_strain_offset + fy / e
    steps.append(
        _step(
            "ε_p0.2",
            "strain at the 0,2 % proof strength",
            f"{CLAUSE}, {TABLE_53}",
            "0,002 + f_y / E",
            f"{params.proof_strain_offset:g} + {fy:g} / {e:g}",
            p02,
            dimless,
            tex(
                r"\varepsilon_{p0.2} = 0.002 + \frac{f_y}{E} = 0.002 + \frac{<fy>}{<e>} = <v>",
                fy=fy,
                e=e,
                v=p02,
            ),
            Source(SourceKind.CODE, CITATION_53),
        )
    )
    eps_u = params.ultimate_strain_factor[family] * (1 - fy / fu)
    uncapped = eps_u
    eps_u = min(eps_u, elongation)
    rule = (
        "ε_u = 1 − f_y/f_u" if family is not StainlessFamily.FERRITIC else "ε_u = 0,6 (1 − f_y/f_u)"
    )
    steps.append(
        _step(
            "ε_fr",
            "elongation after fracture, from the product standard (typed)",
            "input",
            f"{elongation:g}",
            f"{elongation:g}",
            elongation,
            dimless,
            tex(r"\varepsilon_{fr} = <v>\quad(\text{input})", v=elongation),
            typed,
        )
    )
    steps.append(
        _step(
            "ε_u,cf",
            f"ultimate strain, {family.value}: {rule}, but not more than the elongation ε_fr",
            f"{CLAUSE}, {TABLE_53}",
            f"min({rule.split('= ')[1]} ; ε_fr)",
            f"min({params.ultimate_strain_factor[family]:g} × (1 − {fy:g} / {fu:g}) ; "
            f"{elongation:g})",
            eps_u,
            dimless,
            tex(
                r"\varepsilon_u = \min\left(<k>\left(1 - \frac{f_y}{f_u}\right);\ "
                r"\varepsilon_{fr}\right) = \min(<a>;\ <b>) = <v>",
                k=params.ultimate_strain_factor[family],
                a=uncapped,
                b=elongation,
                v=eps_u,
            ),
            Source(SourceKind.CODE, CITATION_53),
        )
    )
    if p02 >= eps_u:
        raise InvalidMaterialError(
            f"5.1.2.3: ε_p0,2 = {p02:.4g} is not below ε_u = {eps_u:.4g}, so n_p is undefined. "
            "Check f_y, f_u, E and the elongation after fracture."
        )
    n_p = math.log(fy / fu) / math.log(p02 / eps_u)
    steps.append(
        _step(
            "n_p",
            "strain hardening exponent of the enhancement",
            f"{CLAUSE}, {TABLE_53}",
            "ln(f_y / f_u) / ln(ε_p0,2 / ε_u)",
            f"ln({fy:g} / {fu:g}) / ln({p02:.6g} / {eps_u:.6g})",
            n_p,
            dimless,
            tex(
                r"n_p = \frac{\ln(f_y/f_u)}{\ln(\varepsilon_{p0.2}/\varepsilon_u)} = "
                r"\frac{\ln(<fy>/<fu>)}{\ln(<p>/<u>)} = <v>",
                fy=fy,
                fu=fu,
                p=p02,
                u=eps_u,
                v=n_p,
            ),
            Source(SourceKind.CODE, CITATION_53),
        )
    )

    def enhanced(symbol: str, description: str, strain: float) -> CalcStep:
        raw = k85 * fy * (strain / p02 + 1) ** n_p
        value = _clip(raw, fy, fu)
        capped = "" if value == raw else f", limited to f_y ≤ {symbol} ≤ f_u"
        return _step(
            symbol,
            f"{description}{capped}",
            f"{CLAUSE}, {TABLE_53}",
            "0,85 f_y (ε / ε_p0,2 + 1)^n_p, f_y ≤ result ≤ f_u",
            f"{k85:g} × {fy:g} × ({strain:.6g} / {p02:.6g} + 1)^{n_p:.6g} = {raw:.6g}",
            value,
            units.STRESS,
            tex(
                symbol_tex(symbol)
                + r" = 0.85 f_y\left(\frac{\varepsilon}{\varepsilon_{p0.2}} + 1\right)^{n_p} = "
                r"0.85 \times <fy> \left(\frac{<s>}{<p>} + 1\right)^{<n>} = <r>"
                + _STRESS
                + (r"\ \rightarrow\ <v>" + _STRESS if value != raw else ""),
                fy=fy,
                s=strain,
                p=p02,
                n=n_p,
                r=raw,
                v=value,
            ),
            Source(SourceKind.CODE, CITATION_53),
        )

    corner_area: float | None = None
    if product is ColdFormedProduct.CHS:
        d = _positive("d", data.d)
        if 2 * t >= d:
            raise InvalidSectionError(f"5.1.2.3: the wall t = {t:g} mm is not less than d/2.")
        eps_chs = t / (2 * (d - t))
        steps.append(
            _step(
                "ε_CHS",
                "strain induced in a circular hollow section during forming",
                f"{CLAUSE}, {TABLE_53}",
                "t / (2 (d − t))",
                f"{t:g} / (2 × ({d:g} − {t:g}))",
                eps_chs,
                dimless,
                tex(
                    r"\varepsilon_{CHS} = \frac{t}{2(d - t)} = \frac{<t>}{2(<d> - <t>)} = <v>",
                    t=t,
                    d=d,
                    v=eps_chs,
                ),
                Source(SourceKind.CODE, CITATION_53),
            )
        )
        f_chs = enhanced(
            "f_yCHS", "enhanced yield strength of the circular hollow section", eps_chs
        )
        steps.append(f_chs)
        fya = f_chs.value
        steps.append(
            _step(
                "f_ya",
                "average yield strength of the circular hollow section: f_ya = f_yCHS",
                f"{CLAUSE}, {TABLE_53}",
                "f_yCHS",
                f"{fya:.6g}",
                fya,
                units.STRESS,
                tex(r"f_{ya} = f_{yCHS} = <v>" + _STRESS, v=fya),
                Source(SourceKind.CODE, CITATION_53),
            )
        )
    else:
        area = _positive("the gross area A", data.area)
        r, r_step = _bend_radius(data, t)
        if r_step is not None:
            steps.append(r_step)
        eps_c = t / (2 * (2 * r + t))
        steps.append(
            _step(
                "ε_c",
                "strain induced in the corner region during forming",
                f"{CLAUSE}, {TABLE_53}",
                "t / (2 (2 r + t))",
                f"{t:g} / (2 × (2 × {r:g} + {t:g}))",
                eps_c,
                dimless,
                tex(
                    r"\varepsilon_c = \frac{t}{2(2r + t)} = \frac{<t>}{2(2 \times <r> + <t>)} = "
                    r"<v>",
                    t=t,
                    r=r,
                    v=eps_c,
                ),
                Source(SourceKind.CODE, CITATION_53),
            )
        )
        f_yc = enhanced("f_yc", "enhanced yield strength of the corner region", eps_c)
        steps.append(f_yc)
        if product is ColdFormedProduct.PRESS_BRAKED:
            n_c = _corners(data)
            steps.append(_corners_step(n_c, typed))
            corner_area = n_c * math.pi * t / 4 * (2 * r + t)
            a_formula = "n_c π (t / 4) (2 r + t)"
            a_sub = f"{n_c} × π × ({t:g} / 4) × (2 × {r:g} + {t:g})"
            a_tex = (
                r"A_c = \left(n_c \pi \frac{t}{4}\right)(2r + t) = "
                r"\left(<n> \pi \frac{<t>}{4}\right)(2 \times <r> + <t>) = <v>\,\mathrm{mm^2}"
            )
            f_yf_value, f_yf_step = fy, None
        else:
            if data.b is None or data.h is None:
                raise MissingInputError(
                    "5.1.2.3: please give b and h of the rectangular hollow section.", ("b", "h")
                )
            b, h = _positive("b", data.b), _positive("h", data.h)
            if 2 * t >= min(b, h):
                raise InvalidSectionError(f"5.1.2.3: the wall t = {t:g} mm is too thick.")
            n_c = params.rhs_corners
            steps.append(_corners_step(n_c, None))
            extra = params.rhs_corner_extra_area_factor
            corner_area = n_c * math.pi * t / 4 * (2 * r + t) + extra * n_c * t**2
            a_formula = "n_c π (t / 4) (2 r + t) + 4 n_c t²"
            a_sub = f"{n_c} × π × ({t:g} / 4) × (2 × {r:g} + {t:g}) + {extra:g} × {n_c} × {t:g}^2"
            a_tex = (
                r"A_c = \left(n_c \pi \frac{t}{4}\right)(2r + t) + 4 n_c t^2 = <v>\,\mathrm{mm^2}"
            )
            eps_f = t / params.flat_strain_thickness_divisor + math.pi * t / (2 * (b + h - 2 * t))
            steps.append(
                _step(
                    "ε_f",
                    "strain induced in the flat faces of the rectangular hollow section",
                    f"{CLAUSE}, {TABLE_53}",
                    "t / 900 + π t / (2 (b + h − 2 t))",
                    f"{t:g} / {params.flat_strain_thickness_divisor:g} + π × {t:g} / "
                    f"(2 × ({b:g} + {h:g} − 2 × {t:g}))",
                    eps_f,
                    dimless,
                    tex(
                        r"\varepsilon_f = \frac{t}{900} + \frac{\pi t}{2(b + h - 2t)} = <v>",
                        v=eps_f,
                    ),
                    Source(SourceKind.CODE, CITATION_53),
                )
            )
            f_yf_step = enhanced("f_yf", "enhanced yield strength of the flat portions", eps_f)
            steps.append(f_yf_step)
            f_yf_value = f_yf_step.value
        assert corner_area is not None
        if corner_area >= area:
            raise InvalidSectionError(
                f"5.1.2.3: the corner area A_c = {corner_area:.6g} mm² is not less than the gross "
                f"area A = {area:g} mm². Check A, t, r and the number of corners."
            )
        steps.append(
            _step(
                "A_c",
                "total corner cross-sectional area of the section",
                f"{CLAUSE}, {TABLE_53}",
                a_formula,
                a_sub,
                corner_area,
                "mm²",
                tex(a_tex, n=float(n_c), t=t, r=r, v=corner_area),
                Source(SourceKind.CODE, CITATION_53),
            )
        )
        if f_yf_step is None:
            steps.append(
                _step(
                    "f_yf",
                    "yield strength of the flat portions of a press braked section: f_yf = f_y",
                    f"{CLAUSE}, {TABLE_53}",
                    "f_y",
                    f"{fy:g}",
                    fy,
                    units.STRESS,
                    tex(r"f_{yf} = f_y = <v>" + _STRESS, v=fy),
                    Source(SourceKind.CODE, CITATION_53),
                )
            )
        fya = (f_yc.value * corner_area + f_yf_value * (area - corner_area)) / area
        steps.append(
            _step(
                "f_ya",
                f"average yield strength of the {product.value}",
                f"{CLAUSE}, {TABLE_53}",
                "(f_yc A_c + f_yf (A − A_c)) / A",
                f"({f_yc.value:.6g} × {corner_area:.6g} + {f_yf_value:.6g} × "
                f"({area:g} − {corner_area:.6g})) / {area:g}",
                fya,
                units.STRESS,
                tex(
                    r"f_{ya} = \frac{f_{yc} A_c + f_{yf}(A - A_c)}{A} = <v>" + _STRESS,
                    v=fya,
                ),
                Source(SourceKind.CODE, CITATION_53),
            )
        )
    c54, s54 = params.fua_constant[family], params.fua_slope[family]
    fua = fya / (c54 + s54 * fya / e)
    steps.append(
        _step(
            "f_ua",
            f"average tensile strength, {family.value}: f_ya / ({c54:g} + {s54:g} f_ya / E)",
            f"{CLAUSE}, {TABLE_54}",
            f"f_ya / ({c54:g} + {s54:g} f_ya / E)",
            f"{fya:.6g} / ({c54:g} + {s54:g} × {fya:.6g} / {e:g})",
            fua,
            units.STRESS,
            tex(
                r"f_{ua} = \frac{f_{ya}}{<c> + <s>\,f_{ya}/E} = <v>" + _STRESS,
                c=c54,
                s=s54,
                v=fua,
            ),
            Source(SourceKind.CODE, CITATION_54),
        )
    )
    notes = list(NOTES)
    if fua <= fya:
        raise InvalidMaterialError(
            f"5.1.2.3: Table 5.4 gives f_ua = {fua:.6g}, which is not above f_ya = {fya:.6g}; the "
            "CSM needs f_u above f_y. Check E and the inputs."
        )
    if fua > fu:
        notes.append(
            f"Table 5.4 gives f_ua = {fua:.1f} N/mm², above the basic f_u = {fu:g} N/mm²; the "
            "standard does not cap it, so it is used as calculated."
        )
    if fya == fy:
        notes.append(
            "The enhancement of f_y is zero (the limit f_y ≤ f_ya applies), so f_ya = f_y."
        )
    return ColdFormedResult(fya, fua, tuple(steps), tuple(notes), product, corner_area)


def symbol_tex(symbol: str) -> str:
    return {
        "f_yc": r"f_{yc}",
        "f_yf": r"f_{yf}",
        "f_yCHS": r"f_{yCHS}",
    }[symbol]


def _bend_radius(data: ColdFormedInput, t: float) -> tuple[float, CalcStep | None]:
    params = cold_formed_parameters()
    if data.corner_radius is not None:
        r = data.corner_radius
        if not math.isfinite(r) or r < 0:
            raise InvalidSectionError(
                f"5.1.2.3: the bend radius r must be zero or more, got {r!r}."
            )
        return r, _step(
            "r",
            "internal bend radius (typed)",
            "input",
            f"{r:g}",
            f"{r:g}",
            r,
            units.LENGTH,
            tex(r"r = <v>\,\mathrm{mm}\quad(\text{input})", v=r),
            user_input(),
        )
    if not data.bend_radius_as_2t:
        raise MissingInputError(
            "5.1.2.3: please give the internal bend radius r, or choose r = 2 t, which "
            "Table 5.3 allows where r is not known.",
            ("r",),
        )
    factor = params.bend_radius_factor_if_unknown
    r = factor * t
    return r, _step(
        "r",
        "internal bend radius taken as 2 t because it is not known (you chose this)",
        f"{CLAUSE}, {TABLE_53}",
        "2 t",
        f"{factor:g} × {t:g}",
        r,
        units.LENGTH,
        tex(r"r = 2t = 2 \times <t> = <v>\,\mathrm{mm}", t=t, v=r),
        Source(SourceKind.CODE, CITATION_53 + " (r may be taken as 2t if not known)"),
    )


def _corners(data: ColdFormedInput) -> int:
    if data.corners is None:
        raise MissingInputError(
            "5.1.2.3: please give the number of 90° corners n_c of the press braked section.",
            ("n_c",),
        )
    if data.corners <= 0:
        raise InvalidSectionError(f"5.1.2.3: n_c must be at least 1, got {data.corners!r}.")
    return int(data.corners)


def _corners_step(n_c: int, typed: Source | None) -> CalcStep:
    if typed is not None:
        return _step(
            "n_c",
            "number of 90° corners in the section (typed)",
            "input",
            f"{n_c}",
            f"{n_c}",
            float(n_c),
            units.DIMENSIONLESS,
            tex(r"n_c = <v>\quad(\text{input})", v=float(n_c)),
            typed,
        )
    return _step(
        "n_c",
        "number of 90° corners of a rectangular hollow section: four",
        f"{CLAUSE}, {TABLE_53}",
        "4",
        f"{n_c}",
        float(n_c),
        units.DIMENSIONLESS,
        tex(r"n_c = <v>", v=float(n_c)),
        Source(
            SourceKind.DERIVED,
            "A rectangular hollow section has four 90° corners (geometry); Table 5.3 uses n_c "
            "in the corner area A_c",
        ),
    )
