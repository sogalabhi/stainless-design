"""Request and response shapes of the HTTP API (the contract the web front end is typed from).

Forces are in N and stresses in N/mm², the engine's units; the front end converts to kN for
display only.
"""

from enum import StrEnum
from typing import Any, Literal, Self

from pydantic import BaseModel, Field, model_validator

from stainless_csm.core.enums import SectionType, StainlessFamily
from stainless_csm.core.trace import SourceKind


class GoverningKey(StrEnum):
    """Which term of Formula B.14 governs the tensile strain limit (stable machine key)."""

    FIXED_LIMIT_15 = "fixed_limit_15"
    MATERIAL_DUCTILITY = "material_ductility"


class GraphView(StrEnum):
    SCHEMATIC = "schematic"
    TRUE_SCALE = "true_scale"


class ColdFormedProductKey(StrEnum):
    PRESS_BRAKED = "press_braked"
    RHS = "rhs"
    CHS = "chs"


# --- requests --------------------------------------------------------------------------


class ColdFormedInput(BaseModel):
    """Compute f_ya and f_ua from 5.1.2.3 (Tables 5.3 and 5.4) for a cold-formed product (B.3(3)).

    The basic f_y and f_u are those of the grade, or the custom fy and fu. Which fields are needed
    depends on the product; a missing one is reported by name, nothing is assumed.
    """

    product: ColdFormedProductKey
    thickness: float = Field(description="t [mm]")
    elongation_after_fracture: float | None = Field(
        default=None,
        description="Elongation after fracture of the product standard, as a fraction (0.45)",
    )
    area: float | None = Field(default=None, description="Gross area A [mm2] (press braked, RHS)")
    corner_radius: float | None = Field(default=None, description="Internal bend radius r [mm]")
    bend_radius_as_2t: bool = Field(
        default=False, description="Table 5.3: take r = 2 t where r is not known"
    )
    corners: int | None = Field(default=None, description="n_c of a press braked section")
    b: float | None = Field(default=None, description="RHS outer width [mm]")
    h: float | None = Field(default=None, description="RHS outer depth [mm]")
    d: float | None = Field(default=None, description="CHS outer diameter [mm]")


class MaterialInput(BaseModel):
    """A Table 5.1 grade (give `designation`) or a custom material (leave it out)."""

    designation: str | None = Field(default=None, examples=["1.4307"])
    family: StainlessFamily | None = None
    fy: float | None = Field(default=None, description="Yield strength [N/mm2], custom only")
    fu: float | None = Field(default=None, description="Ultimate strength [N/mm2], custom only")
    elastic_modulus: float = Field(description="E [N/mm2], an input")
    enhanced: bool = Field(default=False, description="Custom values enhanced by cold-forming")
    cold_formed: ColdFormedInput | None = Field(
        default=None,
        description="Compute f_ya and f_ua from 5.1.2.3 (not together with `enhanced`)",
    )

    @model_validator(mode="after")
    def custom_material_needs_all_values(self) -> Self:
        if self.designation is None and (self.family is None or self.fy is None or self.fu is None):
            raise ValueError("A custom material needs family, fy and fu (or give a designation).")
        return self


class MaterialModelRequest(BaseModel):
    material: MaterialInput
    graph_view: GraphView = GraphView.SCHEMATIC


class TensionInput(BaseModel):
    area: float = Field(description="Cross-section area A [mm2]")
    section_type: SectionType | None = Field(
        default=None, description="Only a label (B.2); no formula uses it"
    )
    has_holes: bool = False
    gamma_m0: float = Field(description="Partial factor gamma_M0, an input")


class TensionRequest(BaseModel):
    material: MaterialInput
    tension: TensionInput
    graph_view: GraphView = GraphView.SCHEMATIC


# --- responses -------------------------------------------------------------------------


class GradeOut(BaseModel):
    designation: str
    label: str
    family: StainlessFamily
    strength_class: str | None
    corrosion_class: str | None
    fy: float
    fu: float
    note: str | None


class CoefficientsOut(BaseModel):
    family: StainlessFamily
    c1: float
    c2: float
    c3: float
    selected: bool = False


class MaterialOut(BaseModel):
    family: StainlessFamily
    fy: float
    fu: float
    elastic_modulus: float
    source: str
    note: str | None
    cold_formed_product: str | None = Field(
        default=None, description="Set when fy and fu are f_ya and f_ua computed by 5.1.2.3"
    )
    basic_fy: float | None = Field(default=None, description="f_y before 5.1.2.3 [N/mm2]")
    basic_fu: float | None = Field(default=None, description="f_u before 5.1.2.3 [N/mm2]")
    cold_formed_notes: list[str] = Field(default_factory=list)


class ModelValuesOut(BaseModel):
    yield_strain: float
    ultimate_strain: float
    strain_hardening_modulus: float
    strain_limit_c1: float
    strain_end: float
    stress_at_strain_limit_c1: float
    hardening_ratio: float
    strain_limit_ratio_c1: float


class SourceOut(BaseModel):
    """Where a step comes from (plan.md, section 4h)."""

    kind: SourceKind = Field(description="code, textbook, paper, input or derived")
    citation: str = Field(
        description="What a reader can open, e.g. 'EN 1993-1-4:2025, B.6.1(1), Formula (B.12)'"
    )


class TraceStepOut(BaseModel):
    symbol: str
    description: str
    clause: str
    formula: str
    substituted: str
    value: float
    unit: str
    line: str = Field(description="The step as one readable line of working")
    latex: str = Field(description="The step as one LaTeX equation (render with KaTeX)")
    source: SourceOut = Field(description="The kind of source and its citation")


class DecisionStepOut(BaseModel):
    """One question of the "which rule applies?" map, built from the branch the engine took."""

    question: str = Field(description="Plain language, with the value that decides it")
    answer: str = Field(description="What applies for this section, in plain language")
    clause: str = Field(description="The clause or formula the answer leads to, e.g. 'B.6.3.3'")
    source: SourceOut


class MaterialModelResponse(BaseModel):
    material: MaterialOut
    values: ModelValuesOut
    hint: str
    coefficients: list[CoefficientsOut]
    trace: list[TraceStepOut]
    figure: dict[str, Any] = Field(description="Plotly figure (data and layout)")


class LoadCaseKey(StrEnum):
    TENSION = "tension"
    COMPRESSION = "compression"
    BENDING = "bending"


class FrameMarkKey(StrEnum):
    """What a frame of the Section Stage slider is, where it is more than one step."""

    UNLOADED = "unloaded"
    FIRST_YIELD = "first_yield"
    PASSES_MPL = "passes_mpl"
    LIMIT = "limit"


class ForcePartOut(BaseModel):
    """One part of the stress block: the elastic core, the yielded zone or the hardening."""

    name: str
    side: Literal["compression", "tension"]
    force: float = Field(description="Force of the part [N], a magnitude")
    distance: float = Field(description="Distance of that force from the neutral axis [mm]")
    moment: float = Field(description="Moment of the part about the neutral axis [N mm]")


class ResultantsOut(BaseModel):
    """The forces of a frame's stress block over the section outline. Textbook (Gere eqs. 10-3,
    10-4), a picture and a readout: never the resistance."""

    force_compression: float = Field(description="F_c [N]")
    force_tension: float = Field(description="F_t [N], a magnitude")
    distance_compression: float = Field(description="z_c from the neutral axis [mm]")
    distance_tension: float = Field(description="z_t from the neutral axis [mm]")
    lever_arm: float = Field(description="z_c + z_t [mm]")
    moment: float = Field(description="Moment of the drawn stress block [N mm]")
    balance: float = Field(description="|F_c - F_t| / max(F_c, F_t); about zero")
    parts: list[ForcePartOut]


