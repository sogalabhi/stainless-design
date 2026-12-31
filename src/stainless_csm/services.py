"""Use cases shared by every front end (desktop app and web API): build the inputs, run the
engine. No UI framework is imported here."""

import math
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field, replace
from enum import Enum
from typing import Literal

from stainless_csm.core import units
from stainless_csm.core.decision import DecisionStep, prefixed
from stainless_csm.core.enums import SectionType, StainlessFamily
from stainless_csm.core.errors import (
    CSMError,
    InvalidMaterialError,
    InvalidSectionError,
    MissingInputError,
    NotApplicableError,
    NotBuiltYetError,
)
from stainless_csm.core.latex import tex
from stainless_csm.core.trace import CalcStep, CalcTrace, Source, SourceKind, user_input
from stainless_csm.csm.bending import CLAUSES as BENDING_CLAUSES
from stainless_csm.csm.bending import (
    BendingAxis,
    BendingInput,
    BendingResult,
    CSMBending,
    NeutralAxisInput,
    check_scope,
    interpolates,
    require_neutral_axis,
    table_b2_rows,
)
from stainless_csm.csm.combined import (
    CombinedInput,
    CombinedResult,
    check_actions,
    check_chs_moment,
    check_combined,
    require_supported,
)
from stainless_csm.csm.compression import CompressionInput, CompressionResult, CSMCompression
from stainless_csm.csm.deflection import (
    CSMDeflection,
    DeflectionInput,
    DeflectionResult,
)
from stainless_csm.csm.deformation_capacity import (
    LIMITS,
    CSMDeformationCapacity,
    DeformationResult,
    SectionFamily,
    raw_ratio,
)
from stainless_csm.csm.plastic_zone import (
    SCOPE_SECTIONS,
    AnalysisMethod,
    CSMPlasticZone,
    MaterialRoute,
    PlasticZoneInput,
    PlasticZoneResult,
    StrainElement,
)
from stainless_csm.csm.scope import (
    ENHANCED_NOTE,
    MemberType,
    ScopeCheck,
    ScopeReport,
    ScopeStatus,
    check_cross_section,
    check_lateral_torsional,
    check_member,
    check_section_type,
    computed_note,
)
from stainless_csm.csm.slenderness import (
    PlateElement,
    SigmaCrSource,
    SlendernessResult,
    chs_slenderness,
    direct_slenderness,
    plates_slenderness,
    strip_slenderness,
)
from stainless_csm.csm.stage import StageFrames, with_axial_force, with_resultants
from stainless_csm.csm.tension import CSMTension, TensionInput, TensionResult
from stainless_csm.data.repository import GradeRepository, csm_coefficients_for
from stainless_csm.material_models.csm_bilinear import CSMBilinearModel
from stainless_csm.materials.cold_formed import (
    ColdFormedInput,
    ColdFormedProduct,
    average_strengths,
)
from stainless_csm.materials.material import ColdFormedInfo, Material
from stainless_csm.normal_method.templates import (
    ComputedMcRd,
    NormalMethodUnavailable,
    computed_m_c_rd,
)
from stainless_csm.sections.detect import DetectedSection, detect_custom_section
from stainless_csm.sections.properties import (
    CustomLink,
    CustomNode,
    Loop,
    PrincipalBending,
    SectionProperties,
    WidthProfile,
    custom_loops,
    custom_section_properties,
    outline,
    principal_axes_of,
    section_properties,
)
from stainless_csm.sections.templates import (
    CHS,
    RHS,
    Angle,
    Channel,
    Fabrication,
    ISection,
    PlateRole,
    Template,
    TemplatePlate,
    TSection,
)

DEFAULT_DESIGNATION = "1.4307"


@dataclass(frozen=True)
class ColdFormedForm:
    """f_ya and f_ua computed by 5.1.2.3 (Tables 5.3 and 5.4) from the basic f_y and f_u of the
    material (a Table 5.1 grade, or the typed custom values) and the product. All typed."""

    product: ColdFormedProduct
    thickness: float  # t [mm]
    elongation_after_fracture: float | None  # from the product standard, as a fraction
    area: float | None = None  # gross area A [mm²]: press braked sections and RHS
    corner_radius: float | None = None  # internal bend radius r [mm]
    bend_radius_as_2t: bool = False  # Table 5.3: r may be taken as 2 t where it is not known
    corners: int | None = None  # n_c of a press braked section
    b: float | None = None  # RHS outer width [mm]
    h: float | None = None  # RHS outer depth [mm]
    d: float | None = None  # CHS outer diameter [mm]


@dataclass(frozen=True)
class MaterialForm:
    designation: str | None  # None means a custom material
    elastic_modulus: float  # E is an input, never assumed
    family: StainlessFamily = StainlessFamily.AUSTENITIC  # custom material only
    fy: float = 210.0  # custom material only
    fu: float = 500.0  # custom material only
    enhanced: bool = False  # custom values enhanced by cold-forming, typed (5.1.2.3)
    # "compute from 5.1.2.3": f_ya and f_ua replace f_y and f_u (B.3(3)); the basic values are
    # those of the grade, or of the custom fields. Not together with `enhanced`.
    cold_formed: ColdFormedForm | None = None


def designations() -> list[str]:
    return GradeRepository.load_default().designations()


def grade_label(designation: str) -> str:
    grade = GradeRepository.load_default().get(designation)
    return f"{designation} · {grade.family.value} · {grade.fy:g}/{grade.fu:g}"


def grade_note(designation: str) -> str | None:
    return GradeRepository.load_default().get(designation).note


def build_material(form: MaterialForm) -> Material:
    """Raises a CSMError for inputs that make no physical sense."""
    if form.cold_formed is not None:
        return _cold_formed_material(form, form.cold_formed)
    if form.designation is None:
        source = "user-enhanced (cold-formed)" if form.enhanced else "user-defined"
        return Material.custom(form.family, form.fy, form.fu, form.elastic_modulus, source)
    grade = GradeRepository.load_default().get(form.designation)
    return Material.from_grade(grade, form.elastic_modulus)


def _cold_formed_material(form: MaterialForm, cold: ColdFormedForm) -> Material:
    """B.3(3) with f_ya and f_ua of 5.1.2.3: the basic values go in, the average strengths come
    out as the material's f_y and f_u, with the working at the head of every trace."""
    if form.enhanced:
        raise InvalidMaterialError(
            "Choose one way to enhance f_y and f_u: type the averages (custom enhanced values) or "
            "compute them from 5.1.2.3, not both."
        )
    if form.designation is None:
        family, fy, fu = form.family, form.fy, form.fu
        basic = user_input("Entered by the user: the basic material (5.1.2.1(1))")
    else:
        grade = GradeRepository.load_default().get(form.designation)
        family, fy, fu = grade.family, grade.fy, grade.fu
        basic = Source(SourceKind.CODE, f"EN 1993-1-4:2025, Table 5.1, {form.designation}")
    result = average_strengths(
        ColdFormedInput(
            product=cold.product,
            family=family,
            fy=fy,
            fu=fu,
            elastic_modulus=form.elastic_modulus,
            thickness=cold.thickness,
            elongation_after_fracture=cold.elongation_after_fracture,
            area=cold.area,
            corner_radius=cold.corner_radius,
            bend_radius_as_2t=cold.bend_radius_as_2t,
            corners=cold.corners,
            b=cold.b,
            h=cold.h,
            d=cold.d,
            basic_source=basic,
        )
    )
    return Material.custom(
        family,
        result.fya,
        result.fua,
        form.elastic_modulus,
        "computed from 5.1.2.3 (f_ya, f_ua)",
        result.steps,
        ColdFormedInfo(cold.product.value, fy, fu, result.notes),
    )


def material_hint(model: CSMBilinearModel) -> str:
    ratio = model.strain_limit_ratio_c1
    governs = "15" if ratio >= 15 else "C₁ε_u/ε_y"
    return (
        f"E_sh/E = {model.hardening_ratio:.4f} · C₁ε_u/ε_y = {ratio:.1f} → "
        f"in tension (B.14) {governs} will govern."
    )


@dataclass(frozen=True)
class CoefficientRow:
    family: str
    c1: str
    c2: str
    c3: str
    selected: bool


def coefficient_rows(selected: StainlessFamily) -> list[CoefficientRow]:
    """Table B.1, with the row of the chosen family marked."""
    rows = []
    for family in StainlessFamily:
        c = csm_coefficients_for(family)
        rows.append(
            CoefficientRow(
                family.value.capitalize(),
                f"{c.c1:.2f}",
                f"{c.c2:.2f}",
                f"{c.c3:.2f}",
                family is selected,
            )
        )
    return rows


@dataclass(frozen=True)
class TensionForm:
    area: float  # mm²
    section_type: SectionType | None
    gamma_m0: float  # an input, never assumed
    has_holes: bool = False


def run_tension(model: CSMBilinearModel, form: TensionForm) -> TensionResult:
    """Raises a CSMError for invalid inputs or when CSM tension does not apply."""
    data = TensionInput(
        model=model,
        area=form.area,
        section_type=form.section_type,
        has_holes=form.has_holes,
        gamma_m0=form.gamma_m0,
    )
    result = CSMTension(data).calculate()
    return replace(result, frames=with_axial_force(result.frames, form.area))


# --- B.5: cross-section deformation capacity ---------------------------------------------


@dataclass(frozen=True)
class PlateForm:
    label: str
    width: float  # flat width b̄ [mm]
    thickness: float  # t [mm]
    k_sigma: float  # buckling factor, an input


class GeometryKind(Enum):
    """How the cross-section is described for B.5."""

    CHS = "circular hollow section"
    PLATES = "flat plates (enter each plate)"
    SIGMA_CR = "critical stress (numerical value)"
    TEMPLATE = "section template (8.2.2(5))"


class SigmaCrMethod(Enum):
    """How σ_cr,cs of a section template is found (B.5.2)."""

    PLATES = "the most slender plate (B.9)"
    FINITE_STRIP = "finite strip signature curve (B.5.2(2))"


class StripCase(Enum):
    """The stress pattern of the finite strip analysis: the load case it serves."""

    COMPRESSION = "compression"
    BENDING_MAJOR = "bending, major axis"
    BENDING_MINOR = "bending, minor axis"


@dataclass(frozen=True)
class GeometryForm:
    """The section as the user describes it. Which fields are used depends on `kind`."""

    kind: GeometryKind
    d: float | None = None
    t: float | None = None
    plates: tuple[PlateForm, ...] = ()
    sigma_cr_cs: float | None = None
    family: SectionFamily | None = None  # needed only when entering sigma_cr,cs
    # the section template (kind TEMPLATE): the shape, how it is made, and its typed dimensions [mm]
    shape: SectionType | None = None
    fabrication: Fabrication | None = None  # I-section, channel and T-section only
    h: float | None = None
    b: float | None = None
    tw: float | None = None
    tf: float | None = None
    r: float | None = None  # root radius of a rolled section
    s: float | None = None  # weld leg of a welded section
    c_stem: float | None = None  # T-section stem flat width: typed, no table draws it
    r_o: float | None = None  # RHS outer corner radius: section properties and drawing only
    k_sigma: Mapping[PlateRole, float] = field(default_factory=dict)  # one input per plate role
    # a template's σ_cr,cs: the plate route, or the finite strip under the load case's stresses
    sigma_cr_method: SigmaCrMethod = SigmaCrMethod.PLATES
    strip_case: StripCase = StripCase.COMPRESSION  # set by the compression and bending checks


@dataclass(frozen=True)
class DeformationForm:
    geometry: GeometryForm
    omega: float  # Ω, an input, never assumed
    poisson_ratio: float | None  # ν, an input; needed unless sigma_cr,cs is entered


