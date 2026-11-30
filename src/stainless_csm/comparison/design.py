"""Sizing engine of the comparison study: the lightest passing section per material and load.

Cross-section level only (no member buckling), exactly as ``is800`` and ``en_normal`` are built.
Every result keeps the standard's own utilisation, trace and notes, so the report can print the
worked calculation without a second source.

Requirement (``docs/comparison/study-spec.md`` section 2). ``level`` is in kN for the cases A, C
and D (the axial force N_Ed) and in kN m for the case B (the major-axis moment M_Ed). Case A is
compression, B major-axis bending, C tension, D compression with M_Ed = 0.1 m x N_Ed about the
major axis (``m_ed`` = 100 mm x ``n_ed`` in N mm). Loads are design values, no factors are applied.

Materials
---------
* Mild steel: IS 2062 E250 (``is800.E250``), f_y by thickness band (IS 800:2026 Table 1 viii),
  gamma_m0 = 1.10 (IS 800:2026 Table 5 i), checked by ``is800.check``.
* Stainless steel: grade designations "1.4301", "1.4404", "1.4162", "1.4462" from
  ``GradeRepository`` (Table 5.1, sheet and plate f_y: 210 or 450 N/mm2, never the lower hot-rolled
  footnote value), gamma_M0 = 1.10 (EN 1993-1-4:2025, 8.1(1) NOTE), normal method by
  ``en_normal.check`` (linear N-M interaction, see that module).
* Densities (kg/m3): 7850 mild steel (IS 800:2026, 9.2.4.1 a), unit mass of steel); stainless
  from the SCI Design Manual (4th ed.) Table 2.7: 7900 for 1.4301, 8000 for 1.4404, 7700 for
  1.4162 and 7800 for 1.4462. The printed mass of a catalogue row is for 7850 kg/m3
  and is scaled by density / 7850 for the material, so the same catalogue serves every material.

Fabrication flag ``welded`` (the ``en_normal`` API). Catalogue sections (SP 6(1) hot rolled I, IS
4923 hollow) use ``welded=False`` ("other sections", Formulas (8.3), (8.4)); the free-thickness
plate box made by ``make_plate_box`` is a welded fabrication and uses ``welded=True`` ((8.1),
(8.2)). ``evaluate`` picks this from the section unless the caller passes ``welded``; every result
says so in its notes. The flag only affects stainless sections (IS 800 has no such distinction).

Plate box (``make_plate_box(D, B, t)``). A sharp-cornered rectangular box D x B of wall thickness
t: A = 2 t (D + B - 2 t), I_major = (B D3 - (B - 2t)(D - 2t)3)/12, W_el = I / (D/2),
W_pl,major = B t (D - t) + t (D - 2t)2 / 2 (minor axis: D and B swapped), surface area per metre =
outer perimeter 2 (D + B), corner radius 0. It is a valid ``CatalogueSection`` of shape "SHS" or
"RHS" and goes through the hollow-section code paths of both modules. Flat widths: IS 800 uses
b = B - 2t and d = D - 2t (Fig. 2A, no radius deducted, exact for a sharp corner); ``en_normal``
always uses c = h - 3t and b - 3t for a hollow section (8.2.2(5)), also with radius 0 and
``welded=True``, so a welded sharp-cornered box is classified on a flat width t larger than its
true clear width h - 2t (conservative). That is the module's rule and is not changed here.
"""

import math
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from functools import cache
from typing import Any, Literal

from stainless_csm.comparison import en_normal, is800
from stainless_csm.comparison.sections import (
    HOLLOW_SHAPES,
    ROLLED_SHAPES,
    CatalogueSection,
    Shape,
    load_catalogue,
)
from stainless_csm.core.errors import InvalidSectionError
from stainless_csm.data.repository import GradeRepository
from stainless_csm.materials.grade import Grade

Case = Literal["A", "B", "C", "D"]