class StageFrameOut(BaseModel):
    """One state of the section on its way to the strain limit. The browser shows it as it is."""

    ratio: float = Field(description="eps / eps_y at the extreme fibre")
    strain: float = Field(description="eps at the extreme fibre")
    stress: float = Field(
        description="Stress at the extreme fibre, read from the B.4 curve [N/mm2]"
    )
    stress_over_yield: float | None = Field(
        description="stress / f_y - 1 as a fraction; null at or below the first yield"
    )
    depth: list[float] = Field(
        description="Normalised depth: -1 tension edge, +1 compression edge (as the bending chart)"
    )
    strain_profile: list[float] = Field(
        description="eps / eps_y at each depth, compression positive"
    )
    stress_profile: list[float] = Field(
        description="Stress at each depth [N/mm2], compression positive; tension is negative"
    )
    resistance: float | None = Field(
        description="Bending only: the resistance B.19 or B.20 give if the limit were at this "
        "frame [N mm]"
    )
    marks: list[FrameMarkKey]
    resultants: ResultantsOut | None = Field(
        default=None,
        description="Bending only: the forces of the stress block; null without a section outline",
    )
    neutral_depth: float = Field(
        default=0.0,
        description="Where the neutral axis lies on the same scale as depth: 0 is mid-depth. It "
        "moves for a section that is not symmetric about the axis of bending",
    )
    fibre_force: list[float] | None = Field(
        default=None,
        description="Bending with an outline: the force from the nearer edge to each fibre of "
        "fibre_depth [N], a magnitude (the integral of sigma dA over that part of the section)",
    )
    axial_force: float | None = Field(
        default=None,
        description="Tension and compression: the one resultant sigma A [N], compression positive",
    )


class StageFramesOut(BaseModel):
    """The frames from zero strain to the strain limit, for the Section Stage slider."""

    load_case: LoadCaseKey
    yield_strain: float = Field(description="eps_y")
    yield_stress: float = Field(description="f_y [N/mm2]")
    ultimate_stress: float = Field(description="f_u [N/mm2]")
    frames: list[StageFrameOut] = Field(
        description="Ascending strain; the first is unloaded, the last is the strain limit"
    )
    source: SourceOut = Field(description="Where the frames come from (plan.md, section 4h)")
    fibre_depth: list[float] = Field(
        default_factory=list,
        description="The fibres the hover reads: normalised depth, -1 tension to +1 compression",
    )
    fibre_width: list[float] = Field(
        default_factory=list, description="The section's width at each fibre of fibre_depth [mm]"
    )
    resultants_working: list[TraceStepOut] = Field(
        default_factory=list,
        description="Working of the stress-block forces at the limit frame, each step cited",
    )


class TensionResponse(BaseModel):
    material: MaterialOut
    strain_ratio: float
    governing: GoverningKey
    governing_label: str
    strain: float
    design_stress: float
    resistance: float = Field(description="N_csm,t,Rd [N]")
    yield_resistance: float = Field(description="A f_y / gamma_M0 [N], the reference line")
    above_yield: float = Field(
        description="N_csm,t,Rd / (A f_y / gamma_M0) - 1, as a fraction (0.0173 is 1.73 %)"
    )
    frames: StageFramesOut = Field(description="Strain and stress from zero to eps_csm,t")
    notes: list[str]
    trace: list[TraceStepOut]
    decision_path: list[DecisionStepOut] = Field(
        description="Which rule applies and why: the questions the engine asked, in order"
    )
    figure: dict[str, Any] = Field(description="Plotly figure (data and layout)")


class SymbolOut(BaseModel):
    symbol: str
    latex: str
    name: str
    meaning: str = Field(description="One line explaining the symbol")
    unit: str
    clause: str
    group: str
    topics: list[str]
    detail: str = Field(description="The long explanation, for the Help page")
    diagram: str | None = Field(default=None, description="Name of the sketch drawn beside it")


class InputHelpOut(BaseModel):
    key: str = Field(description="The dock field key (plate fields: one entry each)")
    name: str
    what: str = Field(description="What the input is")
    why: str = Field(description="The clauses and formulas that use it")
    where: str = Field(description="Where to get it; never a number of its own")
    source: str = Field(description="'In EN 1993-1-4 (clause)' or 'Outside EN 1993-1-4: ...'")
    in_standard: bool = Field(description="True when the value comes from EN 1993-1-4")


class ErrorResponse(BaseModel):
    detail: str
    error_type: str


# --- B.5: cross-section deformation capacity ---------------------------------------------


class GeometryKindKey(StrEnum):
    CHS = "chs"
    PLATES = "plates"
    SIGMA_CR = "sigma_cr"
    TEMPLATE = "template"


class FabricationKey(StrEnum):
    ROLLED = "rolled"
    WELDED = "welded"


class PlateRoleKey(StrEnum):
    WEB = "web"
    FLANGE = "flange"
    STEM = "stem"
    LEG = "leg"


class PlateTypeKey(StrEnum):
    INTERNAL = "internal"
    OUTSTAND = "outstand"


class FamilyKey(StrEnum):
    FLAT_PLATES = "flat_plates"
    CIRCULAR_HOLLOW = "circular_hollow"


class ZoneKey(StrEnum):
    STOCKY = "stocky"
    SLENDER = "slender"
    NOT_ALLOWED = "not_allowed"


class CapSourceKey(StrEnum):
    OMEGA = "omega"
    MATERIAL_DUCTILITY = "material_ductility"


class SigmaCrSourceKey(StrEnum):
    PLATE_B9 = "plate_b9"
    CHS_B11 = "chs_b11"
    USER = "user"
    FINITE_STRIP = "finite_strip"


class SigmaCrMethodKey(StrEnum):
    """How sigma_cr,cs of a section template is found (B.5.2)."""

    PLATES = "plates"
    FINITE_STRIP = "finite_strip"


class StripCaseKey(StrEnum):
    """The stress pattern of the finite strip analysis. The compression and bending checks set it
    from their own load case; it is read only by the deformation-capacity endpoint."""

    COMPRESSION = "compression"
    BENDING_MAJOR = "bending_major"
    BENDING_MINOR = "bending_minor"


class PlateInput(BaseModel):
    label: str = Field(min_length=1, max_length=40)
    width: float = Field(description="Flat width b [mm]")
    thickness: float = Field(description="Thickness t [mm]")
    k_sigma: float = Field(description="Buckling factor of the plate, an input")


class KSigmaInput(BaseModel):
    """k_sigma of each kind of plate (EN 1993-1-5, outside Annex B): an input, one per role."""

    web: float | None = None
    flange: float | None = None
    stem: float | None = None
    leg: float | None = None


class GeometryInput(BaseModel):
    """The section. Which fields are needed depends on `kind` (the API says what is missing).

    With kind "template" give `shape` and its dimensions in mm; the engine derives the flat width c
    of each plate as 8.2.2(5) and Tables 7.2 to 7.4 draw it. k_sigma of each plate is an input.
    """

    kind: GeometryKindKey
    d: float | None = Field(default=None, description="Outer diameter [mm] (CHS)")
    t: float | None = Field(default=None, description="Wall thickness [mm] (CHS)")
    plates: list[PlateInput] = Field(default_factory=list, max_length=20)
    sigma_cr_cs: float | None = Field(default=None, description="sigma_cr,cs [N/mm2]")
    family: FamilyKey | None = Field(default=None, description="With sigma_cr only")
    shape: SectionType | None = Field(default=None, description="Section template: the shape")
    fabrication: FabricationKey | None = Field(
        default=None, description="Template I-section, channel, T-section: rolled (r) or welded (s)"
    )
    h: float | None = Field(default=None, description="Template: overall height h [mm]")
    b: float | None = Field(default=None, description="Template: overall width b [mm]")
    t_w: float | None = Field(default=None, description="Template: web or stem thickness [mm]")
    t_f: float | None = Field(default=None, description="Template: flange thickness [mm]")
    r: float | None = Field(
        default=None,
        description="Template: root radius r of a rolled section, or of an angle "
        "(properties and drawing only; 0 is sharp)",
    )
    s: float | None = Field(default=None, description="Template: weld leg s of a welded section")
    c_stem: float | None = Field(
        default=None, description="Template T-section: flat width of the stem, typed [mm]"
    )
    r_o: float | None = Field(
        default=None,
        description="Template RHS: outer corner radius r_o [mm]; properties and drawing only, "
        "not c (0 is sharp)",
    )
    k_sigma: KSigmaInput | None = Field(
        default=None, description="Template: k_sigma of each plate role (plate route only)"
    )
    sigma_cr_method: SigmaCrMethodKey = Field(
        default=SigmaCrMethodKey.PLATES,
        description="Template: sigma_cr,cs from the most slender plate (B.9) or from the finite "
        "strip signature curve (B.5.2(2)); a circular hollow section always takes B.11",
    )
    strip_case: StripCaseKey = Field(
        default=StripCaseKey.COMPRESSION,
        description="Finite strip: the stresses the section is buckled under (the compression "
        "and bending checks set it from their load case)",
    )