@dataclass(frozen=True)
class DeformationOutcome:
    family: SectionFamily
    slenderness: SlendernessResult
    capacity: DeformationResult
    notes: tuple[str, ...]
    trace: CalcTrace
    template_plates: tuple[TemplatePlate, ...] = ()  # the plates a section template produced


def _require(kind: GeometryKind, **values: float | None) -> dict[str, float]:
    missing = [name for name, value in values.items() if value is None]
    if missing:
        raise MissingInputError(f"{kind.value}: please give {', '.join(missing)}.", tuple(missing))
    return {name: float(value) for name, value in values.items() if value is not None}


def build_template(geometry: GeometryForm, for_plates: bool = True) -> Template:
    """The typed dimensions as one of the six shapes. Raises InvalidSectionError for a gap.

    The T-section stem's flat width c_stem is needed for the plates only (`for_plates`); the
    section properties do not use it.
    """
    kind = GeometryKind.TEMPLATE
    shape = geometry.shape
    if shape is None:
        raise MissingInputError(f"{kind.value}: please give the section type.", ("section type",))
    if shape is SectionType.CHS:
        v = _require(kind, d=geometry.d, t=geometry.t)
        return CHS(v["d"], v["t"])
    if shape is SectionType.ANGLE:
        v = _require(kind, h=geometry.h, b=geometry.b, t=geometry.t)
        return Angle(v["h"], v["b"], v["t"], geometry.r)
    if shape is SectionType.RHS:
        v = _require(kind, h=geometry.h, b=geometry.b, t=geometry.t)
        return RHS(v["h"], v["b"], v["t"], geometry.r_o)
    fabrication = geometry.fabrication
    if fabrication is None:
        raise MissingInputError(
            f"{kind.value}: please give the fabrication (rolled or welded).", ("fabrication",)
        )
    corner = {"r": geometry.r} if fabrication is Fabrication.ROLLED else {"s": geometry.s}
    v = _require(kind, h=geometry.h, b=geometry.b, tw=geometry.tw, tf=geometry.tf, **corner)
    r, s = v.get("r"), v.get("s")
    if shape is SectionType.I_SECTION:
        return ISection(v["h"], v["b"], v["tw"], v["tf"], fabrication, r, s)
    if shape is SectionType.CHANNEL:
        return Channel(v["h"], v["b"], v["tw"], v["tf"], fabrication, r, s)
    c_stem = _require(kind, c_stem=geometry.c_stem)["c_stem"] if for_plates else geometry.c_stem
    return TSection(v["h"], v["b"], v["tw"], v["tf"], fabrication, c_stem, r, s)


def _template_slenderness(
    material: Material, geometry: GeometryForm, poisson: float | None
) -> tuple[SectionFamily, SlendernessResult, tuple[TemplatePlate, ...]]:
    """B.5.2 for a section template: c of each plate from the dimensions, k_sigma from the user."""
    kind = GeometryKind.TEMPLATE
    template = build_template(geometry)
    plates = template.plates()
    nu = _require(kind, **{"ν": poisson})["ν"]
    if isinstance(template, CHS):
        return (
            SectionFamily.CIRCULAR_HOLLOW,
            chs_slenderness(template.d, template.t, material, nu),
            (),
        )
    if geometry.sigma_cr_method is SigmaCrMethod.FINITE_STRIP:
        return SectionFamily.FLAT_PLATES, _strip_slenderness(material, template, geometry, nu), ()
    ks = _require(kind, **{f"k_σ of the {p.label}": geometry.k_sigma.get(p.role) for p in plates})
    elements = [
        PlateElement(p.label, p.c, p.thickness, ks[f"k_σ of the {p.label}"]) for p in plates
    ]
    return SectionFamily.FLAT_PLATES, plates_slenderness(elements, material, nu), plates


def _strip_slenderness(
    material: Material, template: Template, geometry: GeometryForm, nu: float
) -> SlendernessResult:
    """B.5.2(2): σ_cr,cs from the finite strip signature curve of the template, under the
    stresses of the load case. The solver is loaded only here (NumPy, pyCUFSM)."""
    from stainless_csm.buckling.signature import run_buckling
    from stainless_csm.buckling.strip_model import LoadCase

    case = LoadCase[geometry.strip_case.name]
    result = run_buckling(template, material.elastic_modulus, nu, case)
    if result.sigma_cr_cs is None:
        raise NotApplicableError(
            f"The finite strip gives no σ_cr,cs for this section: {result.no_value_reason}"
        )
    return strip_slenderness(result, material)


def with_strip_case(deformation: DeformationForm, case: StripCase) -> DeformationForm:
    """The section under the stresses of a load case, for the finite strip route."""
    geometry = deformation.geometry
    if geometry.sigma_cr_method is not SigmaCrMethod.FINITE_STRIP or geometry.strip_case is case:
        return deformation
    return replace(deformation, geometry=replace(geometry, strip_case=case))


def _bending_strip(axis: BendingAxis | None) -> StripCase:
    """The finite strip stresses of bending about `axis` (a tube has no axis: B.11 serves it)."""
    return StripCase.BENDING_MINOR if axis is BendingAxis.MINOR else StripCase.BENDING_MAJOR


def _build(
    material: Material, geometry: GeometryForm, poisson: float | None
) -> tuple[SectionFamily, SlendernessResult, tuple[TemplatePlate, ...]]:
    if geometry.kind is GeometryKind.TEMPLATE:
        return _template_slenderness(material, geometry, poisson)
    if geometry.sigma_cr_method is SigmaCrMethod.FINITE_STRIP:
        raise InvalidSectionError(
            "The finite strip route needs a section template (a standard shape with its "
            "dimensions). For plates typed one by one use B.9, or enter a σ_cr,cs."
        )
    family, result = build_slenderness(material, geometry, poisson)
    return family, result, ()


def build_slenderness(
    material: Material, geometry: GeometryForm, poisson: float | None
) -> tuple[SectionFamily, SlendernessResult]:
    """B.5.2: from the section description to sigma_cr,cs and the relative slenderness."""
    kind = geometry.kind
    if kind is GeometryKind.TEMPLATE:
        family, result, _ = _template_slenderness(material, geometry, poisson)
        return family, result
    if kind is GeometryKind.CHS:
        v = _require(kind, d=geometry.d, t=geometry.t, **{"ν": poisson})
        diameter, thickness, nu = v["d"], v["t"], v["ν"]
        return SectionFamily.CIRCULAR_HOLLOW, chs_slenderness(diameter, thickness, material, nu)
    if kind is GeometryKind.PLATES:
        nu = _require(kind, **{"ν": poisson})["ν"]
        elements = [PlateElement(p.label, p.width, p.thickness, p.k_sigma) for p in geometry.plates]
        return SectionFamily.FLAT_PLATES, plates_slenderness(elements, material, nu)
    v = _require(kind, sigma_cr_cs=geometry.sigma_cr_cs)
    if geometry.family is None:
        raise MissingInputError(
            f"{kind.value}: please give the section family.", ("section family",)
        )
    return geometry.family, direct_slenderness(v["sigma_cr_cs"], material)


def run_deformation_capacity(model: CSMBilinearModel, form: DeformationForm) -> DeformationOutcome:
    """B.5: slenderness, then the base curve. Out-of-range slenderness is reported, not raised."""
    family, slenderness, template_plates = _build(model.material, form.geometry, form.poisson_ratio)
    capacity = CSMDeformationCapacity(
        model, family, slenderness.slenderness, form.omega
    ).calculate()
    notes = []
    if slenderness.source is SigmaCrSource.PLATE_B9:
        notes.append(
            "σ_cr,cs is taken as the critical stress of the most slender plate, which is "
            "conservative (B.5.2(3)); a numerical value is usually higher. The buckling "
            "factor k_σ of each plate is your input."
        )
    elif slenderness.source is SigmaCrSource.CHS_B11:
        notes.append("σ_cr,c from Formula B.11, valid for compression and bending.")
    elif slenderness.source is SigmaCrSource.FINITE_STRIP and slenderness.buckling is not None:
        notes.extend(slenderness.buckling.notes)
    if template_plates:
        notes.insert(
            0,
            "The flat width c of each plate is derived from the section dimensions as 8.2.2(5) "
            "and Tables 7.2 to 7.4 draw it; the working names the source of each. The buckling "
            "factor k_σ of each plate is your input.",
        )
    trace = CalcTrace(plate.step for plate in template_plates)
    for step in slenderness.trace:
        trace.add(step)
    for step in capacity.trace:
        trace.add(step)
    return DeformationOutcome(family, slenderness, capacity, tuple(notes), trace, template_plates)


# --- Section properties: reference values from the template dimensions --------------------------


def run_section_properties(geometry: GeometryForm) -> SectionProperties:
    """A, centroid, I, W_el, W_pl, plastic axes and the shear centre from the typed dimensions.

    Geometry only, not a rule of EN 1993-1-4: the result enters no calculation unless the user
    copies a value into an input. Raises InvalidSectionError for a gap or an impossible shape.
    """
    return section_properties(build_template(geometry, for_plates=False))


def run_custom_properties(nodes: list[CustomNode], links: list[CustomLink]) -> SectionProperties:
    """The same properties for a section typed as nodes and links (the Custom route)."""
    return custom_section_properties(nodes, links)


def run_custom_detection(nodes: list[CustomNode], links: list[CustomLink]) -> DetectedSection:
    """The type, symmetry, dimensions and plate roles of a section typed as nodes and links.

    Geometry, not a rule of EN 1993-1-4. Raises InvalidSectionError for a table that cannot be
    drawn.
    """
    return detect_custom_section(nodes, links)


# --- a custom section in a check: the detection, and where a typed choice differs from it -------


@dataclass(frozen=True)
class CustomSectionCheck:
    """What the drawing of a custom section says about the check, and what was used.

    `symmetric` is what B.6.3.2 or B.6.3.3 used for the axis of bending (the typed override, or
    the detection); `shape_matches` is None when nothing was detected, True when the detected
    shape is the section type the user chose.
    """

    detected: DetectedSection | None
    symmetric: bool | None = None
    symmetry_source: str | None = None  # "detected from the drawing" or "typed by you"
    shape_matches: bool | None = None
    notes: tuple[str, ...] = ()
    steps: tuple[CalcStep, ...] = ()


_DRAWING_SOURCE = Source(
    SourceKind.DERIVED,
    "Derived from your nodes and links (typed): geometry, not a rule of EN 1993-1-4",
)
_DETECTED = "detected from the drawing"
_TYPED = "typed by you"


def _detect_for_check(
    nodes: tuple[CustomNode, ...], links: tuple[CustomLink, ...]
) -> tuple[DetectedSection | None, list[str]]:
    """The detection, or a note saying why there is none (the table cannot be drawn)."""
    try:
        return detect_custom_section(list(nodes), list(links)), []
    except InvalidSectionError as error:
        return None, [f"The type and symmetry of the section were not detected: {error}"]


def _shape_notes(
    detected: DetectedSection, chosen: SectionType | None
) -> tuple[list[str], bool | None]:
    """Notes on the detected shape against the section type the user chose (the choice wins)."""
    if detected.shape is None:
        reason = detected.reason or "it matches none of them"
        return (
            [
                "The geometry of your nodes and links is not one of the Annex B shapes (B.2): "
                f"{reason}"
                + (f" The section type you chose ({chosen.value}) is used." if chosen else "")
            ],
            None if chosen is None else False,
        )
    if chosen is None:
        return [f"Detected from your nodes and links: {detected.description}."], None
    if detected.shape is chosen:
        return [f"Detected from your nodes and links: {detected.description}."], True
    return (
        [
            f"Your nodes and links look like {_article(detected.description)}, but the section "
            f"type is {chosen.value}. Your choice is used; Table B.2 and the symmetry follow "
            "the section type you chose and the drawing as noted."
        ],
        False,
    )