LEVELS_KN: tuple[float, ...] = (200.0, 500.0, 1000.0, 1500.0, 2000.0)
LEVELS_KNM: tuple[float, ...] = (25.0, 50.0, 100.0, 200.0, 300.0)
CASE_D_ECCENTRICITY_MM = 100.0  # M_Ed = 0.1 m x N_Ed
REFERENCE_DENSITY = 7850.0  # kg/m3, basis of the printed catalogue masses
STAINLESS_GAMMA_M0 = 1.10  # EN 1993-1-4:2025, 8.1(1) NOTE
STAINLESS_GRADES: tuple[str, ...] = ("1.4301", "1.4404", "1.4162", "1.4462")
PLATE_BOX_PREFIX = "PB "

_DENSITY = {"1.4301": 7900.0, "1.4404": 8000.0, "1.4162": 7700.0, "1.4462": 7800.0}
_FAMILY_DENSITY = {"austenitic": 7900.0, "duplex": 7800.0}


# ----------------------------------------------------------------------------------------------
# Requirement and material
# ----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Requirement:
    """A load case and level of the study (kN for A, C, D; kN m for B)."""

    case: Case
    level: float

    def __post_init__(self) -> None:
        if self.case not in ("A", "B", "C", "D"):
            raise ValueError(f"unknown case {self.case!r}; expected A, B, C or D")
        if not math.isfinite(self.level) or self.level <= 0:
            raise ValueError(f"level must be positive, got {self.level!r}")

    @property
    def n_ed(self) -> float:
        """Axial force magnitude, N (compression for A and D, tension for C, zero for B)."""
        return 0.0 if self.case == "B" else self.level * 1e3

    @property
    def m_ed(self) -> float:
        """Major-axis moment, N mm (zero for A and C; 0.1 m x N_Ed for D)."""
        if self.case == "B":
            return self.level * 1e6
        if self.case == "D":
            return CASE_D_ECCENTRICITY_MM * self.n_ed
        return 0.0

    @property
    def is_tension(self) -> bool:
        return self.case == "C"

    @property
    def label(self) -> str:
        unit = "kN m" if self.case == "B" else "kN"
        return f"case {self.case}, {self.level:g} {unit}"


@dataclass(frozen=True)
class Material:
    """E250 to IS 800, or a stainless grade to EN 1993-1-4 (normal method)."""

    key: str
    standard: str
    family: Literal["mild", "austenitic", "duplex"]
    fy_nominal: float
    density: float
    gamma_m0: float
    is800_grade: is800.Is800Grade | None = None
    grade: Grade | None = None

    @property
    def is_stainless(self) -> bool:
        return self.grade is not None

    def fy_at(self, thickness_mm: float) -> float:
        """Yield stress used by the standard at the given plate thickness (MPa)."""
        if self.is800_grade is not None:
            return self.is800_grade.fy_at(thickness_mm)
        assert self.grade is not None
        return self.grade.fy


def mild_steel() -> Material:
    """IS 2062 E250, IS 800:2026, gamma_m0 = 1.10."""
    return Material(
        key=is800.E250.name,
        standard="IS 800:2026",
        family="mild",
        fy_nominal=250.0,
        density=REFERENCE_DENSITY,
        gamma_m0=is800.GAMMA_M0,
        is800_grade=is800.E250,
    )


def stainless(designation: str) -> Material:
    """A stainless grade of Table 5.1 (EN 1993-1-4:2025 normal method), gamma_M0 = 1.10."""
    grade = GradeRepository.load_default().get(designation)
    family = grade.family.value
    if family not in _FAMILY_DENSITY:
        raise ValueError(f"no density for the family {family!r}")
    return Material(
        key=designation,
        standard="EN 1993-1-4:2025 (normal method)",
        family=family,  # type: ignore[arg-type]
        fy_nominal=grade.fy,
        density=_DENSITY.get(designation, _FAMILY_DENSITY[family]),
        gamma_m0=STAINLESS_GAMMA_M0,
        grade=grade,
    )