class DeformationRequest(BaseModel):
    material: MaterialInput
    geometry: GeometryInput
    omega: float = Field(description="Parameter Omega, an input")
    poisson_ratio: float | None = Field(
        default=None, description="Poisson ratio nu, an input; not needed with sigma_cr"
    )


class PlateOut(BaseModel):
    label: str
    width: float
    thickness: float
    width_to_thickness: float
    k_sigma: float
    sigma_cr: float
    slenderness: float
    governing: bool
    role: PlateRoleKey | None = Field(
        default=None, description="Section template only: which part of the section this is"
    )
    plate_type: PlateTypeKey | None = Field(
        default=None, description="Section template only: internal or outstand"
    )
    c_source: str | None = Field(
        default=None, description="Section template only: where the flat width c comes from"
    )


class CurveMinimumOut(BaseModel):
    half_wavelength: float = Field(description="[mm]")
    critical_stress: float = Field(description="[N/mm2]")
    scale: str = Field(description="'local scale' or 'distortional or global scale'")
    used: bool = Field(description="True for the minimum taken as sigma_cr,cs")


class SignatureOut(BaseModel):
    """The finite strip signature curve: sigma_cr against the half-wavelength (B.5.2(2))."""

    load_case: str
    half_wavelengths: list[float] = Field(description="[mm], log-spaced")
    critical_stresses: list[float] = Field(description="[N/mm2], one per half-wavelength")
    minima: list[CurveMinimumOut]
    local_scale_limit: float = Field(
        description="Longest half-wavelength counted as local scale [mm]"
    )
    half_wavelength_cs: float = Field(description="Half-wavelength of sigma_cr,cs [mm]")
    rule: str
    nodes: list[tuple[float, float]] = Field(
        description="The strip model's centreline nodes (y, z) [mm]"
    )
    solver: str
    notes: list[str]


class SlendernessOut(BaseModel):
    source: SigmaCrSourceKey
    source_label: str
    sigma_cr_cs: float
    value: float
    governing_label: str
    plates: list[PlateOut]
    signature: SignatureOut | None = Field(
        default=None, description="The finite strip route: the signature curve"
    )


class StrainLimitOut(BaseModel):
    zone: ZoneKey
    allowed: bool
    message: str | None
    cap: float
    cap_source: CapSourceKey
    cap_label: str
    raw_ratio: float | None
    capped: bool
    strain_ratio: float | None
    strain: float | None
    switch: float
    upper: float


class DeformationResponse(BaseModel):
    material: MaterialOut
    family: FamilyKey
    slenderness: SlendernessOut
    strain_limit: StrainLimitOut
    notes: list[str]
    trace: list[TraceStepOut]
    figure: dict[str, Any]


# --- Comparison: the same section made thicker or thinner ---------------------------------


class ComparisonRequest(BaseModel):
    """Same inputs as B.5. The section must be plates or a circular hollow section."""

    material: MaterialInput
    geometry: GeometryInput
    omega: float = Field(description="Parameter Omega, an input")
    poisson_ratio: float | None = Field(default=None, description="Poisson ratio nu, an input")


class ComparisonPointOut(BaseModel):
    factor: float = Field(description="Every thickness is multiplied by this")
    slenderness: float
    zone: ZoneKey
    strain_ratio: float | None
    strain: float | None
    stress: float | None = Field(description="Stress read from the B.4 curve at the strain [N/mm2]")
    governing_label: str = Field(description="The plate that sets the slenderness at this point")


class ReferenceSectionOut(BaseModel):
    key: str
    label: str
    point: ComparisonPointOut


class ComparisonResponse(BaseModel):
    material: MaterialOut
    family: FamilyKey
    values: ModelValuesOut
    switch: float
    upper: float
    cap: float
    points: list[ComparisonPointOut]
    references: list[ReferenceSectionOut]
    base_curve_figure: dict[str, Any]
    stress_figure: dict[str, Any]
    notes: list[str]


# --- B.6.2: compression ------------------------------------------------------------------


class CompressionFormulaKey(StrEnum):
    """Which formula of B.6.2 gave the resistance (stable machine key)."""

    B15 = "b15"
    B16 = "b16"


class CustomNodeIn(BaseModel):
    id: int = Field(description="The number the links refer to")
    x: float = Field(description="mm, to the right")
    y: float = Field(description="mm, upwards")


class CustomLinkIn(BaseModel):
    from_node: int = Field(description="Node id at one end of the plate")
    to_node: int = Field(description="Node id at the other end")
    thickness: float = Field(description="Plate thickness t [mm]")


class CustomPropertiesRequest(BaseModel):
    """A custom section: the nodes (x, y) and the flat plates between them."""

    nodes: list[CustomNodeIn]
    links: list[CustomLinkIn]


class NodePointOut(BaseModel):
    x: float = Field(description="mm, to the right (your node table)")
    y: float = Field(description="mm, upwards (your node table)")


class DetectedPlateOut(BaseModel):
    """A plate of the line model: one link, or a straight chain of links of one thickness."""

    links: list[int] = Field(description="Link numbers, counted from 1 in the order given")
    start: NodePointOut
    end: NodePointOut
    thickness: float = Field(description="t [mm]")
    length: float = Field(description="Centreline length [mm]")
    role: Literal["internal", "outstand", "free"] = Field(
        description="internal: both ends joined to other links; outstand: one free end; "
        "free: both ends free"
    )


class DetectedSectionOut(BaseModel):
    """The type and symmetry of a custom section, read from its nodes and links: geometry, not a
    rule of EN 1993-1-4. The user can override both (the section type, `symmetric_about_axis`)."""

    shape: SectionType | None = Field(
        description="None when the geometry is not one of the Annex B shapes (B.2)"
    )
    description: str = Field(description="Plain English, e.g. 'I-section with unequal flanges'")
    reason: str | None = Field(default=None, description="Why `shape` is None")
    label: str = Field(description="Always says: geometry, not a rule of EN 1993-1-4")
    symmetric_about_y: bool = Field(
        description="Mirror image in the horizontal centroidal axis y-y (z to -z)"
    )
    symmetric_about_z: bool = Field(
        description="Mirror image in the vertical centroidal axis z-z (y to -y)"
    )
    symmetric_about_diagonal: bool = Field(
        description="Equal-leg angle only: symmetric about its 45 degree axis, not y-y or z-z"
    )
    legs_equal: bool | None = Field(
        default=None, description="Angles: same length and thickness of both legs"
    )
    major_axis: Literal["y", "z"] | None = Field(
        default=None,
        description="I-section, channel, T-section, RHS: the axis of the major axis of bending",
    )
    web_horizontal: bool = Field(
        description="The web runs along y: the section is turned a quarter"
    )
    dimensions: dict[str, float] = Field(
        description="Overall h, b (along and across the web) and thicknesses t, t_w, t_f, where "
        "unambiguous [mm]; b1, b2, t_f1, t_f2 where the flanges differ"
    )
    width: float = Field(description="Bounding box along y [mm]")
    height: float = Field(description="Bounding box along z [mm]")
    plates: list[DetectedPlateOut]
    plate_roles: list[Literal["internal", "outstand", "free"]] = Field(
        description="One per link, in the order given"
    )
    notes: list[str]
    tolerance: float = Field(description="Position tolerance of the detection [mm]")