def _article(description: str) -> str:
    return ("an " if description[:1].lower() in "aeiou" else "a ") + description


def _flag(value: bool | None) -> float:
    return 1.0 if value else 0.0


def _ratio_matters(section_type: SectionType, axis: BendingAxis | None) -> bool:
    """True where Table B.2 gives different α for different h/b for this shape and axis."""
    return any(
        row.section_type == section_type.value
        and (row.axis == "any" or (axis is not None and row.axis == axis.value))
        and (row.ratio_min is not None or row.ratio_max is not None)
        for row in table_b2_rows()
    )


# --- B.6.2: compression ----------------------------------------------------------------------


@dataclass(frozen=True)
class CompressionForm:
    """The B.5 inputs of the section, plus the area and γM0 (inputs, never assumed)."""

    deformation: DeformationForm
    area: float  # mm²
    gamma_m0: float
    # the outline of a custom section: only for the detection of its type (B.2), never an input
    custom_nodes: tuple[CustomNode, ...] = ()
    custom_links: tuple[CustomLink, ...] = ()


@dataclass(frozen=True)
class CompressionOutcome:
    deformation: DeformationOutcome
    result: CompressionResult
    trace: CalcTrace  # B.4, then the B.5 steps the result depends on, then B.6.2
    custom: CustomSectionCheck | None = None  # a custom section: its detection


def run_compression(model: CSMBilinearModel, form: CompressionForm) -> CompressionOutcome:
    """B.5 for the section, then B.6.2. Raises a CSMError for invalid inputs, or NotApplicableError
    when the section is beyond the B.5 slenderness limit."""
    deformation = with_strip_case(form.deformation, StripCase.COMPRESSION)
    outcome = run_deformation_capacity(model, deformation)
    data = CompressionInput(
        model=model, deformation=outcome.capacity, area=form.area, gamma_m0=form.gamma_m0
    )
    result = CSMCompression(data).calculate()
    result = replace(result, frames=with_axial_force(result.frames, form.area))
    trace = CalcTrace(model.trace.steps)
    for step in outcome.trace:
        trace.add(step)
    for step in result.trace:
        if step.clause == "B.6.2":
            trace.add(step)
    custom = None
    if form.custom_links:
        detected, notes = _detect_for_check(form.custom_nodes, form.custom_links)
        if detected is not None:
            shape_notes, _ = _shape_notes(detected, None)
            notes += shape_notes
        custom = CustomSectionCheck(detected, notes=tuple(notes))
    return CompressionOutcome(outcome, result, trace, custom)


# --- 7.4.3.5: CSM strain limits for the plastic zone method ---------------------------------


@dataclass(frozen=True)
class PlasticZoneForm:
    """The B.5 inputs of the section, the material-model route and the values to check (all typed,
    none assumed). V_Ed with V_pl,Rd, and F_d with F_Rk and γ_M1, are optional groups."""

    deformation: DeformationForm  # geometry, Ω and ν
    section_type: SectionType
    route: MaterialRoute
    eps_ed: float | None  # None: L_b,cs and `elements` are averaged (7.4.3.5(4), (5))
    sigma: float | None = None
    v_ed: float | None = None
    v_pl_rd: float | None = None
    f_d: float | None = None
    f_rk: float | None = None
    gamma_m1: float | None = None
    custom_nodes: tuple[CustomNode, ...] = ()
    custom_links: tuple[CustomLink, ...] = ()
    l_b_cs: float | None = None  # typed: its source is outside the standard's text
    elements: tuple[StrainElement, ...] = ()
    analysis_method: AnalysisMethod | None = None  # M4 and M5 require E = 191 000 N/mm²


@dataclass(frozen=True)
class PlasticZoneOutcome:
    deformation: DeformationOutcome
    result: PlasticZoneResult
    trace: CalcTrace  # B.4, the B.5 slenderness steps, then 7.4.3.5
    notes: tuple[str, ...]
    custom: CustomSectionCheck | None = None
    warnings: tuple[str, ...] = ()


def run_plastic_zone(model: CSMBilinearModel, form: PlasticZoneForm) -> PlasticZoneOutcome:
    """Scope of 7.4.3.5(1), B.5 slenderness, then the strain limit and the printed criteria.
    Raises NotApplicableError for another section, an asymmetric custom section or λ_p,cs > 1,0."""
    scope = (
        "7.4.3.5(1) covers doubly-symmetric I-sections and rectangular hollow sections only "
        f"({form.section_type.value} is outside it). Use the cross-section checks of 8.2 or "
        "Annex B instead."
    )
    if form.section_type.value not in SCOPE_SECTIONS:
        raise NotApplicableError(scope)
    geometry = form.deformation.geometry
    if geometry.kind is GeometryKind.CHS:
        raise NotApplicableError(scope)
    if geometry.kind is GeometryKind.TEMPLATE and geometry.shape is not form.section_type:
        raise InvalidSectionError(
            f"The section template is {geometry.shape.value if geometry.shape else 'not set'} but "
            f"the section type is {form.section_type.value}."
        )
    notes: list[str] = []
    custom = None
    if form.custom_links:
        detected, detect_notes = _detect_for_check(form.custom_nodes, form.custom_links)
        notes += detect_notes
        if detected is None or detected.shape not in (SectionType.I_SECTION, SectionType.RHS):
            raise NotApplicableError(
                scope + " Your nodes and links were not detected as an I-section or a "
                "rectangular hollow section."
            )
        if not (detected.symmetric_about_y and detected.symmetric_about_z):
            raise NotApplicableError(
                "7.4.3.5(1) covers doubly-symmetric sections: your nodes and links are "
                f"{_article(detected.description)}, symmetric about one axis or none."
            )
        shape_notes, _ = _shape_notes(detected, form.section_type)
        notes += shape_notes
        custom = CustomSectionCheck(detected, notes=tuple(notes))
    elif geometry.kind is not GeometryKind.TEMPLATE:
        notes.append(
            "That the section is doubly symmetric is your statement: the plates or the σ_cr,cs "
            "you typed cannot show it."
        )
    outcome = run_deformation_capacity(model, form.deformation)
    if outcome.family is not SectionFamily.FLAT_PLATES:
        raise NotApplicableError(scope)
    data = PlasticZoneInput(
        model=model,
        slenderness=outcome.slenderness.slenderness,
        omega=form.deformation.omega,
        route=form.route,
        eps_ed=form.eps_ed,
        sigma=form.sigma,
        v_ed=form.v_ed,
        v_pl_rd=form.v_pl_rd,
        f_d=form.f_d,
        f_rk=form.f_rk,
        gamma_m1=form.gamma_m1,
        l_b_cs=form.l_b_cs,
        elements=form.elements,
        analysis_method=form.analysis_method,
    )
    result = CSMPlasticZone(data).calculate()
    trace = CalcTrace(model.trace.steps)
    for plate in outcome.template_plates:
        trace.add(plate.step)
    for step in outcome.slenderness.trace:
        trace.add(step)
    for step in result.trace:
        if step.clause == "7.4.3.5":
            trace.add(step)
    notes = [*outcome.notes, *notes, *result.notes]
    return PlasticZoneOutcome(outcome, result, trace, tuple(notes), custom, result.warnings)


# --- 9.1 and 9.2: serviceability, secant modulus and deflection ----------------------------


@dataclass(frozen=True)
class DeflectionForm:
    """σ_1 and σ_2 at the serviceability load (typed magnitudes). The deflection with E and the
    visual distortion group (σ_com,Ed,ser with the section, ν and σ_cr,dist) are optional."""

    sigma_1: float
    sigma_2: float
    deflection_e: float | None = None
    sigma_com: float | None = None
    geometry: GeometryForm | None = None  # for σ_cr,cs (B.9, B.11, or typed), with sigma_com
    poisson_ratio: float | None = None
    sigma_cr_dist: float | None = None


@dataclass(frozen=True)
class DeflectionOutcome:
    result: DeflectionResult
    slenderness: SlendernessResult | None
    template_plates: tuple[TemplatePlate, ...]
    trace: CalcTrace
    notes: tuple[str, ...]


def run_deflection(material: Material, form: DeflectionForm) -> DeflectionOutcome:
    """Formulae (9.1) and (9.2); 9.1(3) when σ_com,Ed,ser is given. Nothing is assumed:
    σ_cr,cs comes from the section you describe (B.9, B.11) or your numerical value."""
    slenderness: SlendernessResult | None = None
    template_plates: tuple[TemplatePlate, ...] = ()
    notes: list[str] = []
    sigma_cr_cs: float | None = None
    label = ""
    if form.sigma_com is not None:
        if form.geometry is None:
            raise MissingInputError(
                "9.1(3): to check visual distortion, describe the section (for σ_cr,cs) "
                "or give σ_cr,cs.",
                ("section",),
            )
        _, slenderness, template_plates = _build(material, form.geometry, form.poisson_ratio)
        sigma_cr_cs = slenderness.sigma_cr_cs
        label = slenderness.source.value
        if slenderness.source is SigmaCrSource.PLATE_B9:
            notes.append(
                "σ_cr,cs is the critical stress of the most slender plate, Formula (B.9) as "
                "9.1(4) allows; it is conservative. The buckling factor k_σ of each plate is "
                "your input."
            )
    elif form.geometry is not None:
        notes.append("The section was given without σ_com,Ed,ser: 9.1(3) was not checked.")
    data = DeflectionInput(
        material=material,
        sigma_1=form.sigma_1,
        sigma_2=form.sigma_2,
        deflection_e=form.deflection_e,
        sigma_com=form.sigma_com,
        sigma_cr_cs=sigma_cr_cs,
        sigma_cr_cs_label=label,
        sigma_cr_dist=form.sigma_cr_dist,
    )
    result = CSMDeflection(data).calculate()
    trace = CalcTrace(plate.step for plate in template_plates)
    if slenderness is not None:
        for step in slenderness.trace:
            if step.symbol.startswith("σ_cr"):
                trace.add(step)
    for step in result.trace:
        trace.add(step)
    return DeflectionOutcome(result, slenderness, template_plates, trace, (*notes, *result.notes))


# --- B.6.3: bending about an axis of symmetry -----------------------------------------------


@dataclass(frozen=True)
class BendingForm:
    """The section in bending: its B.5 inputs with the k_σ (or σ_cr,cs) of the *bending* stress
    pattern, the axis, W_el, W_pl, γM0 and λ_LT (all inputs, never assumed). For 0.2 < λ_LT <= 0.4,
    B.18 also needs M_c,Rd of 8.2.4: typed it wins; left out it is computed for a section template
    (classification of 7.5, effective widths of 8.2.2, Formula (8.8)). For a shape about an axis
    that is not one of symmetry (B.6.3.3) `neutral_axis` is required, and w_el is the modulus
    relative to the fibre that yields first."""

    deformation: DeformationForm
    section_type: SectionType
    axis: BendingAxis | None  # None only for a circular hollow section
    # mm³ about the axis of bending. None takes the value from the section's own properties (a
    # template or the nodes and links): the smaller elastic modulus, that of the fibre that yields
    # first (B.6.3.3(1)). A typed value always wins.
    w_el: float | None
    w_pl: float | None  # mm³
    gamma_m0: float
    lambda_lt: float
    # M_c,Rd of 8.2.4 in N mm: needed only for 0.2 < λ_LT <= 0.4 (B.18). Typed, it wins; left out,
    # it is computed from the section template (8.2.4) and the trace says so
    m_c_rd: float | None = None
    # B.6.3.3: the typed depth and neutral-axis positions, measured from the extreme tension fibre
    neutral_axis: NeutralAxisInput | None = None
    # None: the type table decides if the section is symmetric about the axis; False sends it
    # through B.6.3.3 (e.g. a custom I-section with unequal flanges), True through B.6.3.2
    symmetric_about_axis: bool | None = None
    # the outline of a custom section, for the stress through the depth and the forces (never a
    # resistance); a template gives its own
    custom_nodes: tuple[CustomNode, ...] = ()
    custom_links: tuple[CustomLink, ...] = ()
    # compression at the bottom edge of the drawing: the section is turned over
    hogging: bool = False