def study_materials() -> tuple[Material, ...]:
    """E250 and the four stainless grades of the study."""
    return (mild_steel(), *(stainless(d) for d in STAINLESS_GRADES))


# ----------------------------------------------------------------------------------------------
# Plate box
# ----------------------------------------------------------------------------------------------


def make_plate_box(depth: float, width: float, thickness: float) -> CatalogueSection:
    """Sharp-cornered welded box D x B x t as a hollow ``CatalogueSection`` (module docstring)."""
    d, b, t = float(depth), float(width), float(thickness)
    if min(d, b, t) <= 0 or 2 * t >= min(d, b):
        raise InvalidSectionError(f"plate box {d:g} x {b:g} x {t:g}: dimensions are not valid")
    area = 2 * t * (d + b - 2 * t)
    i_major = (b * d**3 - (b - 2 * t) * (d - 2 * t) ** 3) / 12
    i_minor = (d * b**3 - (d - 2 * t) * (b - 2 * t) ** 3) / 12
    wpl_major = b * t * (d - t) + t * (d - 2 * t) ** 2 / 2
    wpl_minor = d * t * (b - t) + t * (b - 2 * t) ** 2 / 2
    shape: Shape = "SHS" if d == b else "RHS"
    label = f"{PLATE_BOX_PREFIX}{d:g}x{b:g}x{t:g}"
    return CatalogueSection(
        designation=label,
        shape=shape,
        table="plate_box",
        series=None,
        h=d,
        b=b,
        tf=t,
        tw=t,
        r1=0.0,
        r2=0.0,
        t=t,
        leg=None,
        flange_slope_deg=None,
        mass_per_m=area * REFERENCE_DENSITY * 1e-6,
        area_mm2=area,
        printed_zxx_mm3=i_major / (d / 2),
        printed_zyy_mm3=i_minor / (b / 2),
        w_el_major=i_major / (d / 2),
        w_el_minor=i_minor / (b / 2),
        second_moment_major=i_major,
        second_moment_minor=i_minor,
        i_uu=None,
        i_vv=None,
        w_pl_major=wpl_major,
        w_pl_minor=wpl_minor,
        idealised_area_mm2=area,
        surface_area_per_m=2 * (d + b) / 1000.0,
        notes=(
            "Fabricated plate box: sharp corners, thin-walled closed-form properties "
            "(A = 2t(D + B - 2t), W_pl = B t (D - t) + t (D - 2t)^2 / 2); surface area is the "
            "outer perimeter.",
        ),
        outer_corner_radius=0.0,
        internal_surface_area_per_m=2 * ((d - 2 * t) + (b - 2 * t)) / 1000.0,
    )


def is_plate_box(section: CatalogueSection) -> bool:
    """True for a section made by ``make_plate_box``."""
    return section.table == "plate_box"


# ----------------------------------------------------------------------------------------------
# Results
# ----------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class DesignResult:
    """The outcome of checking one section for one material and requirement."""

    designation: str
    shape: str
    origin: Literal["catalogue", "plate box"]
    material: str
    standard: str
    requirement: Requirement
    depth: float | None
    width: float | None
    thickness: float | None
    section_class: int | None  # None for tension (class not relevant)
    mass_per_m: float  # kg/m, scaled to the material density
    surface_area_per_m: float  # m2/m
    fy: float
    gamma_m0: float
    welded: bool | None  # None for IS 800
    n_rd: float | None  # N, the axial resistance of the action used
    m_rd: float | None  # N mm, major-axis bending resistance used
    utilisation: float
    passes: bool
    governing_clause: str
    notes: tuple[str, ...]
    trace: tuple[Any, ...]  # is800 TraceRow tuples or en_normal CalcStep objects, as built


@dataclass(frozen=True)
class Skipped:
    """A section the checks could not handle, with the reason from the standard module."""

    designation: str
    reason: str