class CompressionCase(BaseModel):
    """The B.5 inputs of the section, plus the area and gamma_M0 (inputs, never assumed)."""

    geometry: GeometryInput
    omega: float = Field(description="Parameter Omega, an input")
    poisson_ratio: float | None = Field(
        default=None, description="Poisson ratio nu, an input; not needed with sigma_cr"
    )
    area: float = Field(description="Cross-section area A [mm2]")
    gamma_m0: float = Field(description="Partial factor gamma_M0, an input")
    custom_section: CustomPropertiesRequest | None = Field(
        default=None,
        description="The nodes and links of a custom section. Used only to detect its type "
        "(B.2); the resistance does not use it",
    )


class CompressionRequest(CompressionCase):
    material: MaterialInput
    graph_view: GraphView = GraphView.SCHEMATIC


class CompressionResponse(BaseModel):
    material: MaterialOut
    family: FamilyKey
    slenderness: SlendernessOut
    strain_limit: StrainLimitOut
    strain_ratio: float = Field(description="eps_csm / eps_y, from B.5.1")
    formula: CompressionFormulaKey
    formula_label: str = Field(description="B.15 or B.16")
    design_stress: float | None = Field(
        description="f_csm [N/mm2] (Formula B.17); null when B.15 applies, where B.17 is not used"
    )
    resistance: float = Field(description="N_csm,Rd [N]")
    yield_resistance: float = Field(description="A f_y / gamma_M0 [N], the reference line")
    above_yield: float = Field(
        description="N_csm,Rd / (A f_y / gamma_M0) - 1, as a fraction; negative on the B.15 branch"
    )
    frames: StageFramesOut = Field(description="Strain and stress from zero to eps_csm")
    notes: list[str]
    trace: list[TraceStepOut]
    decision_path: list[DecisionStepOut] = Field(
        description="Which rule applies and why: the questions the engine asked, in order"
    )
    detected_section: DetectedSectionOut | None = Field(
        default=None, description="A custom section: its detected type (geometry, not a rule)"
    )
    capacity_figure: dict[str, Any] = Field(
        description="Plotly figure: N_csm,Rd / (A f_y / gamma_M0) against slenderness"
    )
    point_figure: dict[str, Any] = Field(
        description="Plotly figure: the compression point on the B.4 curve"
    )


# --- B.6.3: bending about an axis of symmetry -------------------------------------------


class BendingAxisKey(StrEnum):
    """The axis of bending (Table B.2): y-y is the major axis, z-z the minor axis."""

    MAJOR = "major"
    MINOR = "minor"


class DesignAxisMethodKey(StrEnum):
    """How B.6.3.3(3) finds the design neutral axis (stable machine key)."""

    MIDWAY = "midway"
    EQUILIBRIUM = "equilibrium"


class NeutralAxisRequest(BaseModel):
    """The typed inputs of B.6.3.3, in mm along the direction of bending.

    Positions are measured from the extreme TENSION fibre (the side in tension for the moment
    checked) toward the extreme compression fibre, for sagging and hogging alike: the distances are
    d_t = z and d_c = depth - z. They are never taken from the section properties unless the user
    copies them.
    """

    depth: float = Field(
        description="Distance between the extreme tension and compression fibres along the "
        "direction of bending [mm]"
    )
    elastic_axis: float = Field(
        description="Elastic neutral axis, from the extreme tension fibre [mm]"
    )
    plastic_axis: float | None = Field(
        default=None,
        description="Plastic neutral axis, from the extreme tension fibre [mm]; needed for the "
        "midway method",
    )
    method: DesignAxisMethodKey = Field(
        description="Design neutral axis when eps_csm,max > eps_y: midway between the elastic and "
        "plastic axes (B.6.3.3(3) approximation) or from cross-section equilibrium"
    )


class MaxStrainOut(BaseModel):
    """What B.6.3.3 produced: ratios eps / eps_y, and positions in mm from the tension fibre."""

    method: DesignAxisMethodKey
    depth: float
    elastic_axis: float
    plastic_axis: float | None
    compression_ratio: float = Field(description="eps_csm / eps_y at the compression fibre (B.5.1)")
    elastic_tension_ratio: float = Field(
        description="eps_csm,t / eps_y from the elastic axis (linear strain distribution)"
    )
    recalculated: bool = Field(
        description="True if eps_csm,max > eps_y at the elastic axis, so the design axis was found"
    )
    design_axis: float = Field(
        description="The axis behind eps_csm,max: the elastic axis unless recalculated"
    )
    tension_ratio: float = Field(description="eps_csm,t / eps_y from the design axis")
    max_ratio: float = Field(description="eps_csm,max / eps_y, the ratio B.19 and B.20 use")


class BendingFormulaKey(StrEnum):
    """Which formula of B.6.3.2 gave the resistance (stable machine key)."""

    B19 = "b19"
    B20 = "b20"


class BendingCase(BaseModel):
    """The section in bending (B.6.3.1(1), B.6.3.2): every value outside Annex B is an input.

    In `geometry`, `k_sigma`, `plates[].k_sigma` and `sigma_cr_cs` are the values for the
    *bending* stress pattern about the chosen axis, not those of compression (EN 1993-1-5, 6.4.1).
    """

    section_type: SectionType
    axis: BendingAxisKey | None = Field(
        default=None,
        description="Axis of bending; may be left out for a circular hollow section only",
    )
    geometry: GeometryInput
    omega: float = Field(description="Parameter Omega, an input")
    poisson_ratio: float | None = Field(
        default=None, description="Poisson ratio nu, an input; not needed with sigma_cr"
    )
    w_el: float | None = Field(
        default=None,
        description="Elastic section modulus W_el about the axis [mm3]. Typed, it wins; left out, "
        "it is taken from the section properties of the template or the custom section: the "
        "smaller modulus, that of the fibre that yields first (B.6.3.3(1))",
    )
    w_pl: float | None = Field(
        default=None,
        description="Plastic section modulus W_pl about the axis [mm3]. Typed, it wins; left out, "
        "it is taken from the section properties of the template or the custom section",
    )
    gamma_m0: float = Field(description="Partial factor gamma_M0, an input")
    lambda_lt: float = Field(description="Relative slenderness for lateral-torsional buckling")
    m_c_rd: float | None = Field(
        default=None,
        description="M_c,Rd from 8.2.4 [N mm], needed only for 0.2 < lambda_LT <= 0.4 (Formula "
        "B.18). Typed, it wins; left out, it is computed for a section template (classification "
        "of 7.5, effective widths of 8.2.2, Formula 8.8) and the response says so",
    )
    neutral_axis: NeutralAxisRequest | None = Field(
        default=None,
        description="B.6.3.3: required for a shape about an axis that is not one of symmetry "
        "(channel minor axis, T-section major axis, angles); w_el is then the modulus relative to "
        "the fibre that yields first. Ignored for bending about an axis of symmetry",
    )
    symmetric_about_axis: bool | None = Field(
        default=None,
        description="Overrides the section-type rule: omitted keeps it; false sends the section "
        "through B.6.3.3 (e.g. an I-section with unequal flanges); true through B.6.3.2",
    )
    custom_section: CustomPropertiesRequest | None = Field(
        default=None,
        description="The nodes and links of a custom section. Only draws the stress through the "
        "depth and the forces of the stress block (the neutral axis from equilibrium); the "
        "resistance does not use it, except for the equilibrium method of B.6.3.3(3)",
    )
    hogging: bool = Field(
        default=False,
        description="Compression at the bottom edge of the drawing (hogging): the section is "
        "turned over, which matters for a section that is not symmetric about the axis",
    )


class BendingRequest(BendingCase):
    material: MaterialInput