ModulusSource = Literal["typed", "section properties"]


@dataclass(frozen=True)
class BendingOutcome:
    deformation: DeformationOutcome  # B.5 for the section in bending
    result: BendingResult
    trace: CalcTrace  # B.4, then the B.5 steps the result depends on, then B.6.3
    custom: CustomSectionCheck | None = None  # a custom section: its detection and what was used
    w_el: float = 0.0  # the W_el and W_pl used, mm³
    w_pl: float = 0.0
    w_el_source: ModulusSource = "typed"
    w_pl_source: ModulusSource = "typed"
    moduli_notes: tuple[str, ...] = ()  # which fibre, and that hogging uses the same value
    m_c_rd_computed: ComputedMcRd | None = None  # B.18 with M_c,Rd computed by 8.2.4, not typed


@dataclass(frozen=True)
class _CustomUse:
    """What a bending check takes from the drawing of a custom section."""

    check: CustomSectionCheck | None = None
    h_over_b: float | None = None
    legs_equal: bool | None = None


def _bending_use(form: BendingForm) -> _CustomUse:
    """Detect the custom section and decide the symmetry, h/b and legs that Table B.2 and B.6.3
    use. A typed `symmetric_about_axis` and the typed section type always win; where they differ
    from the drawing a note and a trace step say so."""
    detected, notes = _detect_for_check(form.custom_nodes, form.custom_links)
    if detected is None:
        return _CustomUse(CustomSectionCheck(None, notes=tuple(notes)))
    shape_notes, matches = _shape_notes(detected, form.section_type)
    notes += shape_notes
    steps: list[CalcStep] = []
    if matches is not None:
        steps.append(
            CalcStep(
                "shape_ok",
                "Detected shape is the section type chosen (1 = yes, 0 = no)",
                "B.2",
                "detected shape = chosen section type",
                f"{detected.description} against {form.section_type.value} → "
                f"{'same' if matches else 'different; your choice is used'}",
                _flag(matches),
                units.DIMENSIONLESS,
                source=_DRAWING_SOURCE,
            )
        )
    symmetric, source = (
        form.symmetric_about_axis,
        _TYPED if form.symmetric_about_axis is not None else None,
    )
    if form.axis is not None:
        letter = _drawn_axis(detected, form.axis)
        drawn = detected.symmetric_about(letter)
        name = "y-y" if letter == "y" else "z-z"
        where = f"{form.axis.value} axis ({name})"
        steps.append(
            CalcStep(
                "sym_axis",
                f"Section symmetric about the {where} (1 = yes, 0 = no): every link mirrored "
                "in the centroidal axis",
                "B.6.3.3",
                "mirrored links = drawn links",
                f"{where}: the mirrored links {'match' if drawn else 'do not match'} the drawn "
                "links"
                f" → {'symmetric: B.6.3.2' if drawn else 'not symmetric: B.6.3.3'}",
                _flag(drawn),
                units.DIMENSIONLESS,
                source=_DRAWING_SOURCE,
            )
        )
        if symmetric is None:
            symmetric, source = drawn, _DETECTED
            notes.append(
                f"The drawing is {'' if drawn else 'not '}symmetric about the {where}: "
                + ("B.6.3.2 applies." if drawn else "B.6.3.3 applies.")
            )
        elif symmetric != drawn:
            notes.append(
                f"You set the section as {'' if symmetric else 'not '}symmetric about the "
                f"{where}, but the drawing is {'' if drawn else 'not '}symmetric about it. "
                "Your choice is used."
            )
            steps.append(
                CalcStep(
                    "sym_axis [your choice]",
                    f"Symmetry about the {where} as you set it (1 = yes, 0 = no)",
                    "B.6.3.3",
                    "typed",
                    f"you set {'symmetric' if symmetric else 'not symmetric'}; the drawing is "
                    f"{'symmetric' if drawn else 'not symmetric'}",
                    _flag(symmetric),
                    units.DIMENSIONLESS,
                    source=user_input(),
                )
            )
        else:
            source = _TYPED
    h_over_b, legs_equal = _table_inputs(form, detected, notes, steps)
    check = CustomSectionCheck(detected, symmetric, source, matches, tuple(notes), tuple(steps))
    return _CustomUse(check, h_over_b, legs_equal)


def _drawn_axis(detected: DetectedSection, axis: BendingAxis) -> str:
    """The centroidal axis ("y" or "z") the bending axis is, given how the section is drawn."""
    major = detected.major_axis or "y"
    if axis is BendingAxis.MAJOR:
        return major
    return "z" if major == "y" else "y"


def _table_inputs(
    form: BendingForm, detected: DetectedSection, notes: list[str], steps: list[CalcStep]
) -> tuple[float | None, bool | None]:
    """h/b and equal legs for Table B.2 from the drawing, where the table asks for them."""
    h_over_b = legs_equal = None
    if _ratio_matters(form.section_type, form.axis):
        if detected.shape is form.section_type and detected.h_over_b is not None:
            h_over_b = detected.h_over_b
            h, b = detected.dimensions["h"], detected.dimensions["b"]
            origin = "the overall size of the detected shape"
        else:
            h, b = detected.height, detected.width
            h_over_b = h / b
            origin = "the height and width of the drawing's bounding box"
            notes.append(
                f"Table B.2 needs h/b: it is taken from {origin} ({h:g} / {b:g}) because the "
                "drawing is not detected as the section type you chose."
            )
        steps.append(
            CalcStep(
                "h/b [drawing]",
                f"Aspect ratio h/b of Table B.2 from {origin}",
                "B.6.3.2",
                "h / b",
                f"{h:g} / {b:g} = {h_over_b:.4g}",
                h_over_b,
                units.DIMENSIONLESS,
                source=_DRAWING_SOURCE,
            )
        )
    if form.section_type is SectionType.ANGLE and detected.shape is SectionType.ANGLE:
        legs_equal = detected.legs_equal
        steps.append(
            CalcStep(
                "legs_eq",
                "Equal legs of the angle (1 = equal, 0 = unequal) for Table B.2",
                "B.6.3.2",
                "same length and thickness",
                f"{detected.description} → {'equal' if legs_equal else 'unequal'} legs",
                _flag(legs_equal),
                units.DIMENSIONLESS,
                source=_DRAWING_SOURCE,
            )
        )
    return h_over_b, legs_equal


def _outline(geometry: GeometryForm, form: BendingForm) -> list[Loop] | None:
    """The section's outline where there is one: a template, or the nodes and links of a custom
    section. With plates typed one by one, or a typed σ_cr,cs, there is none. Never an input to a
    resistance: it only draws the stress through the depth and the forces of the stress block."""
    try:
        if form.custom_links:
            return custom_loops(list(form.custom_nodes), list(form.custom_links))
        if geometry.kind is GeometryKind.TEMPLATE:
            return outline(build_template(geometry, for_plates=False))
    except InvalidSectionError:
        return None
    return None


def _angle_bending(form: BendingForm, loops: list[Loop] | None) -> PrincipalBending | None:
    """An angle bends about its principal axes u (major) and v (minor), which are tilted to its
    legs: the depth, axis positions and moduli about the chosen one. None for any other shape."""
    if form.section_type is not SectionType.ANGLE or loops is None:
        return None
    principal = principal_axes_of(loops)
    return principal.about_v if form.axis is BendingAxis.MINOR else principal.about_u


def _depth_normal(form: BendingForm, angle: PrincipalBending | None = None) -> tuple[float, float]:
    """The unit vector from the tension edge to the compression edge, in the outline's axes.

    The outline has y to the right and z up. The Stage draws bending about the major axis with the
    depth along z, and about the minor axis turned a quarter, so its depth runs along -y (the
    drawing turns (x, y) to (y, -x)). An angle bends about a principal axis: its depth runs along
    v (about u) or −u (about v), and the Stage turns it so. Hogging has the compression at the
    other edge.
    """
    sign = -1.0 if form.hogging else 1.0
    if angle is not None:
        return (sign * angle.normal[0], sign * angle.normal[1])
    return (-sign, 0.0) if form.axis is BendingAxis.MINOR else (0.0, sign)


def _with_forces(
    frames: StageFrames,
    loops: list[Loop] | None,
    form: BendingForm,
    angle: PrincipalBending | None = None,
) -> StageFrames:
    """The forces of the stress block over the outline; the frames as they are where there is no
    outline, or the section is unsymmetric and the frames could not find its neutral axis."""
    if loops is None:
        return frames
    try:
        return with_resultants(frames, loops, _depth_normal(form, angle))
    except ValueError:
        return frames


@dataclass(frozen=True)
class _Moduli:
    w_el: float
    w_pl: float
    w_el_source: ModulusSource
    w_pl_source: ModulusSource
    w_el_from_section: str | None
    notes: tuple[str, ...]
    steps: tuple[CalcStep, ...]


def _section_axis(form: BendingForm, custom: CustomSectionCheck | None) -> str:
    """The centroidal axis of the section properties ("y" or "z") that the bending axis is."""
    geometry = form.deformation.geometry
    if form.axis is None:
        return "y"  # a circular hollow section: every axis is the same
    if form.custom_links and geometry.kind is not GeometryKind.TEMPLATE:
        detected = None if custom is None else custom.detected
        if detected is None:
            raise InvalidSectionError(
                "W_el and W_pl cannot be taken from the drawing: it is not detected as one of "
                "the Annex B shapes, so its major axis is not known. Type W_el and W_pl."
            )
        return _drawn_axis(detected, form.axis)
    major = "y"
    if form.section_type is SectionType.RHS and (geometry.b or 0) > (geometry.h or 0):
        major = "z"  # a template RHS lies with its longer side along y
    if form.axis is BendingAxis.MAJOR:
        return major
    return "z" if major == "y" else "y"