@dataclass(frozen=True)
class SearchResult:
    """A search outcome.

    ``best`` is the lightest passing result (ties: smaller depth), None when nothing passes, in
    which case ``best_attempt`` is the lowest-utilisation candidate. ``candidates`` are the
    evaluated results sorted by mass then depth (for the catalogue, all of them; for the plate box
    search, those evaluated up to and including ``best``). ``skipped`` lists sections the modules
    refused (NotImplementedError or an invalid geometry).
    """

    best: DesignResult | None
    candidates: tuple[DesignResult, ...]
    best_attempt: DesignResult | None
    skipped: tuple[Skipped, ...]
    evaluated: int


def _resolve_welded(section: CatalogueSection, welded: bool | None) -> bool:
    return is_plate_box(section) if welded is None else welded


def _mass(section: CatalogueSection, material: Material) -> float:
    return section.mass_per_m * material.density / REFERENCE_DENSITY


def _thickness(section: CatalogueSection) -> float | None:
    if section.t is not None:
        return section.t
    if section.tf is not None and section.tw is not None:
        return max(section.tf, section.tw)
    return None


def _is800_check(section: CatalogueSection, mat: Material, req: Requirement) -> is800.Is800Check:
    assert mat.is800_grade is not None
    if req.is_tension:
        return is800.check(section, mat.is800_grade, t_ed=req.n_ed)
    return is800.check(section, mat.is800_grade, n_ed=req.n_ed, m_ed_major=req.m_ed)


def _en_check(
    section: CatalogueSection, mat: Material, req: Requirement, welded: bool
) -> en_normal.CrossSectionCheck:
    assert mat.grade is not None
    n = -req.n_ed if req.is_tension else req.n_ed
    return en_normal.check(
        section, mat.grade, mat.gamma_m0, n_ed=n, m_ed_major=req.m_ed, welded=welded
    )


def evaluate(
    section: CatalogueSection,
    material: Material,
    requirement: Requirement,
    *,
    welded: bool | None = None,
) -> DesignResult:
    """Check one section against one requirement with the standard of the material.

    ``welded=None`` picks the fabrication from the section (plate box: True, catalogue: False;
    stainless only). May raise NotImplementedError (IS 800 shear buckling or high shear) or
    InvalidSectionError, which the searches turn into ``Skipped`` entries.
    """
    w = _resolve_welded(section, welded)
    notes: list[str] = []
    mass = _mass(section, material)
    if abs(material.density - REFERENCE_DENSITY) > 1e-9:
        notes.append(
            f"Mass = printed mass x {material.density:g} / {REFERENCE_DENSITY:g} (density of "
            f"{material.key}, assumption of the study)."
        )
    if is_plate_box(section):
        notes.append("Fabricated plate box from make_plate_box (sharp corners, closed-form).")
    if material.is800_grade is not None:
        chk = _is800_check(section, material, requirement)
        n_rd = next(
            (r.value for r in chk.resistances if r.action in ("compression", "tension")), None
        )
        m_rd = next((r.value for r in chk.resistances if r.action == "bending_major"), None)
        fy = chk.resistances[0].fy if chk.resistances else material.fy_at(_thickness(section) or 1)
        notes.append("IS 800:2026, mild steel: no fabrication distinction (welded flag unused).")
        notes.extend(chk.notes)
        return DesignResult(
            section.designation,
            section.shape,
            "plate box" if is_plate_box(section) else "catalogue",
            material.key,
            material.standard,
            requirement,
            section.h,
            section.b,
            _thickness(section),
            None if requirement.is_tension else chk.section_class,
            mass,
            section.surface_area_per_m,
            fy,
            material.gamma_m0,
            None,
            n_rd,
            m_rd,
            chk.utilisation,
            chk.passed,
            chk.governing_clause,
            tuple(notes),
            tuple(chk.trace),
        )
    en = _en_check(section, material, requirement, w)
    fabrication = (
        "welded (Formulas (8.1), (8.2))" if w else "other sections (Formulas (8.3), (8.4))"
    )
    notes.append(
        f"Fabrication for rho: {fabrication}; f_y = {material.fy_nominal:g} N/mm2 (Table 5.1)."
    )
    notes.extend(en.notes)
    clause = {
        "A": "8.2.3(1), Formula (8.7)",
        "B": "8.2.4(1), Formula (8.8)",
        "C": "8.2.1(1), form of Formula (8.7)",
        "D": "8.2.3(1), 8.2.4(1), linear interaction of N and M (study)",
    }[requirement.case]
    return DesignResult(
        section.designation,
        section.shape,
        "plate box" if is_plate_box(section) else "catalogue",
        material.key,
        material.standard,
        requirement,
        section.h,
        section.b,
        _thickness(section),
        None if requirement.is_tension else en.governing_class,
        mass,
        section.surface_area_per_m,
        material.fy_nominal,
        material.gamma_m0,
        w,
        en.n_rd,
        en.m_rd_major if requirement.m_ed > 0 else None,
        en.utilisation,
        en.passes,
        clause,
        tuple(notes),
        tuple(en.trace),
    )