class BendingParameterRowOut(BaseModel):
    """One printed row of Table B.2."""

    section: str
    section_type: SectionType
    axis: str = Field(description="major, minor or any")
    aspect_ratio: str = Field(description="As printed: Any, h/b < 2, -")
    alpha: float
    selected: bool = Field(description="The row that gave alpha for this section and axis")


class BendingResponse(BaseModel):
    material: MaterialOut
    family: FamilyKey
    slenderness: SlendernessOut
    strain_limit: StrainLimitOut
    strain_ratio: float = Field(description="eps_csm / eps_y, from B.5.1, section in bending")
    design_strain_ratio: float = Field(
        description="The ratio B.19 or B.20 used: eps_csm,max / eps_y (B.6.3.3) or eps_csm / eps_y"
    )
    formula: BendingFormulaKey
    formula_label: str = Field(description="B.19 or B.20")
    alpha: float = Field(description="CSM bending parameter, Table B.2")
    table_b2: list[BendingParameterRowOut] = Field(description="Table B.2, the used row marked")
    w_el: float = Field(description="W_el used [mm3], typed or from the section properties")
    w_pl: float = Field(description="W_pl used [mm3], typed or from the section properties")
    w_el_source: Literal["typed", "section properties"] = Field(
        description="Where W_el came from: a typed value always wins"
    )
    w_pl_source: Literal["typed", "section properties"] = Field(
        description="Where W_pl came from: a typed value always wins"
    )
    elastic_moment: float = Field(description="W_el f_y / gamma_M0 [N mm], a reference line")
    plastic_moment: float = Field(description="W_pl f_y / gamma_M0 [N mm], a reference line")
    resistance: float = Field(description="M_csm,c,Rd [N mm]")
    m_c_rd: float | None = Field(
        description="M_c,Rd from 8.2.4 [N mm], typed or computed; only for 0.2 < lambda_LT <= 0.4"
    )
    m_c_rd_source: Literal["typed", "computed"] | None = Field(
        default=None, description="Where M_c,Rd came from; a typed value always wins"
    )
    m_c_rd_class: int | None = Field(
        default=None,
        description="Section class (7.5) behind a computed M_c,Rd: 1 or 2 gives W_pl, 3 gives "
        "W_el, 4 gives W_eff in Formula 8.8",
    )
    m_c_rd_basis: str | None = Field(
        default=None,
        description="The Formula 8.8 product behind a computed M_c,Rd, for example 'W_pl f_y'",
    )
    interpolated_resistance: float | None = Field(
        description="M_csm,int,Rd [N mm], Formula B.18; only for 0.2 < lambda_LT <= 0.4"
    )
    design_resistance: float = Field(
        description="The resistance to use [N mm]: M_csm,int,Rd where B.18 applies, else M_csm,c,Rd"
    )
    max_strain: MaxStrainOut | None = Field(
        description="B.6.3.3: eps_csm,t, eps_csm,max and the design neutral axis; only for a shape "
        "about an axis that is not one of symmetry"
    )
    above_elastic: float = Field(description="M_csm,c,Rd / M_el - 1, as a fraction")
    above_plastic: float = Field(
        description="M_csm,c,Rd / M_pl - 1, as a fraction; negative on the B.19 branch"
    )
    frames: StageFramesOut = Field(
        description="Strain and stress across the depth from zero to eps_csm, with the resistance "
        "B.19 or B.20 give at each frame"
    )
    notes: list[str]
    trace: list[TraceStepOut]
    decision_path: list[DecisionStepOut] = Field(
        description="Which rule applies and why: the questions the engine asked, in order"
    )
    detected_section: DetectedSectionOut | None = Field(
        default=None,
        description="A custom section (custom_section given): its detected type and symmetry, "
        "geometry and not a rule of EN 1993-1-4",
    )
    symmetry_used: bool | None = Field(
        default=None,
        description="A custom section: whether B.6.3 took the section as symmetric about the "
        "axis of bending (true: B.6.3.2, false: B.6.3.3)",
    )
    symmetry_source: str | None = Field(
        default=None,
        description="Where `symmetry_used` comes from: 'detected from the drawing' or 'typed by "
        "you' (typed always wins)",
    )
    section_type_matches: bool | None = Field(
        default=None,
        description="A custom section: false when the detected shape is not the section_type "
        "you chose (your choice is used); null when nothing was detected for comparison",
    )
    moment_figure: dict[str, Any] = Field(
        description="Plotly figure: M_csm,c,Rd against eps_csm / eps_y"
    )
    blocks_figure: dict[str, Any] = Field(
        description="Plotly figure: strain and stress across the depth at eps_csm"
    )


# --- B.6.4: combined bending and axial compression (B.6.4.1 RHS, B.6.4.2 I, B.6.4.3 CHS) -----


class CombinedFormulaKey(StrEnum):
    """Which criterion of B.6.4.1 was checked (stable machine key)."""

    AXIAL = "axial"
    B21 = "b21"
    B22 = "b22"
    B23 = "b23"
    B24 = "b24"
    B25 = "b25"
    B26 = "b26"
    B27 = "b27"
    B28 = "b28"
    B29 = "b29"


class CombinedAxisRequest(BaseModel):
    """The bending resistance about one axis, needed where that axis has a moment. `geometry` has
    the k_sigma (or sigma_cr_cs) of the *bending* pattern about this axis (EN 1993-1-5, 6.4.1)."""

    geometry: GeometryInput
    w_el: float = Field(description="Elastic section modulus W_el about the axis [mm3], an input")
    w_pl: float = Field(description="Plastic section modulus W_pl about the axis [mm3], an input")
    lambda_lt: float = Field(description="Relative slenderness for lateral-torsional buckling")
    m_c_rd: float | None = Field(
        default=None,
        description="M_c,Rd from 8.2.4 [N mm], needed only for 0.2 < lambda_LT <= 0.4. Typed, it "
        "wins; left out, it is computed for a section template",
    )


class CombinedCase(BaseModel):
    """B.6.4.1 (rectangular hollow section), B.6.4.2 (I-section) or B.6.4.3 (circular hollow
    section) under N_Ed (compression) and bending.

    `geometry` carries the k_sigma (or sigma_cr_cs) of the section in compression. Give
    `bending_y` where m_y_ed is not zero and `bending_z` where m_z_ed is not zero. For a
    rectangular hollow section y-y is parallel to the outer width b and z-z to the outer depth h;
    for an I-section y-y is the major axis and z-z the minor axis. Every value outside Annex B is
    an input.

    A circular hollow section has no preferred axis: give `m_ed` (the single moment of B.6.4.3) or
    the pair `m_y_ed` and `m_z_ed` (combined as their resultant, which follows from the rotational
    symmetry of the tube and is not printed in Annex B), never both, and the one `bending` input
    (not bending_y or bending_z). For every other section `m_y_ed` and `m_z_ed` are required.
    """

    section_type: SectionType = Field(
        description="The rectangular hollow section (B.6.4.1), the I-section (B.6.4.2) and the "
        "circular hollow section (B.6.4.3) are built; the others are outside B.6.4"
    )
    geometry: GeometryInput
    omega: float = Field(description="Parameter Omega, an input")
    poisson_ratio: float | None = Field(
        default=None, description="Poisson ratio nu, an input; not needed with sigma_cr"
    )
    area: float = Field(description="Cross-section area A [mm2], an input")
    gamma_m0: float = Field(description="Partial factor gamma_M0, an input")
    n_ed: float = Field(description="N_Ed [N], compression positive; a tension is refused")
    m_y_ed: float | None = Field(
        default=None,
        description="M_y,Ed [N mm], the magnitude; 0 for none. Required except for a circular "
        "hollow section that gives m_ed",
    )
    m_z_ed: float | None = Field(
        default=None, description="M_z,Ed [N mm], the magnitude; 0 for none, as for m_y_ed"
    )
    m_ed: float | None = Field(
        default=None,
        description="Circular hollow section only: the design moment M_Ed [N mm] of B.6.4.3, the "
        "magnitude; not together with m_y_ed or m_z_ed",
    )
    bending_y: CombinedAxisRequest | None = None
    bending_z: CombinedAxisRequest | None = None
    bending: CombinedAxisRequest | None = Field(
        default=None,
        description="Circular hollow section only: the bending resistance inputs of the tube "
        "(the same about every axis), needed where M_Ed is not zero",
    )
    rhs_b: float | None = Field(
        default=None,
        description="Outer width b [mm]; taken from a template or a detected custom section when "
        "left out, and a typed value wins",
    )
    rhs_h: float | None = Field(default=None, description="Outer depth h [mm], as for rhs_b")
    rhs_t: float | None = Field(default=None, description="Wall thickness t [mm], as for rhs_b")
    i_b: float | None = Field(
        default=None,
        description="I-section flange width b [mm] of B.6.4.2 (a = (A - 2 b t_f) / A); taken from "
        "a template or a detected custom section with equal flanges when left out, and a typed "
        "value wins. Required for unequal flanges: the standard does not say which flange",
    )
    i_t_f: float | None = Field(
        default=None, description="I-section flange thickness t_f [mm], as for i_b"
    )
    custom_section: CustomPropertiesRequest | None = Field(
        default=None,
        description="The nodes and links of a custom section: only the detection of its type and "
        "of b, h and t (geometry, not a rule); the resistance does not use it",
    )