def _resolve_moduli(form: BendingForm, custom: CustomSectionCheck | None) -> _Moduli:
    """W_el and W_pl: typed values win; any that is missing comes from the section properties of
    the template or of the nodes and links (the same numbers the section-properties endpoint
    gives). W_el is the smaller modulus about the axis: the fibre farthest from the centroid
    yields first, in either direction of bending, so hogging has the same value (B.6.3.3(1))."""
    if form.w_el is not None and form.w_pl is not None:
        return _Moduli(form.w_el, form.w_pl, "typed", "typed", None, (), ())
    geometry = form.deformation.geometry
    if form.custom_links:
        props = run_custom_properties(list(form.custom_nodes), list(form.custom_links))
        origin = "the nodes and links you drew"
    elif geometry.kind is GeometryKind.TEMPLATE:
        props = run_section_properties(geometry)
        origin = "the section template"
    elif geometry.kind is GeometryKind.CHS:
        v = _require(geometry.kind, d=geometry.d, t=geometry.t)
        props = section_properties(CHS(v["d"], v["t"]))
        origin = "the tube dimensions"
    else:
        raise MissingInputError(
            "Give W_el and W_pl, or describe the section as a template or as nodes and links so "
            "that they are taken from its properties.",
            ("W_el", "W_pl"),
        )
    if form.section_type is SectionType.ANGLE:
        # an angle bends about its principal axes (B.6.3.3): u-u major, v-v minor
        if props.principal is None:
            raise InvalidSectionError("The principal axes of the angle could not be found.")
        minor = form.axis is BendingAxis.MINOR
        about = props.principal.about_v if minor else props.principal.about_u
        across = "u" if minor else "v"
        # the low edge along the depth direction is at +u (about v) or −v (about u)
        low, high = (f"+{across}", f"−{across}") if minor else (f"−{across}", f"+{across}")
        sides = {f"{low} edge": about.w_el_low, f"{high} edge": about.w_el_high}
        w_pl_section = about.w_pl
        axis_name = "v-v" if minor else "u-u"
    else:
        letter = _section_axis(form, custom)
        if letter == "y":
            sides = {"top": props.w_el_y_top, "bottom": props.w_el_y_bottom}
            w_pl_section = props.w_pl_y
        else:
            sides = {"left": props.w_el_z_left, "right": props.w_el_z_right}
            w_pl_section = props.w_pl_z
        axis_name = f"{letter}-{letter}"
    fibre = min(sides, key=lambda side: sides[side])
    w_el_section = sides[fibre]
    notes: list[str] = []
    steps: list[CalcStep] = []
    w_el, from_section = form.w_el, None
    w_el_source: ModulusSource = "typed"
    if w_el is None:
        w_el, w_el_source = w_el_section, "section properties"
        from_section = (
            f"Computed from {origin} (geometry, not a rule of EN 1993-1-4): W_el = I / e of the "
            f"fibre that yields first, the {fibre} fibre about {axis_name} (B.6.3.3(1))"
        )
        other = ", ".join(f"{side} {value:.6g}" for side, value in sides.items())
        steps.append(
            CalcStep(
                "W_el [section properties]",
                f"elastic modulus of the fibre that yields first, from {origin}: the smaller of "
                f"the two ({other} mm³), the {fibre} fibre about {axis_name}",
                "B.6.3.3(1)",
                "min(I / e)",
                f"min({other}) = {w_el_section:.6g}",
                w_el_section,
                "mm³",
                tex(r"W_{el} = \min\frac{I}{e} = <w>\,\mathrm{mm^3}", w=w_el_section),
                Source(SourceKind.DERIVED, from_section),
            )
        )
        notes.append(
            f"W_el = {w_el_section:.6g} mm³ is taken from {origin}: the {fibre} fibre about "
            f"{axis_name} is the farthest from the centroid and yields first, in either "
            "direction of bending (the steel has the same yield strength in tension and "
            "compression), so hogging uses the same value. Type W_el to use another."
        )
    w_pl = form.w_pl
    w_pl_source: ModulusSource = "typed"
    if w_pl is None:
        w_pl, w_pl_source = w_pl_section, "section properties"
        steps.append(
            CalcStep(
                "W_pl [section properties]",
                f"plastic section modulus about {axis_name}, from {origin}",
                "B.6.3.2(1)",
                "S of the equal-area axis",
                f"{w_pl_section:.6g}",
                w_pl_section,
                "mm³",
                tex(r"W_{pl} = <w>\,\mathrm{mm^3}", w=w_pl_section),
                Source(
                    SourceKind.DERIVED,
                    f"Computed from {origin} (geometry, not a rule of EN 1993-1-4): the plastic "
                    f"modulus about {axis_name}",
                ),
            )
        )
        notes.append(
            f"W_pl = {w_pl_section:.6g} mm³ is taken from {origin} about {axis_name}. "
            "Type W_pl to use another."
        )
    return _Moduli(w_el, w_pl, w_el_source, w_pl_source, from_section, tuple(notes), tuple(steps))


def run_bending(model: CSMBilinearModel, form: BendingForm) -> BendingOutcome:
    """The λ_LT gate of B.6.3.1, B.5 for the section in bending, then B.19 or B.20 with Table B.2.

    Raises a CSMError for invalid inputs, NotApplicableError for λ_LT above 0.4 or a section beyond
    the B.5 slenderness limit, and InvalidSectionError for a missing B.6.3.3 input.
    """
    check_scope(form.section_type, form.axis, form.lambda_lt)
    geometry = form.deformation.geometry
    use = _CustomUse()
    if form.custom_links and geometry.kind is not GeometryKind.TEMPLATE:
        use = _bending_use(form)
    custom = use.check
    symmetric = form.symmetric_about_axis if custom is None else custom.symmetric
    _require_neutral_axis(form, symmetric, custom)
    if geometry.kind is GeometryKind.TEMPLATE and geometry.shape is not form.section_type:
        raise InvalidSectionError(
            "The section template and the section type of the bending check are different shapes."
        )
    moduli = _resolve_moduli(form, custom)
    m_c_rd, m_c_rd_computed = form.m_c_rd, None
    if m_c_rd is None and interpolates(form.lambda_lt):
        m_c_rd_computed = _computed_m_c_rd(model, form, moduli)
        m_c_rd = m_c_rd_computed.value
    outcome = run_deformation_capacity(
        model, with_strip_case(form.deformation, _bending_strip(form.axis))
    )
    loops = _outline(geometry, form)
    angle_axis = _angle_bending(form, loops)
    circular = outcome.family is SectionFamily.CIRCULAR_HOLLOW
    if circular is not (form.section_type is SectionType.CHS):
        raise InvalidSectionError(
            "A circular hollow section is checked as a tube (B.10, B.11) and every other section "
            "as flat plates: the section type and the way the slenderness is given do not match."
        )
    template = geometry.kind is GeometryKind.TEMPLATE
    h_over_b = geometry.h / geometry.b if template and geometry.h and geometry.b else None
    angle = template and form.section_type is SectionType.ANGLE
    legs_equal = geometry.h == geometry.b if angle else None
    if not template and custom is not None:
        h_over_b, legs_equal = use.h_over_b, use.legs_equal
    data = BendingInput(
        model=model,
        deformation=outcome.capacity,
        section_type=form.section_type,
        axis=form.axis,
        w_el=moduli.w_el,
        w_pl=moduli.w_pl,
        gamma_m0=form.gamma_m0,
        lambda_lt=form.lambda_lt,
        m_c_rd=m_c_rd,
        m_c_rd_computed=None if m_c_rd_computed is None else _computed_label(m_c_rd_computed),
        neutral_axis=form.neutral_axis,
        symmetric_about_axis=symmetric,
        w_el_from_section=moduli.w_el_from_section,
        h_over_b=h_over_b,
        legs_equal=legs_equal,
        profile=None if loops is None else WidthProfile(loops, _depth_normal(form, angle_axis)),
    )
    result = CSMBending(data).calculate()
    result = replace(result, frames=_with_forces(result.frames, loops, form, angle_axis))
    trace = CalcTrace(model.trace.steps)
    for step in outcome.trace:
        trace.add(step)
    if custom is not None:
        for step in custom.steps:
            trace.add(step)
    for step in moduli.steps:
        trace.add(step)
    if m_c_rd_computed is not None:
        for step in m_c_rd_computed.trace:
            trace.add(step)
    for step in result.trace:
        if step.clause in BENDING_CLAUSES:
            trace.add(step)
    return BendingOutcome(
        outcome,
        result,
        trace,
        custom,
        moduli.w_el,
        moduli.w_pl,
        moduli.w_el_source,
        moduli.w_pl_source,
        moduli.notes,
        m_c_rd_computed,
    )


def _computed_label(computed: ComputedMcRd) -> str:
    """The short text the B.18 step carries: class, modulus and axis of the 8.2.4 computation."""
    return f"Class {computed.section_class}, {computed.basis}, about {computed.axis}"


def _computed_m_c_rd(model: CSMBilinearModel, form: BendingForm, moduli: _Moduli) -> ComputedMcRd:
    """M_c,Rd of 8.2.4 for B.18 when the user did not type it, from the section template.

    The classification (7.5, Tables 7.2 to 7.4), the effective widths of a Class 4 section (8.2.2)
    and Formula (8.8) use the W_el and W_pl of this run, f_y of the material and the typed γM0.
    A section without a template (flat plates, a critical stress, nodes and links) cannot be
    handled: the typed requirement stays, with the reason.
    """
    geometry = form.deformation.geometry
    try:
        if form.custom_links and geometry.kind is not GeometryKind.TEMPLATE:
            raise NormalMethodUnavailable(
                "the section is a custom shape drawn as nodes and links, which has no plates "
                "to classify"
            )
        if geometry.kind is GeometryKind.TEMPLATE:
            template = build_template(geometry)
            about = _section_axis(form, None)
        elif geometry.kind is GeometryKind.CHS:
            v = _require(geometry.kind, d=geometry.d, t=geometry.t)
            template = CHS(v["d"], v["t"])
            about = "y"
        else:
            raise NormalMethodUnavailable(
                "the section is given as flat plates or as a critical stress, not as a section "
                "template, so its plates are not drawn and cannot be classified"
            )
        return computed_m_c_rd(
            template,
            f_y=model.material.fy,
            gamma_m0=form.gamma_m0,
            about=about,
            w_el=moduli.w_el,
            w_pl=moduli.w_pl,
        )
    except NormalMethodUnavailable as error:
        raise MissingInputError(
            f"Please give M_c,Rd, the bending resistance of 8.2.4: λ_LT = {form.lambda_lt:g} lies "
            "between 0.2 and 0.4, so B.6.3.1(2) interpolates between M_csm,c,Rd and M_c,Rd "
            f"(Formula B.18), and M_c,Rd cannot be computed here because {error}",
            ("M_c,Rd",),
        ) from error


def _require_neutral_axis(
    form: BendingForm, symmetric: bool | None, custom: CustomSectionCheck | None
) -> None:
    """B.6.3.3 needs the typed neutral-axis inputs. Where the drawing sent the section there, the
    message says so (and how to say otherwise)."""
    try:
        require_neutral_axis(form.section_type, form.axis, form.neutral_axis, symmetric)
    except InvalidSectionError as error:
        if custom is None or custom.symmetry_source != _DETECTED:
            raise
        assert custom.detected is not None
        raise MissingInputError(
            f"Your nodes and links draw {_article(custom.detected.description)} that is not "
            f"symmetric about the {form.axis.value if form.axis else ''} axis, so B.6.3.3 "
            f"applies. {error} If the drawing is wrong or you want B.6.3.2, set the section as "
            "symmetric about the axis.",
            getattr(error, "missing", ()),
        ) from error


# --- B.6.4: combined bending and axial compression --------------------------------------------


@dataclass(frozen=True)
class CombinedAxisForm:
    """The inputs of the bending resistance about one axis: its B.5 geometry with the k_σ (or
    σ_cr,cs) of the *bending* stress pattern about that axis, W_el, W_pl, λ_LT and, for
    0.2 < λ_LT <= 0.4, M_c,Rd. All inputs, never assumed."""

    geometry: GeometryForm
    w_el: float  # mm³
    w_pl: float  # mm³
    lambda_lt: float
    m_c_rd: float | None = None  # N mm, only for B.18