# ----------------------------------------------------------------------------------------------
# Searches
# ----------------------------------------------------------------------------------------------


def _sort_key(r: DesignResult) -> tuple[float, float]:
    return (round(r.mass_per_m, 6), r.depth if r.depth is not None else 0.0)


def _try(
    section: CatalogueSection,
    material: Material,
    requirement: Requirement,
    skipped: list[Skipped],
) -> DesignResult | None:
    try:
        return evaluate(section, material, requirement)
    except (NotImplementedError, InvalidSectionError) as exc:
        skipped.append(Skipped(section.designation, f"{type(exc).__name__}: {exc}"))
        return None


@cache
def _catalogue(shapes: tuple[Shape, ...]) -> tuple[CatalogueSection, ...]:
    rolled = tuple(s for s in shapes if s not in HOLLOW_SHAPES)
    hollow = tuple(s for s in shapes if s in HOLLOW_SHAPES)
    out: list[CatalogueSection] = []
    if rolled:
        out.extend(load_catalogue(rolled))
    if hollow:
        out.extend(load_catalogue(hollow))
    return tuple(out)


DEFAULT_CATALOGUE_SHAPES: tuple[Shape, ...] = ("I", "SHS", "RHS")


def lightest_catalogue(
    material: Material,
    requirement: Requirement,
    shapes: tuple[Shape, ...] = DEFAULT_CATALOGUE_SHAPES,
) -> SearchResult:
    """Lightest catalogue section that passes (SP 6(1) rolled I plus IS 4923 hollow by default).

    Every section is evaluated, so ``candidates`` holds the full list sorted by mass (then
    depth) with utilisations; the report shows the next sizes from it. The mass is scaled to the
    material density (see the module docstring).
    """
    for s in shapes:
        if s not in (*ROLLED_SHAPES, *HOLLOW_SHAPES):
            raise ValueError(f"unknown shape {s!r}")
    skipped: list[Skipped] = []
    results: list[DesignResult] = []
    for section in _catalogue(tuple(shapes)):
        r = _try(section, material, requirement, skipped)
        if r is not None:
            results.append(r)
    results.sort(key=_sort_key)
    return _finish(results, skipped, len(results) + len(skipped))


def _finish(results: list[DesignResult], skipped: list[Skipped], evaluated: int) -> SearchResult:
    best = next((r for r in results if r.passes), None)
    attempt = None
    if best is None and results:
        attempt = min(results, key=lambda r: r.utilisation)
    return SearchResult(best, tuple(results), attempt, tuple(skipped), evaluated)


PLATE_BOX_DEPTHS: tuple[float, ...] = tuple(float(d) for d in range(100, 601, 10))
PLATE_BOX_RATIOS: tuple[float, ...] = (0.5, 0.75, 1.0)
PLATE_BOX_THICKNESSES: tuple[float, ...] = tuple(float(t) for t in range(3, 26))