class CombinedRequest(CombinedCase):
    material: MaterialInput


class CombinedComponentOut(BaseModel):
    """What B.5 and B.6.2 or B.6.3 gave for one component (compression, or one bending axis)."""

    slenderness: SlendernessOut
    strain_limit: StrainLimitOut
    strain_ratio: float = Field(description="eps_csm / eps_y, from B.5.1")
    formula_label: str = Field(description="B.15 or B.16 (compression); B.19 or B.20 (bending)")
    resistance: float = Field(
        description="N_csm,Rd [N] (compression), or the design bending resistance M_csm,Rd "
        "[N mm]: M_csm,int,Rd where B.18 applies, else M_csm,c,Rd"
    )


class CurvePointOut(BaseModel):
    x: float
    y: float


class InteractionCurvesOut(BaseModel):
    """Points for the interaction charts, computed from the formulas (not from the design point)."""

    y_curve: list[CurvePointOut] | None = Field(
        description="x = n_csm, y = M_N,csm,y,Rd / M_csm,y,Rd (B.21 with its cap); null if no M_y"
    )
    z_curve: list[CurvePointOut] | None = Field(
        description="The same for B.22 (a_f), or B.26 and B.27 (the parabola) for an I-section"
    )
    alpha_curve: list[CurvePointOut] = Field(
        description="x = n_csm, y = alpha_csm (B.23); for an I-section alpha_csm,z "
        "(alpha_csm,y is the constant 2)"
    )
    contour: list[CurvePointOut] | None = Field(
        description="The B.23 limit at this n_csm: x = M_y/M_N,y, y = M_z/M_N,z; biaxial only"
    )
    chs_b28: list[CurvePointOut] | None = Field(
        default=None,
        description="Circular hollow section: x = n_csm, y = M_N,csm,Rd / M_csm,c,Rd = "
        "1 - n_csm^1.7 (B.28); null for the other sections",
    )
    chs_b29: list[CurvePointOut] | None = Field(
        default=None,
        description="Circular hollow section: the line of B.29, x = n_csm, y = 1 - n_csm; null "
        "for the other sections",
    )


class CombinedResponse(BaseModel):
    material: MaterialOut
    family: FamilyKey
    formula: CombinedFormulaKey
    formula_label: str = Field(description="B.21 to B.29, or 'n_csm <= 1' (no moment)")
    n_csm: float = Field(description="N_Ed / N_csm,Rd")
    lambda_p_cs: float = Field(
        description="Slenderness of the section in compression (B.5.2); for a circular hollow "
        "section lambda_c,cs, compared with 0.27"
    )
    a_w: float | None = Field(description="B.21, capped at 0.5; null where unused")
    a_f: float | None = Field(description="B.22, capped at 0.5; null where unused")
    a: float | None = Field(
        description="I-section a of B.25 to B.27, capped at 0.5; null for other sections"
    )
    m_n_y_rd: float | None = Field(description="M_N,csm,y,Rd [N mm]")
    m_n_z_rd: float | None = Field(description="M_N,csm,z,Rd [N mm]")
    m_n_rd: float | None = Field(
        default=None, description="Circular hollow section: M_N,csm,Rd of B.28 [N mm]"
    )
    m_ed: float | None = Field(
        default=None,
        description="Circular hollow section: the M_Ed used [N mm], typed or the resultant of "
        "m_y_ed and m_z_ed",
    )
    alpha_csm: float | None = Field(description="alpha_csm of B.23 (I-section: alpha_csm,y = 2)")
    alpha_csm_z: float | None = Field(
        description="alpha_csm,z of B.23: equal to alpha_csm for a rectangular hollow section, "
        "max(5 n_csm, 1) for an I-section"
    )
    criterion: float | None = Field(
        description="The left-hand side that must not exceed 1; null when n_csm >= 1 under "
        "B.21 to B.23 (no moment capacity is shown)"
    )
    satisfied: bool = Field(
        description="The Annex B criterion alone (B.6.4.1): not member buckling (8.3)"
    )
    verdict_label: str = Field(
        description="Always says this is the Annex B criterion alone, not a member check"
    )
    reason: str | None = Field(description="Why it is not satisfied where that is not obvious")
    compression: CombinedComponentOut
    bending_y: CombinedComponentOut | None
    bending_z: CombinedComponentOut | None
    bending: CombinedComponentOut | None = Field(
        default=None, description="Circular hollow section: the bending resistance of the tube"
    )
    n_ed: float
    m_y_ed: float | None = Field(
        description="As given; null for a circular hollow section with m_ed"
    )
    m_z_ed: float | None
    b: float | None = Field(
        description="RHS: outer width used [mm]; I-section: flange width b used [mm]; null for a "
        "circular hollow section"
    )
    h: float | None = Field(description="RHS: outer depth used [mm]; null otherwise")
    t: float | None = Field(
        description="RHS: wall thickness used [mm]; I-section: flange thickness t_f used [mm]; "
        "null for a circular hollow section"
    )
    dimensions_source: str
    curves: InteractionCurvesOut
    notes: list[str]
    trace: list[TraceStepOut]
    decision_path: list[DecisionStepOut] = Field(
        description="Which rule applies and why: the questions the engine asked, in order"
    )
    detected_section: DetectedSectionOut | None = None


# --- Section properties: reference values from the template dimensions ------------------------


class SectionPropertiesRequest(BaseModel):
    """The typed template dimensions in mm. Which ones are needed depends on `shape`."""

    shape: SectionType
    fabrication: FabricationKey | None = Field(
        default=None, description="I-section, channel and T-section: rolled (r) or welded (s)"
    )
    h: float | None = Field(default=None, description="Overall height h [mm] (longer leg: angle)")
    b: float | None = Field(default=None, description="Overall width b [mm] (shorter leg: angle)")
    t_w: float | None = Field(default=None, description="Web or stem thickness [mm]")
    t_f: float | None = Field(default=None, description="Flange thickness [mm]")
    t: float | None = Field(default=None, description="Wall or leg thickness [mm]")
    d: float | None = Field(default=None, description="Outer diameter [mm] (CHS)")
    r: float | None = Field(
        default=None, description="Root radius r [mm]: rolled I, channel, T-section, or an angle"
    )
    s: float | None = Field(default=None, description="Weld leg s [mm]: welded sections")
    r_o: float | None = Field(
        default=None, description="Outer corner radius r_o [mm] of a rectangular hollow section"
    )


class PointOut(BaseModel):
    y: float = Field(description="mm, from the origin to the right")
    z: float = Field(description="mm, from the origin upwards")


class FibreDistancesOut(BaseModel):
    top: float
    bottom: float
    left: float
    right: float