@dataclass(frozen=True)
class CombinedForm:
    """B.6.4.1: the compression inputs (B.5 and B.6.2), the bending inputs of each axis that has a
    moment, the area, γM0, and the design actions N_Ed (compression), M_y,Ed and M_z,Ed
    (magnitudes). b, h and t of the rectangular hollow section (B.6.4.1) come from the template,
    else from the detection of a custom section, else from the typed `rhs_*` fields (a typed value
    wins). The flange width b and flange thickness t_f of an I-section (B.6.4.2) come the same way
    from the template, the detection (equal flanges of one thickness only) or the typed `i_*`
    fields; for unequal flanges the standard's `a` has no stated reading, so they must be typed.

    A circular hollow section (B.6.4.3) takes the single moment `m_ed` or the pair `m_y_ed` and
    `m_z_ed` (combined as their resultant, by the rotational symmetry of the tube; not printed in
    Annex B), never both, with one `bending` form for any axis. It needs no b, h or t. Every other
    section needs `m_y_ed` and `m_z_ed` (zero for none)."""

    section_type: SectionType
    compression: DeformationForm  # k_σ (or σ_cr,cs) of the section in compression
    area: float  # mm²
    gamma_m0: float
    n_ed: float  # N
    m_y_ed: float | None  # N mm; a circular hollow section may give m_ed instead
    m_z_ed: float | None  # N mm
    bending_y: CombinedAxisForm | None = None  # y-y (major): needed where M_y,Ed > 0
    bending_z: CombinedAxisForm | None = None  # z-z (minor): needed where M_z,Ed > 0
    rhs_b: float | None = None  # outer width [mm], parallel to y-y
    rhs_h: float | None = None  # outer depth [mm], parallel to z-z
    rhs_t: float | None = None  # wall thickness [mm]
    custom_nodes: tuple[CustomNode, ...] = ()
    custom_links: tuple[CustomLink, ...] = ()
    i_b: float | None = None  # I-section flange width b of B.6.4.2 [mm]
    i_t_f: float | None = None  # I-section flange thickness t_f of B.6.4.2 [mm]
    # Circular hollow section (B.6.4.3): the single moment M_Ed [N mm] (or give m_y_ed and m_z_ed,
    # never both forms) and the bending inputs, the same about every axis
    m_ed: float | None = None
    bending: CombinedAxisForm | None = None


@dataclass(frozen=True)
class CombinedOutcome:
    compression: CompressionOutcome
    bending_y: BendingOutcome | None
    bending_z: BendingOutcome | None
    result: CombinedResult
    trace: CalcTrace  # B.4, compression, each bending axis (symbols tagged), then B.6.4.1
    dimensions: dict[str, float]  # RHS: the b, h, t used; I-section: b and t_f [mm]
    dimensions_source: str
    notes: tuple[str, ...]
    custom: CustomSectionCheck | None = None
    bending: BendingOutcome | None = None  # circular hollow section: the one bending run

    @property
    def decision_path(self) -> tuple[DecisionStep, ...]:
        """The questions of the compression run, of each bending run, then of B.6.4 itself."""
        path = prefixed(self.compression.result.decision_path, "In compression")
        for tag, run in (
            ("About y-y", self.bending_y),
            ("About z-z", self.bending_z),
            ("In bending", self.bending),
        ):
            if run is not None:
                path += prefixed(run.result.decision_path, tag)
        return path + self.result.decision_path


def _rhs_dimensions(
    form: CombinedForm,
) -> tuple[dict[str, float], str, list[str], DetectedSection | None]:
    """b, h and t of the RHS, and where they come from."""
    geometry = form.compression.geometry
    notes: list[str] = []
    detected: DetectedSection | None = None
    typed = {"b": form.rhs_b, "h": form.rhs_h, "t": form.rhs_t}
    if geometry.kind is GeometryKind.TEMPLATE:
        if geometry.shape is not SectionType.RHS:
            raise InvalidSectionError(
                "B.6.4.1 is checked on a rectangular hollow section, but the section template "
                "is a different shape."
            )
        template = {"b": geometry.b, "h": geometry.h, "t": geometry.t}
        found = {k: float(v) for k, v in template.items() if v is not None}
        source = "from the section template"
    else:
        found, source = {}, ""
        if form.custom_links:
            detected, detect_notes = _detect_for_check(form.custom_nodes, form.custom_links)
            notes += detect_notes
            if detected is not None:
                found = {k: v for k, v in detected.dimensions.items() if k in typed}
                source = "detected from your nodes and links"
    used = dict(found)
    for name, value in typed.items():
        if value is not None:
            if name in found and abs(found[name] - value) > 1e-9:
                notes.append(
                    f"{name} = {value:g} mm typed; the {source} gives {found[name]:g} mm. "
                    "Your value is used."
                )
            used[name] = float(value)
    missing = [name for name in ("b", "h", "t") if name not in used]
    if missing:
        raise MissingInputError(
            "B.6.4.1 needs the outer width b, outer depth h and wall thickness t of the "
            f"rectangular hollow section: please give {', '.join(missing)}.",
            tuple(missing),
        )
    if any(value is not None for value in typed.values()):
        source = "typed by you" if not found else f"{source}, with typed values where given"
    return used, source, notes, detected


def _i_dimensions(
    form: CombinedForm,
) -> tuple[dict[str, float], str, list[str], DetectedSection | None]:
    """b (flange width) and t_f (flange thickness) of the I-section, and where they come from.

    B.6.4.2 defines a = (A − 2 b t_f) / A and says nothing of unequal flanges, so a drawing with
    flanges of unequal width or thickness gives no value: the user types b and t_f (plan.md
    section 8 item 3)."""
    geometry = form.compression.geometry
    notes: list[str] = []
    detected: DetectedSection | None = None
    typed = {"b": form.i_b, "t_f": form.i_t_f}
    found: dict[str, float] = {}
    source = ""
    if geometry.kind is GeometryKind.TEMPLATE:
        if geometry.shape is not SectionType.I_SECTION:
            raise InvalidSectionError(
                "B.6.4.2 is checked on an I-section, but the section template is a different shape."
            )
        template = {"b": geometry.b, "t_f": geometry.tf}
        found = {k: float(v) for k, v in template.items() if v is not None}
        source = "from the section template"
    elif form.custom_links:
        detected, detect_notes = _detect_for_check(form.custom_nodes, form.custom_links)
        notes += detect_notes
        if detected is not None:
            if detected.shape is not SectionType.I_SECTION:
                notes.append(
                    f"The drawing is read as {detected.description}, not an I-section, so b and "
                    "t_f are not taken from it."
                )
            elif "b1" in detected.dimensions or "t_f" not in detected.dimensions:
                notes.append(
                    f"The drawing is an {detected.description}. B.6.4.2 defines a = "
                    "(A − 2 b t_f) / A for two equal flanges and does not say which flange b and "
                    "t_f are for: type the b and t_f you want used."
                )
            else:
                found = {k: v for k, v in detected.dimensions.items() if k in typed}
                source = "detected from your nodes and links"
    used = dict(found)
    for name, value in typed.items():
        if value is not None:
            if name in found and abs(found[name] - value) > 1e-9:
                notes.append(
                    f"{name} = {value:g} mm typed; the {source} gives {found[name]:g} mm. "
                    "Your value is used."
                )
            used[name] = float(value)
    missing = [name for name in ("b", "t_f") if name not in used]
    if missing:
        hint = " ".join(n for n in notes if "type the b" in n)
        raise MissingInputError(
            "B.6.4.2 needs the flange width b and the flange thickness t_f of the I-section: "
            f"please give {', '.join(missing)}." + (f" {hint}" if hint else ""),
            tuple(missing),
        )
    if any(value is not None for value in typed.values()):
        source = "typed by you" if not found else f"{source}, with typed values where given"
    return used, source, notes, detected


def _tagged(steps: Iterable[CalcStep], skip: set[str], tag: str) -> list[CalcStep]:
    """The steps of a component run, without the shared B.4 steps, their symbols tagged so the
    three runs (compression, bending y-y, bending z-z) can sit in one trace."""
    return [
        replace(step, symbol=f"{step.symbol} [{tag}]") for step in steps if step.symbol not in skip
    ]


def run_combined(model: CSMBilinearModel, form: CombinedForm) -> CombinedOutcome:
    """B.6.4.1 (rectangular hollow section) or B.6.4.2 (I-section): B.5 and B.6.2 in compression,
    B.5 and B.6.3 about each axis that has a moment, then B.21 to B.24 or B.23 to B.27. Raises a
    CSMError for invalid inputs, NotApplicableError for the other shapes, tension, and any case a
    component refuses. A circular hollow section (B.6.4.3) takes B.28 or B.29."""
    require_supported(form.section_type)
    if form.section_type is SectionType.CHS:
        return _run_combined_chs(model, form)
    if form.m_y_ed is None or form.m_z_ed is None or form.m_ed is not None:
        raise MissingInputError(
            "Please give the design moments m_y_ed and m_z_ed (zero for none); the single moment "
            "m_ed is for a circular hollow section only.",
            ("M_y,Ed", "M_z,Ed"),
        )
    check_actions(form.n_ed, form.m_y_ed, form.m_z_ed)
    is_i = form.section_type is SectionType.I_SECTION
    dims, dims_source, dim_notes, detected = _i_dimensions(form) if is_i else _rhs_dimensions(form)
    custom_check = None
    if form.custom_links:
        notes_c = list(dim_notes)
        if detected is not None:
            shape_notes, matches = _shape_notes(detected, form.section_type)
            notes_c += shape_notes
            custom_check = CustomSectionCheck(detected, shape_matches=matches, notes=tuple(notes_c))
        else:
            custom_check = CustomSectionCheck(None, notes=tuple(notes_c))
    compression = run_compression(
        model, CompressionForm(form.compression, form.area, form.gamma_m0)
    )
    lam = compression.deformation.slenderness.slenderness
    needs = (
        ("y", form.m_y_ed, form.bending_y, BendingAxis.MAJOR),
        ("z", form.m_z_ed, form.bending_z, BendingAxis.MINOR),
    )
    runs: dict[str, BendingOutcome | None] = {"y": None, "z": None}
    for name, moment, axis_form, axis in needs:
        if moment <= 0:
            continue
        if axis_form is None:
            raise MissingInputError(
                f"M_{name},Ed is not zero: please give the bending inputs about {name}-{name} "
                "(k_σ for that bending pattern, W_el, W_pl, λ_LT).",
                (f"bending inputs about {name}-{name}",),
            )
        runs[name] = run_bending(
            model,
            BendingForm(
                deformation=DeformationForm(
                    axis_form.geometry, form.compression.omega, form.compression.poisson_ratio
                ),
                section_type=form.section_type,
                axis=axis,
                w_el=axis_form.w_el,
                w_pl=axis_form.w_pl,
                gamma_m0=form.gamma_m0,
                lambda_lt=axis_form.lambda_lt,
                m_c_rd=axis_form.m_c_rd,
            ),
        )
    by = runs["y"], runs["z"]
    data = CombinedInput(
        section_type=form.section_type,
        n_ed=form.n_ed,
        m_y_ed=form.m_y_ed,
        m_z_ed=form.m_z_ed,
        n_rd=compression.result.resistance,
        lambda_p_cs=lam,
        m_y_rd=None if by[0] is None else by[0].result.design_resistance,
        m_z_rd=None if by[1] is None else by[1].result.design_resistance,
        area=form.area,
        b=dims["b"],
        h=None if is_i else dims["h"],
        t=dims["t_f"] if is_i else dims["t"],
    )
    result = check_combined(data)
    shared = {step.symbol for step in model.trace}
    trace = CalcTrace(model.trace.steps)
    for tag, outcome_trace in (
        ("compression", compression.trace),
        ("bending y-y", None if by[0] is None else by[0].trace),
        ("bending z-z", None if by[1] is None else by[1].trace),
    ):
        if outcome_trace is not None:
            for step in _tagged(outcome_trace, shared, tag):
                trace.add(step)
    for step in result.trace:
        trace.add(step)
    notes = [
        f"b and t_f ({dims_source}): b = {dims['b']:g} mm, t_f = {dims['t_f']:g} mm."
        if is_i
        else f"b, h and t ({dims_source}): b = {dims['b']:g} mm, h = {dims['h']:g} mm, "
        f"t = {dims['t']:g} mm."
    ]
    notes += dim_notes
    return CombinedOutcome(
        compression, by[0], by[1], result, trace, dims, dims_source, tuple(notes), custom_check
    )