@cache
def _plate_boxes(
    depths: tuple[float, ...], ratios: tuple[float, ...], thicknesses: tuple[float, ...]
) -> tuple[CatalogueSection, ...]:
    """Valid boxes by mass then depth; D - 3t > 0 and B - 3t > 0 (EN 8.2.2(5) flat width)."""
    out: list[CatalogueSection] = []
    for d in depths:
        for ratio in ratios:
            b = d * ratio
            for t in thicknesses:
                if d - 3 * t <= 0 or b - 3 * t <= 0:
                    continue
                out.append(make_plate_box(d, b, t))
    out.sort(key=lambda s: (round(s.mass_per_m, 6), s.h or 0.0))
    return tuple(out)


def _cannot_pass(section: CatalogueSection, material: Material, req: Requirement) -> bool:
    """Sound necessary conditions: gross resistances N <= A f_y / g, M <= W_pl f_y / g.

    For stainless the linear interaction adds N/N_gross + M/M_gross <= 1 (class 4 only lowers the
    resistances, and the e_N moment only raises the demand). IS 800 interaction forms are not
    linear, so only the two separate bounds are used there.
    """
    t = _thickness(section) or 1.0
    fy = material.fy_at(t)
    n_max = section.area_mm2 * fy / material.gamma_m0
    m_max = section.w_pl_major * fy / material.gamma_m0
    n, m = req.n_ed, req.m_ed
    if n > n_max or m > m_max:
        return True
    return material.is_stainless and (n / n_max + m / m_max) > 1.0


def lightest_plate_box(
    material: Material,
    requirement: Requirement,
    depths: Sequence[float] = PLATE_BOX_DEPTHS,
    ratios: Sequence[float] = PLATE_BOX_RATIOS,
    thicknesses: Sequence[float] = PLATE_BOX_THICKNESSES,
) -> SearchResult:
    """Lightest fabricated plate box D x B x t of the grid (spec section 3 item 2).

    Boxes are visited in order of mass (then depth) after dropping the ones that cannot pass the
    gross-resistance bounds, and the search stops at the first one that passes, so ``candidates``
    holds the evaluated boxes up to and including ``best``. A box needs D - 3t and B - 3t
    positive (the flat width of EN 1993-1-4 8.2.2(5)); others are not generated. Stainless boxes
    use ``welded=True``.
    """
    boxes = _plate_boxes(tuple(depths), tuple(ratios), tuple(thicknesses))
    skipped: list[Skipped] = []
    results: list[DesignResult] = []
    evaluated = 0
    for section in boxes:
        if _cannot_pass(section, material, requirement):
            continue
        evaluated += 1
        r = _try(section, material, requirement, skipped)
        if r is None:
            continue
        results.append(r)
        if r.passes:
            break
    if not results and not skipped and boxes:
        # Nothing survived the necessary bounds: report the strongest box as the attempt.
        strongest = max(boxes, key=lambda s: s.w_pl_major + s.area_mm2)
        r = _try(strongest, material, requirement, skipped)
        if r is not None:
            results.append(r)
            evaluated += 1
    return _finish(results, skipped, evaluated)


# ----------------------------------------------------------------------------------------------
# Capacity envelope and element classes
# ----------------------------------------------------------------------------------------------


def _utilisation(
    section: CatalogueSection, material: Material, n: float, m: float, welded: bool
) -> float:
    if material.is800_grade is not None:
        return is800.check(section, material.is800_grade, n_ed=n, m_ed_major=m).utilisation
    assert material.grade is not None
    return en_normal.check(
        section, material.grade, material.gamma_m0, n_ed=n, m_ed_major=m, welded=welded
    ).utilisation


def end_resistances(
    section: CatalogueSection, material: Material, *, welded: bool | None = None
) -> tuple[float, float]:
    """(N_Rd compression in N, M_Rd major axis in N mm) of the module for the section."""
    w = _resolve_welded(section, welded)
    if material.is800_grade is not None:
        n = is800.axial_compression_resistance(section, material.is800_grade).value
        m = is800.bending_resistance_major(section, material.is800_grade).value
        return n, m
    assert material.grade is not None
    n = en_normal.axial_compression_resistance(
        section, material.grade, material.gamma_m0, welded=w
    ).value
    m = en_normal.bending_resistance_major(
        section, material.grade, material.gamma_m0, welded=w
    ).value
    return n, m