class ElasticModulusOut(BaseModel):
    value: float = Field(description="The smaller of the two [mm3]")
    smaller_side: str = Field(
        description="Which fibre gives the smaller modulus; 'equal' when the two sides are equal"
    )
    sides: dict[str, float] = Field(description="The modulus at each extreme fibre [mm3]")


class PrincipalBendingOut(BaseModel):
    """Bending about one principal axis (geometry): the B.6.3.3 inputs and the moduli."""

    normal: PointOut = Field(
        description="Unit vector across the axis, from the tension edge to the compression edge "
        "for sagging: v for bending about u, -u for bending about v"
    )
    depth: float = Field(description="Between the two extreme fibres along the normal [mm]")
    elastic_axis: float = Field(description="The centroid, from the low (tension) edge [mm]")
    plastic_axis: float = Field(description="The equal-area line, from the low edge [mm]")
    w_el_low: float = Field(description="I / e of the extreme fibre at the low edge [mm3]")
    w_el_high: float = Field(description="I / e of the extreme fibre at the high edge [mm3]")
    w_el: float = Field(description="The smaller of the two: the fibre that yields first [mm3]")
    w_pl: float = Field(description="Plastic modulus about the axis [mm3]")


class PrincipalAxesOut(BaseModel):
    angle_deg: float = Field(
        description="Angle of the major axis u from the y axis, counter-clockwise, z up [degrees]"
    )
    i_u: float
    i_v: float
    about_u: PrincipalBendingOut = Field(description="Bending about the major axis u")
    about_v: PrincipalBendingOut = Field(description="Bending about the minor axis v")


class ShearCentreOut(BaseModel):
    point: PointOut
    label: str = Field(description="Always 'thin-walled approximation'")
    note: str


class PropertyRowOut(BaseModel):
    """One line of the properties table. `value` has six significant figures (what Use copies)."""

    key: str = Field(description="A stable machine key, for example A, I_y, W_pl_y")
    symbol: str
    name: str
    value: float
    unit: str
    group: str
    note: str | None = None


class SectionPropertiesResponse(BaseModel):
    shape: SectionType | None = Field(default=None, description="None for a custom section")
    label: str = Field(description="Where these numbers come from: geometry, not the standard")
    method: str
    origin: str = Field(description="Where the coordinates start")
    width: float = Field(description="Bounding box along y [mm]")
    height: float = Field(description="Bounding box along z [mm]")
    area: float = Field(description="A [mm2]")
    centroid: PointOut
    fibres: FibreDistancesOut = Field(description="Centroid to the extreme fibres [mm]")
    i_y: float = Field(description="[mm4], about the centroidal axis parallel to y")
    i_z: float
    i_yz: float
    w_el_y: ElasticModulusOut
    w_el_z: ElasticModulusOut
    plastic_axis_y: float = Field(
        description="z of the equal-area line parallel to y, for bending about y-y [mm]"
    )
    plastic_axis_z: float = Field(
        description="y of the equal-area line parallel to z, for bending about z-z [mm]"
    )
    w_pl_y: float = Field(description="[mm3]")
    w_pl_z: float
    shear_centre: ShearCentreOut | None = Field(
        default=None, description="None for a custom section"
    )
    principal: PrincipalAxesOut | None = Field(
        default=None, description="Angles and custom sections"
    )
    rows: list[PropertyRowOut]
    notes: list[str]
    detected: DetectedSectionOut | None = Field(
        default=None, description="A custom section: the detected type and symmetry"
    )


# --- B.1 to B.3: scope checks, the summary of resistances, the decision path -------------------


class MemberTypeKey(StrEnum):
    """The member types of Table 8.3 (machine keys)."""

    HOT_ROLLED_WELDED_I = "hot_rolled_welded_i"
    COLD_FORMED_RHS = "cold_formed_rhs"
    COLD_FORMED_CHS = "cold_formed_chs"
    HOT_FINISHED_RHS = "hot_finished_rhs"
    HOT_FINISHED_CHS = "hot_finished_chs"
    WELDED_BOX = "welded_box"
    COLD_FORMED_LIPPED_CHANNEL_HAT = "cold_formed_lipped_channel_hat"
    OTHER_OPEN = "other_open"


class MemberLimitOut(BaseModel):
    """One printed row of Table 8.3: lambda_0 by steel family."""

    axis: Literal["major", "minor", "any"]
    austenitic: float
    duplex: float
    ferritic: float


class MemberTypeOut(BaseModel):
    key: MemberTypeKey
    label: str = Field(description="As printed in Table 8.3")
    limits: list[MemberLimitOut]


class ScopeStatusKey(StrEnum):
    SATISFIED = "satisfied"
    NOT_SATISFIED = "not_satisfied"
    NOT_CHECKED = "not_checked"


class ScopeCheckOut(BaseModel):
    name: str
    status: ScopeStatusKey
    reason: str = Field(description="Why, with the numbers; for not checked, what to give")
    clause: str
    case: str | None = Field(
        description="The load case it belongs to (a SummaryCaseOut key); null for the whole check"
    )


class ScopeReportOut(BaseModel):
    status: ScopeStatusKey = Field(
        description="Not satisfied if any check is; else not checked if any is; else satisfied"
    )
    checks: list[ScopeCheckOut]
    notes: list[str] = Field(description="B.3(3) when the enhanced strengths f_ya, f_ua are used")
    trace: list[TraceStepOut] = Field(description="The working of the checks that compare numbers")


class CaseStatusKey(StrEnum):
    COMPUTED = "computed"
    NOT_APPLICABLE = "not_applicable"
    WAITING = "waiting"
    INVALID = "invalid"


class NamedResistanceOut(BaseModel):
    replaces: str = Field(description="The resistance of 8.2 that B.3(1) replaces, e.g. N_t,Rd")
    equals: str = Field(description="The CSM resistance it is taken as, e.g. N_csm,t,Rd")
    formula: str = Field(description="The formula of B.3: B.1, B.2 or B.3")
    clause: str = Field(description="Where Annex B gives the CSM resistance, e.g. B.6.1")
    value: float = Field(description="N, or N mm for a moment")
    unit: Literal["N", "N mm"]


class CombinedVerdictOut(BaseModel):
    """B.3(2): the criterion of B.6.4 used instead of EN 1993-1-1:2022, 8.2.9."""

    formula: str
    criterion: float | None
    satisfied: bool
    reason: str | None
    clause: str
    verdict_label: str


class SummaryCaseOut(BaseModel):
    key: str = Field(
        description="tension, compression, bending-major, bending-minor, bending (a tube) or "
        "combined"
    )
    label: str
    status: CaseStatusKey
    reason: str | None = Field(description="Not applicable or invalid: why, in plain English")
    missing: list[str] = Field(description="Waiting: what to give")
    resistances: list[NamedResistanceOut]
    verdict: CombinedVerdictOut | None
    decision_path: list[DecisionStepOut]
    notes: list[str]


class SummaryRequest(BaseModel):
    """Everything entered so far. A load case left out, or with a gap, is reported as waiting for
    inputs; nothing is defaulted. The inputs of each case are those of its own endpoint, without
    the material (given once)."""

    material: MaterialInput
    tension: TensionInput | None = None
    compression: CompressionCase | None = None
    bending: list[BendingCase] = Field(
        default_factory=list, description="One per axis (the axis is in each case)"
    )
    combined: CombinedCase | None = Field(
        default=None, description="With the design actions N_Ed, M_y,Ed, M_z,Ed (B.6.4)"
    )
    member_type: MemberTypeKey | None = Field(
        default=None, description="Table 8.3 member type; sets lambda_0. No default"
    )
    member_lambda_major: float | None = Field(
        default=None,
        description="Relative member slenderness about the major axis, from member design "
        "(8.3.2.1, outside Annex B)",
    )
    member_lambda_minor: float | None = Field(
        default=None, description="As member_lambda_major, about the minor axis"
    )