def _run_combined_chs(model: CSMBilinearModel, form: CombinedForm) -> CombinedOutcome:
    """B.6.4.3: B.5 and B.6.2 in compression, B.5 and B.6.3 for the tube in bending (any axis),
    then B.28 or B.29."""
    if form.m_ed is None and (form.m_y_ed is None or form.m_z_ed is None):
        raise MissingInputError(
            "A circular hollow section needs the design moment: give m_ed, or both m_y_ed and "
            "m_z_ed (their resultant is used).",
            ("M_Ed",),
        )
    if form.m_ed is not None and (form.m_y_ed is not None or form.m_z_ed is not None):
        raise InvalidSectionError(
            "Give either m_ed or the pair m_y_ed and m_z_ed for a circular hollow section, not "
            "both: a tube has no preferred axis, and the pair is combined as their resultant."
        )
    if form.bending_y is not None or form.bending_z is not None:
        raise InvalidSectionError(
            "A circular hollow section bends alike about every axis: give the one `bending` input, "
            "not bending_y or bending_z."
        )
    m_y_ed = 0.0 if form.m_y_ed is None else form.m_y_ed
    m_z_ed = 0.0 if form.m_z_ed is None else form.m_z_ed
    check_actions(form.n_ed, m_y_ed, m_z_ed)
    check_chs_moment(form.m_ed, m_y_ed, m_z_ed)
    m_ed = form.m_ed if form.m_ed is not None else math.hypot(m_y_ed, m_z_ed)
    compression = run_compression(
        model, CompressionForm(form.compression, form.area, form.gamma_m0)
    )
    lam = compression.deformation.slenderness.slenderness
    run = None
    if m_ed > 0:
        if form.bending is None:
            raise MissingInputError(
                "M_Ed is not zero: please give the bending inputs (W_el, W_pl, λ_LT) of the tube.",
                ("bending inputs of the tube",),
            )
        run = run_bending(
            model,
            BendingForm(
                deformation=DeformationForm(
                    form.bending.geometry, form.compression.omega, form.compression.poisson_ratio
                ),
                section_type=SectionType.CHS,
                axis=None,
                w_el=form.bending.w_el,
                w_pl=form.bending.w_pl,
                gamma_m0=form.gamma_m0,
                lambda_lt=form.bending.lambda_lt,
                m_c_rd=form.bending.m_c_rd,
            ),
        )
    data = CombinedInput(
        section_type=SectionType.CHS,
        n_ed=form.n_ed,
        m_y_ed=m_y_ed,
        m_z_ed=m_z_ed,
        n_rd=compression.result.resistance,
        lambda_p_cs=lam,
        m_y_rd=None,
        m_z_rd=None,
        area=form.area,
        m_rd=None if run is None else run.result.design_resistance,
        m_ed=form.m_ed,
    )
    result = check_combined(data)
    shared = {step.symbol for step in model.trace}
    trace = CalcTrace(model.trace.steps)
    for tag, outcome_trace in (
        ("compression", compression.trace),
        ("bending", None if run is None else run.trace),
    ):
        if outcome_trace is not None:
            for step in _tagged(outcome_trace, shared, tag):
                trace.add(step)
    for step in result.trace:
        trace.add(step)
    notes = (
        "A circular hollow section needs no b, h or t here: B.28 and B.29 use only n_csm and "
        "the design resistances.",
    )
    return CombinedOutcome(
        compression, None, None, result, trace, {}, "not used", notes, None, bending=run
    )


# --- Comparison: the same section made thicker or thinner -------------------------------------


@dataclass(frozen=True)
class ComparisonPoint:
    """The section with every thickness multiplied by `factor`, run through B.5 and B.4."""

    factor: float
    slenderness: float
    capacity: DeformationResult
    stress: float | None  # stress read from the B.4 curve at eps_csm; None when not allowed
    governing_label: str  # the plate (or section) that sets the slenderness


@dataclass(frozen=True)
class ReferenceSection:
    key: str  # a stable machine key
    label: str
    point: ComparisonPoint


@dataclass(frozen=True)
class Comparison:
    family: SectionFamily
    switch: float
    upper: float
    points: tuple[ComparisonPoint, ...]  # ascending thickness factor
    references: tuple[ReferenceSection, ...]  # ascending slenderness
    your_capacity: DeformationResult  # factor 1


SWEEP_POINTS = 81
_BISECTION_STEPS = 80


def scale_thickness(geometry: GeometryForm, factor: float) -> GeometryForm:
    """The same section with every thickness multiplied by `factor` (widths and k_sigma kept).

    For a template that is t_w, t_f and t; h, b, r, s, d and the typed c_stem stay, and c is
    derived again from the scaled dimensions.
    """
    if geometry.kind is GeometryKind.CHS:
        _require(geometry.kind, d=geometry.d, t=geometry.t)
        assert geometry.t is not None
        return GeometryForm(GeometryKind.CHS, d=geometry.d, t=geometry.t * factor)
    if geometry.kind is GeometryKind.PLATES:
        plates = tuple(
            PlateForm(p.label, p.width, p.thickness * factor, p.k_sigma) for p in geometry.plates
        )
        return GeometryForm(GeometryKind.PLATES, plates=plates)
    if geometry.kind is GeometryKind.TEMPLATE:
        build_template(geometry)  # a gap is reported before anything is scaled

        def scaled(value: float | None) -> float | None:
            return None if value is None else value * factor

        return replace(
            geometry, tw=scaled(geometry.tw), tf=scaled(geometry.tf), t=scaled(geometry.t)
        )
    raise InvalidSectionError(
        "Comparing sections needs a circular hollow section or flat plates: a typed "
        "σ_cr,cs has no thickness to change."
    )


def _largest_factor(geometry: GeometryForm) -> float:
    """The factor beyond which the section is geometrically impossible (a tube's wall)."""
    if geometry.kind is GeometryKind.CHS and geometry.d and geometry.t:
        return geometry.d / (2 * geometry.t) * 0.999
    if geometry.kind is GeometryKind.TEMPLATE:
        return _largest_template_factor(geometry)
    return 1e3


def _template_exists(geometry: GeometryForm, factor: float) -> bool:
    try:
        build_template(scale_thickness(geometry, factor)).plates()
    except InvalidSectionError:
        return False
    return True


def _largest_template_factor(geometry: GeometryForm) -> float:
    """The factor beyond which a template cannot exist (a flat width c reaches zero, ...).

    Every limit is linear in the thicknesses, so the shape exists for factors up to one value.
    """
    low, high = 1.0, 1e3
    if _template_exists(geometry, high):
        return high
    for _ in range(_BISECTION_STEPS):
        mid = math.sqrt(low * high)
        if _template_exists(geometry, mid):
            low = mid
        else:
            high = mid
    return low * 0.999


def _point(model: CSMBilinearModel, form: DeformationForm, factor: float) -> ComparisonPoint:
    scaled = DeformationForm(scale_thickness(form.geometry, factor), form.omega, form.poisson_ratio)
    outcome = run_deformation_capacity(model, scaled)
    capacity = outcome.capacity
    stress = None if capacity.strain is None else model.stress_at(capacity.strain)
    return ComparisonPoint(
        factor,
        outcome.slenderness.slenderness,
        capacity,
        stress,
        outcome.slenderness.governing_label,
    )


def _slenderness_at(model: CSMBilinearModel, form: DeformationForm, factor: float) -> float:
    scaled = scale_thickness(form.geometry, factor)
    return build_slenderness(model.material, scaled, form.poisson_ratio)[1].slenderness


def _factor_for_slenderness(
    model: CSMBilinearModel, form: DeformationForm, target: float
) -> float | None:
    """The thickness factor that gives `target` slenderness, or None if it is out of reach.

    Slenderness falls as the section gets thicker, so a bisection on the factor finds it.
    """
    low, high = 1e-3, _largest_factor(form.geometry)
    if not _slenderness_at(model, form, high) <= target <= _slenderness_at(model, form, low):
        return None
    for _ in range(_BISECTION_STEPS):
        mid = math.sqrt(low * high)
        if _slenderness_at(model, form, mid) > target:
            low = mid
        else:
            high = mid
    return math.sqrt(low * high)


def _slenderness_where_cap_starts(family: SectionFamily, cap: float, switch: float) -> float | None:
    """Slenderness on the stocky branch where the base-curve value just reaches the cap."""
    low, high = 1e-3, switch
    if not raw_ratio(family, high) <= cap <= raw_ratio(family, low):
        return None
    for _ in range(_BISECTION_STEPS):
        mid = math.sqrt(low * high)
        if raw_ratio(family, mid) > cap:
            low = mid
        else:
            high = mid
    return math.sqrt(low * high)


def run_comparison(
    model: CSMBilinearModel, form: DeformationForm, n: int = SWEEP_POINTS
) -> Comparison:
    """B.5 for one section made thicker and thinner, plus the sections that mark its zones.

    The reference sections are the ones where the Annex B curve changes: the thickness at which
    the cap just starts to hold, where the strain limit has fallen to the yield strain (the
    branch change of B.6 / B.7), and the thinnest section the method accepts.
    """
    yours = _point(model, form, 1.0)
    family = yours.capacity.family
    limits = LIMITS[family]
    cap = yours.capacity.cap

    wanted: list[tuple[str, str, float | None]] = [
        ("limit", "Thinnest allowed", limits.upper),
        ("yield", "Strain limit down to yield", limits.switch),
        ("capped", "Cap just reached", _slenderness_where_cap_starts(family, cap, limits.switch)),
    ]
    references = [
        ReferenceSection("yours", "Your section", yours),
    ]
    factors = [1.0]
    for key, label, target in wanted:
        factor = None if target is None else _factor_for_slenderness(model, form, target)
        if factor is None:
            continue
        references.append(ReferenceSection(key, label, _point(model, form, factor)))
        factors.append(factor)
    references.sort(key=lambda ref: ref.point.slenderness)

    largest = _largest_factor(form.geometry)
    low = min(factors) * 0.7
    high = min(max(factors) * 1.3, largest)
    grid = [low * (high / low) ** (i / (n - 1)) for i in range(n)]
    grid = sorted({*grid, *factors})
    points = tuple(_point(model, form, factor) for factor in grid)
    return Comparison(
        family, limits.switch, limits.upper, points, tuple(references), yours.capacity
    )


# --- B.1 to B.3: the summary of every CSM resistance, with the scope checks --------------------


class CaseStatus(Enum):
    COMPUTED = "computed"
    NOT_APPLICABLE = "not applicable"
    WAITING = "waiting for inputs"
    INVALID = "invalid inputs"


@dataclass(frozen=True)
class NamedResistance:
    """A CSM resistance under the name B.3(1) gives it: `replaces` (the 8.2 resistance) is
    taken as `equals` (the Annex B resistance)."""

    replaces: str  # "N_t,Rd", "N_c,Rd" or "M_c,Rd"
    equals: str  # "N_csm,t,Rd", "N_csm,c,Rd", "M_csm,c,Rd" or "M_csm,int,Rd"
    formula: str  # the B.3 formula, e.g. "B.1"
    clause: str  # where Annex B gives it, e.g. "B.6.1"
    value: float  # N or N mm
    unit: str  # "N" or "N mm"