def capacity_envelope(
    section: CatalogueSection,
    material: Material,
    n_points: int = 41,
    *,
    welded: bool | None = None,
) -> list[tuple[float, float]]:
    """The (N, M) boundary utilisation = 1 of the module's own check, compression and major axis.

    N in N, M in N mm, from (N_Rd, 0) to (0, M_Rd) in ``n_points`` points spaced by the angle of
    the ray (N / N_Rd, M / M_Rd) in the unit square. The end points are the module's N_Rd and
    M_Rd exactly; interior points are found by bisection on ``check`` along each ray. The class
    used by ``check`` can change with the actions present, so the curve is the check's, not a
    straight line in general.
    """
    if n_points < 2:
        raise ValueError("n_points must be at least 2")
    w = _resolve_welded(section, welded)
    n_rd, m_rd = end_resistances(section, material, welded=w)
    out: list[tuple[float, float]] = [(n_rd, 0.0)]
    for k in range(1, n_points - 1):
        phi = (math.pi / 2) * k / (n_points - 1)
        cn, cm = math.cos(phi), math.sin(phi)
        top = 1.0 / max(cn, cm)  # one coordinate reaches its resistance: utilisation >= 1
        lo, hi = 0.0, top
        for _ in range(60):
            mid = (lo + hi) / 2
            if _utilisation(section, material, mid * cn * n_rd, mid * cm * m_rd, w) < 1.0:
                lo = mid
            else:
                hi = mid
        lam = (lo + hi) / 2
        out.append((lam * cn * n_rd, lam * cm * m_rd))
    out.append((0.0, m_rd))
    return out


@dataclass(frozen=True)
class ElementClass:
    """One plate group against the limits of its table (for the section sketches)."""

    name: str
    c: float  # flat width used by the standard, mm
    t: float  # thickness, mm
    ratio: float  # c / t as the standard defines it
    limit_class1: float | None  # upper limit of the ratio for Class 1 (already times epsilon)
    limit_class2: float | None
    limit_class3: float | None
    element_class: int
    table: str


def element_classes(
    section: CatalogueSection,
    material: Material,
    action: Literal["compression", "bending_major", "bending_minor"] = "compression",
    *,
    welded: bool | None = None,
) -> tuple[ElementClass, ...]:
    """Per-plate ratio, limits and class from the material's standard for one action."""
    if material.is800_grade is not None:
        cls = is800.classify(section, material.is800_grade, action)
        dm = is800._dims(section)
        out: list[ElementClass] = []
        for el in cls.elements:
            if section.shape == "equal_angle" or section.is_hollow:
                t = dm.t
            elif el.name.startswith("flange"):
                t = dm.tf
            else:
                t = dm.tw
            out.append(
                ElementClass(
                    el.name,
                    el.ratio * t,
                    t,
                    el.ratio,
                    el.limit_plastic,
                    el.limit_compact,
                    el.limit_semi_compact,
                    el.element_class,
                    el.clause,
                )
            )
        return tuple(out)
    assert material.grade is not None
    en = en_normal.classify(
        section, material.grade, action=action, welded=_resolve_welded(section, welded)
    )
    return tuple(
        ElementClass(
            e.name, e.c, e.t, e.c_over_t, e.limit_class1, e.limit_class2, e.limit_class3,
            e.element_class, e.table,
        )
        for e in en.elements
    )  # fmt: skip


def search_all(
    materials: Iterable[Material],
    requirements: Iterable[Requirement],
    finder: Callable[[Material, Requirement], SearchResult],
) -> dict[tuple[str, Case, float], SearchResult]:
    """Run ``finder`` for every material and requirement; keyed by (material, case, level)."""
    reqs = list(requirements)
    return {(m.key, r.case, r.level): finder(m, r) for m in materials for r in reqs}