class SummaryResponse(BaseModel):
    material: MaterialOut
    cases: list[SummaryCaseOut]
    scope: ScopeReportOut
    notes: list[str]


# --- 7.4.3.5: CSM strain limits for the plastic zone method -------------------------------


class MaterialRouteKey(StrEnum):
    BILINEAR = "bilinear"
    RAMBERG_OSGOOD = "ramberg_osgood"


class AnalysisMethodKey(StrEnum):
    M4 = "M4"
    M5 = "M5"
    OTHER = "other"


class StrainElementIn(BaseModel):
    """One element of the plastic zone analysis along the member, for the averaging of
    7.4.3.5(4), (5)."""

    start: float = Field(description="Start of the element along the member [mm]")
    end: float = Field(description="End of the element along the member [mm]")
    strain: float = Field(
        description="Maximum longitudinal compressive strain in the element (a strain, not a "
        "multiple of eps_y)"
    )


class AveragedStrainOut(BaseModel):
    count: int = Field(description="Elements wholly within the window")
    window_start: float = Field(description="Start of the window of length L_b,cs [mm]")
    window_end: float = Field(description="End of the window [mm]")
    peak: float = Field(description="The largest single element strain")


class PlasticZoneRequest(BaseModel):
    """7.4.3.5. Every value is typed; nothing is assumed. Doubly-symmetric I-sections and
    rectangular hollow sections only."""

    material: MaterialInput
    geometry: GeometryInput
    section_type: SectionType = Field(description="I-section or rectangular hollow section")
    material_model: MaterialRouteKey = Field(
        description="bilinear (7.4.3.3) or ramberg_osgood (7.4.3.4)"
    )
    omega: float = Field(description="Parameter Omega, an input (15 unless the National Annex)")
    poisson_ratio: float | None = Field(
        default=None, description="Poisson ratio nu, an input; not needed with sigma_cr"
    )
    eps_ed: float | None = Field(
        default=None,
        description="eps_Ed: the maximum longitudinal compressive strain at the design load, "
        "from your analysis, already averaged over L_b,cs if you use 7.4.3.5(4). Give it, or "
        "give l_b_cs with strain_elements and the program averages",
    )
    l_b_cs: float | None = Field(
        default=None,
        description="L_b,cs [mm], the elastic critical local buckling half-wavelength, an input "
        "(numerically or according to [10], which is outside the standard's text); with "
        "strain_elements, for 7.4.3.5(4), (5)",
    )
    strain_elements: list[StrainElementIn] = Field(
        default_factory=list,
        description="The elements of your analysis (start, end, strain), each at most L_b,cs "
        "long; eps_Ed is the greatest average over the elements wholly within L_b,cs",
    )
    analysis_method: AnalysisMethodKey | None = Field(
        default=None,
        description="Method of EN 1993-1-1:2022, 7.2.2. M4 and M5 require E = 191 000 N/mm2 "
        "(7.4.3.3(4), 7.4.3.4(3)): a note or a warning says whether your E is that",
    )
    sigma: float | None = Field(
        default=None,
        description="sigma [N/mm2], the maximum compressive stress; Ramberg-Osgood only",
    )
    v_ed: float | None = Field(default=None, description="V_Ed [N]; with v_pl_rd, for (7.10)")
    v_pl_rd: float | None = Field(default=None, description="V_pl,Rd [N]; with v_ed")
    f_d: float | None = Field(default=None, description="F_d; with f_rk and gamma_m1, for (7.7)")
    f_rk: float | None = Field(default=None, description="F_Rk, same unit as F_d")
    gamma_m1: float | None = Field(default=None, description="Partial factor gamma_M1, an input")
    custom_section: CustomPropertiesRequest | None = Field(
        default=None,
        description="The nodes and links of a custom section: used to check that it is "
        "doubly-symmetric I or RHS (7.4.3.5(1))",
    )


class CriterionOut(BaseModel):
    clause: str = Field(description="7.7, 7.8 or 7.10")
    label: str
    ratio: float
    limit: float
    satisfied: bool = Field(description="The criterion of 7.4.3.5 as printed")


class PlasticZoneResponse(BaseModel):
    material: MaterialOut
    slenderness: SlendernessOut
    material_model: MaterialRouteKey
    zone: Literal["stocky", "slender"]
    upper_limit: float = Field(description="1.0, the reduced upper slenderness limit")
    cap: float = Field(description="min(Omega, C1 eps_u / eps_y)")
    capped: bool
    strain_ratio: float = Field(description="eps_csm / eps_y")
    strain: float = Field(description="eps_csm")
    n: float | None = Field(description="Table 9.1, Ramberg-Osgood only")
    strain_check: CriterionOut = Field(description="Formula (7.8)")
    shear_check: CriterionOut | None = Field(description="Formula (7.10); null = not checked")
    rho: float | None = Field(description="Formula (7.12); null when V_Ed <= 0.5 V_pl,Rd")
    rho_csm: float | None = Field(description="Formula (7.11); null = not checked")
    resistance_check: CriterionOut | None = Field(description="Formula (7.7); null = not checked")
    f_rd: float | None = Field(description="F_Rk / gamma_M1")
    eps_ed: float = Field(description="eps_Ed as used: typed, or averaged over L_b,cs")
    averaging: AveragedStrainOut | None = Field(
        default=None, description="Set when eps_Ed was averaged over L_b,cs (7.4.3.5(4), (5))"
    )
    notes: list[str]
    warnings: list[str] = Field(
        description="7.4.3.3(4), 7.4.3.4(3): your E differs from 191 000 N/mm2 for M4 or M5. "
        "Nothing is replaced"
    )
    trace: list[TraceStepOut]
    decision_path: list[DecisionStepOut]
    detected_section: DetectedSectionOut | None = None


# --- 9.1 and 9.2: serviceability, secant modulus and deflection ----------------------------


class DeflectionRequest(BaseModel):
    """9.2 Formulae (9.1) and (9.2). The stresses are typed magnitudes from your serviceability
    analysis; n comes from Table 9.1 by the steel family. The deflection and the visual distortion
    group are optional."""

    material: MaterialInput
    sigma_1: float = Field(description="sigma_1,Ed,ser [N/mm2], tension flange stress (magnitude)")
    sigma_2: float = Field(
        description="sigma_2,Ed,ser [N/mm2], compression flange stress (magnitude)"
    )
    deflection_e: float | None = Field(
        default=None,
        description="A deflection you computed with E [mm]; returned scaled by E / E_s,ser",
    )
    sigma_com: float | None = Field(
        default=None,
        description="sigma_com,Ed,ser [N/mm2]: with geometry, checks 9.1(3) visual distortion",
    )
    geometry: GeometryInput | None = Field(
        default=None, description="The section, for sigma_cr,cs (B.9, B.11 or a typed value)"
    )
    poisson_ratio: float | None = Field(
        default=None, description="Poisson ratio nu, an input; not needed with sigma_cr"
    )
    sigma_cr_dist: float | None = Field(
        default=None, description="sigma_cr,dist [N/mm2], typed; with sigma_com"
    )


class DeflectionResponse(BaseModel):
    material: MaterialOut
    n: float = Field(description="Table 9.1")
    e_s_1: float = Field(description="Formula (9.2) for sigma_1 [N/mm2]")
    e_s_2: float = Field(description="Formula (9.2) for sigma_2 [N/mm2]")
    e_s_ser: float = Field(description="Formula (9.1) [N/mm2]")
    ratio: float = Field(description="E_s,ser / E")
    deflection: float | None = Field(description="deflection_e x E / E_s,ser; derived, see notes")
    slenderness: SlendernessOut | None = None
    local_check: CriterionOut | None = Field(description="sigma_com / sigma_cr,cs (9.1(3))")
    distortional_check: CriterionOut | None = Field(
        description="sigma_com / sigma_cr,dist (9.1(3))"
    )
    notes: list[str]
    trace: list[TraceStepOut]
    decision_path: list[DecisionStepOut]