@dataclass(frozen=True)
class CombinedVerdict:
    """B.3(2): the B.6.4 criterion used in place of EN 1993-1-1:2022, 8.2.9."""

    formula: str  # e.g. "B.21"
    criterion: float | None
    satisfied: bool
    reason: str | None
    clause: str  # "B.6.4.1", "B.6.4.2" or "B.6.4.3"


@dataclass(frozen=True)
class SummaryCase:
    key: str  # "tension", "compression", "bending-major", "bending-minor", "bending", "combined"
    label: str
    status: CaseStatus
    reason: str | None = None  # not applicable or invalid: why
    missing: tuple[str, ...] = ()  # waiting: what to give
    resistances: tuple[NamedResistance, ...] = ()
    verdict: CombinedVerdict | None = None
    decision_path: tuple[DecisionStep, ...] = ()
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class SummaryForm:
    """Everything the user has entered. A load case left out (or with a gap) is reported as
    waiting for inputs; nothing is defaulted. `bending` holds one form per axis."""

    material: MaterialForm
    tension: TensionForm | None = None
    compression: CompressionForm | None = None
    bending: tuple[BendingForm, ...] = ()
    combined: CombinedForm | None = (
        None  # the design actions N_Ed, M_y,Ed, M_z,Ed are in it (B.6.4)
    )
    # λ̄ of each buckling axis from member design (outside Annex B), and the Table 8.3 member type
    member_type: MemberType | None = None
    member_lambda_major: float | None = None
    member_lambda_minor: float | None = None


@dataclass(frozen=True)
class SummaryOutcome:
    cases: tuple[SummaryCase, ...]
    scope: ScopeReport
    trace: CalcTrace  # the working of the scope checks that compare two numbers
    notes: tuple[str, ...]


_WAITING: dict[str, tuple[str, tuple[str, ...]]] = {
    "tension": ("Tension", ("area A", "γM0")),
    "compression": (
        "Compression",
        ("section geometry for B.5 (k_σ of compression)", "Ω", "ν", "area A", "γM0"),
    ),
    "bending": (
        "Bending",
        (
            "section type",
            "axis of bending",
            "section geometry for B.5 (k_σ of bending)",
            "Ω",
            "W_el",
            "W_pl",
            "γM0",
            "λ_LT",
        ),
    ),
    "combined": (
        "Combined bending and compression",
        ("section type", "N_Ed and the design moments", "the compression and bending inputs"),
    ),
}


def _waiting(key: str) -> SummaryCase:
    label, missing = _WAITING[key.split("-")[0]]
    return SummaryCase(key, label, CaseStatus.WAITING, missing=missing)


def _attempt(key: str, label: str, run: Callable[[], SummaryCase]) -> SummaryCase:
    """One load case: its result, or why it has none (waiting, not applicable, invalid)."""
    try:
        return run()
    except MissingInputError as error:
        missing = error.missing or (str(error),)
        return SummaryCase(key, label, CaseStatus.WAITING, str(error), missing=missing)
    except (NotApplicableError, NotBuiltYetError) as error:
        return SummaryCase(key, label, CaseStatus.NOT_APPLICABLE, str(error))
    except CSMError as error:
        return SummaryCase(key, label, CaseStatus.INVALID, str(error))


def _section_scope(
    case: str,
    section_type: SectionType | None,
    geometry: GeometryForm,
    nodes: tuple[CustomNode, ...],
    links: tuple[CustomLink, ...],
) -> ScopeCheck:
    chosen = section_type
    if chosen is None and geometry.kind is GeometryKind.TEMPLATE:
        chosen = geometry.shape
    drawn = bool(links) and geometry.kind is not GeometryKind.TEMPLATE
    detected = _detect_for_check(nodes, links)[0] if drawn else None
    return check_section_type(chosen, detected, drawn, case)


def _slenderness_scope(model: CSMBilinearModel, form: DeformationForm, case: str) -> ScopeCheck:
    """The B.5 limit, from a B.5 run of its own, so it is reported even where the resistance
    itself is refused for the slenderness."""
    try:
        deformation = run_deformation_capacity(model, form).capacity
    except CSMError as error:
        return check_cross_section(None, case, f"Not checked: {error}")
    return check_cross_section(deformation, case)


def _bending_label(form: BendingForm) -> tuple[str, str]:
    if form.axis is None:
        return "bending", "Bending"
    return f"bending-{form.axis.value}", f"Bending, {form.axis.value} axis"


def _b3_resistances(
    outcome_result: TensionResult | CompressionResult | BendingResult,
) -> tuple[NamedResistance, ...]:
    if isinstance(outcome_result, TensionResult):
        return (
            NamedResistance("N_t,Rd", "N_csm,t,Rd", "B.1", "B.6.1", outcome_result.resistance, "N"),
        )
    if isinstance(outcome_result, CompressionResult):
        return (
            NamedResistance("N_c,Rd", "N_csm,c,Rd", "B.2", "B.6.2", outcome_result.resistance, "N"),
        )
    rows = [
        NamedResistance("M_c,Rd", "M_csm,c,Rd", "B.3", "B.6.3.2", outcome_result.resistance, "N mm")
    ]
    if outcome_result.interpolated_resistance is not None:
        rows.append(
            NamedResistance(
                "M_c,Rd for 0.2 < λ_LT ≤ 0.4",
                "M_csm,int,Rd",
                "B.3",
                "B.6.3.1(2), B.18",
                outcome_result.interpolated_resistance,
                "N mm",
            )
        )
    return tuple(rows)


def run_summary(model: CSMBilinearModel, form: SummaryForm) -> SummaryOutcome:
    """B.1 to B.3: run every load case whose inputs are complete, name each CSM resistance as
    B.3(1) replaces it, give the B.6.4 criterion as B.3(2) allows, and check the scope of B.2.

    A load case is computed, not applicable (with the reason), waiting for inputs (which ones) or
    invalid (with the message); none of these stops the others. Member slenderness is checked only
    from the λ̄ you give (member design is outside Annex B), and nothing is defaulted.
    """
    cases: list[SummaryCase] = []
    checks: list[ScopeCheck] = []

    if form.tension is None:
        cases.append(_waiting("tension"))
    else:
        tension = form.tension

        def run_tension_case() -> SummaryCase:
            result = run_tension(model, tension)
            return SummaryCase(
                "tension",
                "Tension",
                CaseStatus.COMPUTED,
                resistances=_b3_resistances(result),
                decision_path=result.decision_path,
                notes=result.notes,
            )

        cases.append(_attempt("tension", "Tension", run_tension_case))
        if tension.section_type is not None:
            checks.append(check_section_type(tension.section_type, None, False, "tension"))
        checks.append(
            ScopeCheck(
                "Cross-section slenderness is within the B.5 limit",
                ScopeStatus.NOT_CHECKED,
                "Tension needs only the area, so the section slenderness was not calculated. "
                "Give the compression inputs for it.",
                "B.2(1), B.5.1",
                "tension",
            )
        )

    if form.compression is None:
        cases.append(_waiting("compression"))
    else:
        compression = form.compression

        def run_compression_case() -> SummaryCase:
            outcome = run_compression(model, compression)
            return SummaryCase(
                "compression",
                "Compression",
                CaseStatus.COMPUTED,
                resistances=_b3_resistances(outcome.result),
                decision_path=outcome.result.decision_path,
                notes=outcome.result.notes,
            )

        cases.append(_attempt("compression", "Compression", run_compression_case))
        checks.append(
            _section_scope(
                "compression",
                None,
                compression.deformation.geometry,
                compression.custom_nodes,
                compression.custom_links,
            )
        )
        squeezed = with_strip_case(compression.deformation, StripCase.COMPRESSION)
        checks.append(_slenderness_scope(model, squeezed, "compression"))

    if not form.bending:
        cases.append(_waiting("bending"))
    for bending in form.bending:
        key, label = _bending_label(bending)

        def run_bending_case(
            bending: BendingForm = bending, key: str = key, label: str = label
        ) -> SummaryCase:
            outcome = run_bending(model, bending)
            result = outcome.result
            path = result.decision_path
            if outcome.custom is not None and outcome.custom.symmetry_source is not None:
                path = _with_symmetry_source(path, outcome.custom.symmetry_source)
            return SummaryCase(
                key,
                label,
                CaseStatus.COMPUTED,
                resistances=_b3_resistances(result),
                decision_path=path,
                notes=result.notes,
            )

        cases.append(_attempt(key, label, run_bending_case))
        checks.append(
            _section_scope(
                key, bending.section_type, bending.deformation.geometry,
                bending.custom_nodes, bending.custom_links,
            )
        )  # fmt: skip
        bent = with_strip_case(bending.deformation, _bending_strip(bending.axis))
        checks.append(_slenderness_scope(model, bent, key))
        checks.append(check_lateral_torsional(bending.lambda_lt, key))

    if form.combined is None:
        cases.append(_waiting("combined"))
    else:
        combined = form.combined

        def run_combined_case() -> SummaryCase:
            outcome = run_combined(model, combined)
            result = outcome.result
            return SummaryCase(
                "combined",
                "Combined bending and compression",
                CaseStatus.COMPUTED,
                verdict=CombinedVerdict(
                    result.formula.value,
                    result.criterion,
                    result.satisfied,
                    result.reason,
                    _combined_clause(combined.section_type),
                ),
                decision_path=outcome.decision_path,
                notes=result.notes,
            )

        cases.append(_attempt("combined", "Combined bending and compression", run_combined_case))
        checks.append(
            _section_scope(
                "combined", combined.section_type, combined.compression.geometry,
                combined.custom_nodes, combined.custom_links,
            )
        )  # fmt: skip
        squeezed = with_strip_case(combined.compression, StripCase.COMPRESSION)
        checks.append(_slenderness_scope(model, squeezed, "combined"))
        axes = (
            (combined.bending_y, combined.m_y_ed),
            (combined.bending_z, combined.m_z_ed),
            (combined.bending, 1.0 if combined.m_ed is None else combined.m_ed),
        )
        for axis_form, moment in axes:
            if axis_form is not None and (moment or 0) > 0:
                checks.append(check_lateral_torsional(axis_form.lambda_lt, "combined"))

    checks += check_member(
        form.member_type,
        model.material.family,
        form.member_lambda_major,
        form.member_lambda_minor,
    )
    notes = [ENHANCED_NOTE] if form.material.enhanced else []
    cold = model.material.cold_formed
    if cold is not None:
        notes.extend(computed_note(model.material.fy, model.material.fu, cold.notes))
    trace = CalcTrace()
    seen: dict[str, int] = {}
    for check in checks:
        if check.step is not None:  # one symbol per step: the case (and a count) tells them apart
            tag = check.case or "member"
            seen[check.step.symbol + tag] = seen.get(check.step.symbol + tag, 0) + 1
            count = seen[check.step.symbol + tag]
            suffix = f" [{tag}]" if count == 1 else f" [{tag} {count}]"
            trace.add(replace(check.step, symbol=check.step.symbol + suffix))
    return SummaryOutcome(tuple(cases), ScopeReport(tuple(checks), tuple(notes)), trace, ())


def _combined_clause(section_type: SectionType) -> str:
    return {
        SectionType.RHS: "B.6.4.1",
        SectionType.I_SECTION: "B.6.4.2",
        SectionType.CHS: "B.6.4.3",
    }[section_type]


def _with_symmetry_source(path: tuple[DecisionStep, ...], source: str) -> tuple[DecisionStep, ...]:
    """Say where the symmetry answer came from (the drawing, or the user), on the symmetry step."""
    return tuple(
        replace(step, answer=f"{step.answer} [{source}]")
        if step.question.startswith("Is the bending axis")
        else step
        for step in path
    )
