"""Engine objects to response schemas."""

from typing import TYPE_CHECKING, Literal

from stainless_csm import formatting as fmt
from stainless_csm import services
from stainless_csm.api import schemas as s
from stainless_csm.core.decision import DecisionStep
from stainless_csm.core.enums import SectionType, StainlessFamily
from stainless_csm.core.trace import CalcStep, CalcTrace, source_of
from stainless_csm.csm.bending import (
    BendingAxis,
    BendingResult,
    DesignAxisMethod,
    NeutralAxisInput,
    table_b2_rows,
)
from stainless_csm.csm.combined import InteractionCurves
from stainless_csm.csm.deformation_capacity import LIMITS, DeformationResult, SectionFamily
from stainless_csm.csm.plastic_zone import (
    AnalysisMethod,
    AveragedStrain,
    Criterion,
    MaterialRoute,
    StrainElement,
)
from stainless_csm.csm.scope import MemberType, ScopeReport, ScopeStatus
from stainless_csm.csm.slenderness import SlendernessResult
from stainless_csm.csm.stage import StageFrames
from stainless_csm.csm.stress_resultants import Resultants
from stainless_csm.data.repository import GradeRepository, csm_coefficients_for, member_limit_rows
from stainless_csm.material_models.csm_bilinear import CSMBilinearModel
from stainless_csm.materials.cold_formed import ColdFormedProduct
from stainless_csm.materials.material import Material
from stainless_csm.sections import detect
from stainless_csm.sections import properties as props
from stainless_csm.sections.templates import Fabrication, PlateRole, TemplatePlate

_PRODUCTS = {
    s.ColdFormedProductKey.PRESS_BRAKED: ColdFormedProduct.PRESS_BRAKED,
    s.ColdFormedProductKey.RHS: ColdFormedProduct.RHS,
    s.ColdFormedProductKey.CHS: ColdFormedProduct.CHS,
}

if TYPE_CHECKING:  # the solver (NumPy, pyCUFSM) loads only when a finite strip runs
    from stainless_csm.buckling.signature import BucklingResult


def _cold_formed_form(data: s.ColdFormedInput | None) -> services.ColdFormedForm | None:
    if data is None:
        return None
    return services.ColdFormedForm(
        product=_PRODUCTS[data.product],
        thickness=data.thickness,
        elongation_after_fracture=data.elongation_after_fracture,
        area=data.area,
        corner_radius=data.corner_radius,
        bend_radius_as_2t=data.bend_radius_as_2t,
        corners=data.corners,
        b=data.b,
        h=data.h,
        d=data.d,
    )


def material_form(data: s.MaterialInput) -> services.MaterialForm:
    return services.MaterialForm(
        designation=data.designation,
        family=data.family or StainlessFamily.AUSTENITIC,
        fy=data.fy if data.fy is not None else 210.0,
        fu=data.fu if data.fu is not None else 500.0,
        elastic_modulus=data.elastic_modulus,
        enhanced=data.enhanced,
        cold_formed=_cold_formed_form(data.cold_formed),
    )


def grades() -> list[s.GradeOut]:
    repo = GradeRepository.load_default()
    out = []
    for designation in repo.designations():
        g = repo.get(designation)
        out.append(
            s.GradeOut(
                designation=designation,
                label=services.grade_label(designation),
                family=g.family,
                strength_class=g.strength_class.value if g.strength_class else None,
                corrosion_class=g.corrosion_class.value if g.corrosion_class else None,
                fy=g.fy,
                fu=g.fu,
                note=g.note,
            )
        )
    return out


def material_out(material: Material, designation: str | None) -> s.MaterialOut:
    note = services.grade_note(designation) if designation else None
    info = material.cold_formed
    return s.MaterialOut(
        family=material.family,
        fy=material.fy,
        fu=material.fu,
        elastic_modulus=material.elastic_modulus,
        source=material.source,
        note=note,
        cold_formed_product=info.product if info else None,
        basic_fy=info.basic_fy if info else None,
        basic_fu=info.basic_fu if info else None,
        cold_formed_notes=list(info.notes) if info else [],
    )


def model_values(model: CSMBilinearModel) -> s.ModelValuesOut:
    return s.ModelValuesOut(
        yield_strain=model.yield_strain,
        ultimate_strain=model.ultimate_strain,
        strain_hardening_modulus=model.strain_hardening_modulus,
        strain_limit_c1=model.strain_limit_c1,
        strain_end=model.strain_end,
        stress_at_strain_limit_c1=model.stress_at_strain_limit_c1,
        hardening_ratio=model.hardening_ratio,
        strain_limit_ratio_c1=model.strain_limit_ratio_c1,
    )


def coefficients(selected: StainlessFamily | None = None) -> list[s.CoefficientsOut]:
    """Table B.1, optionally marking the row of the chosen family."""
    rows = []
    for family in StainlessFamily:
        c = csm_coefficients_for(family)
        rows.append(
            s.CoefficientsOut(family=family, c1=c.c1, c2=c.c2, c3=c.c3, selected=family is selected)
        )
    return rows


def step_source(step: CalcStep) -> s.SourceOut:
    source = source_of(step)
    return s.SourceOut(kind=source.kind, citation=source.citation)


def trace_steps(trace: CalcTrace) -> list[s.TraceStepOut]:
    return [
        s.TraceStepOut(
            symbol=step.symbol,
            description=step.description,
            clause=step.clause,
            formula=step.formula,
            substituted=step.substituted,
            value=step.value,
            unit=step.unit,
            line=fmt.step_line(step),
            latex=step.latex,
            source=step_source(step),
        )
        for step in trace
    ]


def decision_path_out(path: tuple[DecisionStep, ...]) -> list[s.DecisionStepOut]:
    return [
        s.DecisionStepOut(
            question=step.question,
            answer=step.answer,
            clause=step.clause,
            source=s.SourceOut(kind=step.source.kind, citation=step.source.citation),
        )
        for step in path
    ]


def resultants_out(r: Resultants) -> s.ResultantsOut:
    return s.ResultantsOut(
        force_compression=r.force_compression,
        force_tension=r.force_tension,
        distance_compression=r.distance_compression,
        distance_tension=r.distance_tension,
        lever_arm=r.lever_arm,
        moment=r.moment,
        balance=r.balance,
        parts=[
            s.ForcePartOut(
                name=p.name, side=p.side, force=p.force, distance=p.distance, moment=p.moment
            )
            for p in r.parts
        ],
    )


def stage_frames_out(frames: StageFrames) -> s.StageFramesOut:
    return s.StageFramesOut(
        load_case=s.LoadCaseKey(frames.load_case.value),
        yield_strain=frames.yield_strain,
        yield_stress=frames.yield_stress,
        ultimate_stress=frames.ultimate_stress,
        frames=[
            s.StageFrameOut(
                ratio=f.ratio,
                strain=f.strain,
                stress=f.stress,
                stress_over_yield=f.stress_over_yield,
                depth=list(f.depth),
                strain_profile=list(f.strain_profile),
                stress_profile=list(f.stress_profile),
                resistance=f.resistance,
                marks=[s.FrameMarkKey(m.value) for m in f.marks],
                resultants=None if f.resultants is None else resultants_out(f.resultants),
                axial_force=f.axial_force,
                neutral_depth=f.neutral_depth,
                fibre_force=None if f.fibre_force is None else [round(v, 1) for v in f.fibre_force],
            )
            for f in frames.frames
        ],
        source=s.SourceOut(kind=frames.source.kind, citation=frames.source.citation),
        fibre_depth=list(frames.fibre_depth),
        fibre_width=[round(v, 3) for v in frames.fibre_width],
        resultants_working=trace_steps(CalcTrace(frames.resultants_working)),
    )


def tension_form(data: s.TensionInput) -> services.TensionForm:
    return services.TensionForm(
        area=data.area,
        section_type=data.section_type,
        has_holes=data.has_holes,
        gamma_m0=data.gamma_m0,
    )


# --- B.5 -------------------------------------------------------------------------------

_FAMILY_KEYS = {
    SectionFamily.FLAT_PLATES: s.FamilyKey.FLAT_PLATES,
    SectionFamily.CIRCULAR_HOLLOW: s.FamilyKey.CIRCULAR_HOLLOW,
}


def deformation_form(request: s.DeformationRequest) -> services.DeformationForm:
    return services.DeformationForm(
        geometry=geometry_form(request.geometry),
        omega=request.omega,
        poisson_ratio=request.poisson_ratio,
    )


def _deformation(
    request: s.CompressionCase | s.BendingCase | s.CombinedCase,
) -> services.DeformationForm:
    return services.DeformationForm(
        geometry=geometry_form(request.geometry),
        omega=request.omega,
        poisson_ratio=request.poisson_ratio,
    )


def geometry_form(g: s.GeometryInput) -> services.GeometryForm:
    family = (
        None
        if g.family is None
        else SectionFamily.CIRCULAR_HOLLOW
        if g.family is s.FamilyKey.CIRCULAR_HOLLOW
        else SectionFamily.FLAT_PLATES
    )
    k_sigma = {
        PlateRole(role): value
        for role, value in (g.k_sigma.model_dump() if g.k_sigma else {}).items()
        if value is not None
    }
    return services.GeometryForm(
        kind=services.GeometryKind[g.kind.name],
        d=g.d,
        t=g.t,
        plates=tuple(
            services.PlateForm(p.label, p.width, p.thickness, p.k_sigma) for p in g.plates
        ),
        sigma_cr_cs=g.sigma_cr_cs,
        family=family,
        shape=g.shape,
        fabrication=None if g.fabrication is None else Fabrication(g.fabrication.value),
        h=g.h,
        b=g.b,
        tw=g.t_w,
        tf=g.t_f,
        r=g.r,
        s=g.s,
        c_stem=g.c_stem,
        r_o=g.r_o,
        k_sigma=k_sigma,
        sigma_cr_method=services.SigmaCrMethod[g.sigma_cr_method.name],
        strip_case=services.StripCase[g.strip_case.name],
    )


def slenderness_out(
    result: SlendernessResult, template_plates: tuple[TemplatePlate, ...] = ()
) -> s.SlendernessOut:
    by_label = {plate.label: plate for plate in template_plates}
    plates = [
        s.PlateOut(
            label=check.plate.label,
            width=check.plate.width,
            thickness=check.plate.thickness,
            width_to_thickness=check.width_to_thickness,
            k_sigma=check.plate.k_sigma,
            sigma_cr=check.sigma_cr,
            slenderness=check.slenderness,
            governing=check.plate.label == result.governing_label,
            role=_template_role(by_label, check.plate.label),
            plate_type=_template_type(by_label, check.plate.label),
            c_source=by_label[check.plate.label].source if check.plate.label in by_label else None,
        )
        for check in result.plates
    ]
    return s.SlendernessOut(
        source=s.SigmaCrSourceKey[result.source.name],
        source_label=result.source.value,
        sigma_cr_cs=result.sigma_cr_cs,
        value=result.slenderness,
        governing_label=result.governing_label,
        plates=plates,
        signature=None if result.buckling is None else _signature(result.buckling),
    )


def _signature(b: "BucklingResult") -> s.SignatureOut:
    return s.SignatureOut(
        load_case=b.load_case.value,
        half_wavelengths=list(b.half_wavelengths),
        critical_stresses=list(b.critical_stresses),
        minima=[
            s.CurveMinimumOut(
                half_wavelength=m.half_wavelength,
                critical_stress=m.critical_stress,
                scale=m.scale.value,
                used=m.half_wavelength == b.half_wavelength_cs,
            )
            for m in b.minima
        ],
        local_scale_limit=b.local_scale_limit,
        half_wavelength_cs=b.half_wavelength_cs or 0.0,
        rule=b.rule or "",
        nodes=[(y, z) for y, z in b.nodes],
        solver=f"{b.solver} {b.solver_version}",
        notes=list(b.notes),
    )


def _template_role(by_label: dict[str, TemplatePlate], label: str) -> s.PlateRoleKey | None:
    plate = by_label.get(label)
    return None if plate is None else s.PlateRoleKey(plate.role.value)


def _template_type(by_label: dict[str, TemplatePlate], label: str) -> s.PlateTypeKey | None:
    plate = by_label.get(label)
    return None if plate is None else s.PlateTypeKey(plate.kind.value)


def strain_limit_out(result: DeformationResult) -> s.StrainLimitOut:
    limits = LIMITS[result.family]
    return s.StrainLimitOut(
        zone=s.ZoneKey[result.zone.name],
        allowed=result.allowed,
        message=result.message,
        cap=result.cap,
        cap_source=s.CapSourceKey[result.cap_source.name],
        cap_label=result.cap_source.value,
        raw_ratio=result.raw_ratio,
        capped=result.capped,
        strain_ratio=result.strain_ratio,
        strain=result.strain,
        switch=limits.switch,
        upper=limits.upper,
    )


def family_key(family: SectionFamily) -> s.FamilyKey:
    return _FAMILY_KEYS[family]


# --- 7.4.3.5: plastic zone strain limits ----------------------------------------------------


def plastic_zone_form(request: s.PlasticZoneRequest) -> services.PlasticZoneForm:
    nodes, links = (
        ([], [])
        if request.custom_section is None
        else custom_nodes_and_links(request.custom_section)
    )
    return services.PlasticZoneForm(
        deformation=services.DeformationForm(
            geometry=geometry_form(request.geometry),
            omega=request.omega,
            poisson_ratio=request.poisson_ratio,
        ),
        section_type=request.section_type,
        route=MaterialRoute(request.material_model.value),
        eps_ed=request.eps_ed,
        sigma=request.sigma,
        v_ed=request.v_ed,
        v_pl_rd=request.v_pl_rd,
        f_d=request.f_d,
        f_rk=request.f_rk,
        gamma_m1=request.gamma_m1,
        custom_nodes=tuple(nodes),
        custom_links=tuple(links),
        l_b_cs=request.l_b_cs,
        elements=tuple(StrainElement(e.start, e.end, e.strain) for e in request.strain_elements),
        analysis_method=(
            None
            if request.analysis_method is None
            else AnalysisMethod(request.analysis_method.value)
        ),
    )


def averaged_strain_out(a: AveragedStrain | None) -> s.AveragedStrainOut | None:
    if a is None:
        return None
    return s.AveragedStrainOut(
        count=a.count, window_start=a.window_start, window_end=a.window_end, peak=a.peak
    )


def criterion_out(c: Criterion | None) -> s.CriterionOut | None:
    if c is None:
        return None
    return s.CriterionOut(
        clause=c.clause, label=c.label, ratio=c.ratio, limit=c.limit, satisfied=c.satisfied
    )


# --- 9.1 and 9.2: serviceability -------------------------------------------------------------


def deflection_form(request: s.DeflectionRequest) -> services.DeflectionForm:
    return services.DeflectionForm(
        sigma_1=request.sigma_1,
        sigma_2=request.sigma_2,
        deflection_e=request.deflection_e,
        sigma_com=request.sigma_com,
        geometry=None if request.geometry is None else geometry_form(request.geometry),
        poisson_ratio=request.poisson_ratio,
        sigma_cr_dist=request.sigma_cr_dist,
    )


# --- compression -----------------------------------------------------------------------


def compression_form(request: s.CompressionCase) -> services.CompressionForm:
    nodes, links = (
        ([], [])
        if request.custom_section is None
        else custom_nodes_and_links(request.custom_section)
    )
    return services.CompressionForm(
        deformation=_deformation(request),
        area=request.area,
        gamma_m0=request.gamma_m0,
        custom_nodes=tuple(nodes),
        custom_links=tuple(links),
    )


# --- bending ---------------------------------------------------------------------------


def bending_form(request: s.BendingCase) -> services.BendingForm:
    """The bending request: its geometry carries the k_sigma (or sigma_cr,cs) of bending."""
    nodes, links = (
        ([], [])
        if request.custom_section is None
        else custom_nodes_and_links(request.custom_section)
    )
    return services.BendingForm(
        deformation=_deformation(request),
        section_type=request.section_type,
        axis=None if request.axis is None else BendingAxis(request.axis.value),
        w_el=request.w_el,
        w_pl=request.w_pl,
        gamma_m0=request.gamma_m0,
        lambda_lt=request.lambda_lt,
        m_c_rd=request.m_c_rd,
        neutral_axis=neutral_axis_input(request.neutral_axis),
        symmetric_about_axis=request.symmetric_about_axis,
        custom_nodes=tuple(nodes),
        custom_links=tuple(links),
        hogging=request.hogging,
    )


def neutral_axis_input(request: s.NeutralAxisRequest | None) -> NeutralAxisInput | None:
    """The typed B.6.3.3 inputs; the engine checks the positions."""
    if request is None:
        return None
    return NeutralAxisInput(
        depth=request.depth,
        elastic_axis=request.elastic_axis,
        method=DesignAxisMethod(request.method.value),
        plastic_axis=request.plastic_axis,
    )


def max_strain_out(result: BendingResult) -> s.MaxStrainOut | None:
    """ε_csm,t, ε_csm,max and the design axis of B.6.3.3, where it applies."""
    m = result.max_strain
    if m is None:
        return None
    return s.MaxStrainOut(
        method=s.DesignAxisMethodKey(m.method.value),
        depth=m.depth,
        elastic_axis=m.elastic_axis,
        plastic_axis=m.plastic_axis,
        compression_ratio=m.compression_ratio,
        elastic_tension_ratio=m.elastic_tension_ratio,
        recalculated=m.recalculated,
        design_axis=m.design_axis,
        tension_ratio=m.tension_ratio,
        max_ratio=m.max_ratio,
    )


def table_b2_out(result: BendingResult) -> list[s.BendingParameterRowOut]:
    """Table B.2 as printed, with the row that gave α marked."""
    return [
        s.BendingParameterRowOut(
            section=row.section,
            section_type=SectionType(row.section_type),
            axis=row.axis,
            aspect_ratio=row.aspect_ratio,
            alpha=row.alpha,
            selected=row == result.alpha_row,
        )
        for row in table_b2_rows()
    ]


# --- combined (B.6.4.1) ----------------------------------------------------------------


VERDICT_LABEL = (
    "The Annex B criterion alone (B.6.4.1): satisfied or not satisfied. Member buckling (8.3) is "
    "outside Annex B and is not checked."
)


def _axis_form(request: s.CombinedAxisRequest | None) -> services.CombinedAxisForm | None:
    if request is None:
        return None
    return services.CombinedAxisForm(
        geometry=geometry_form(request.geometry),
        w_el=request.w_el,
        w_pl=request.w_pl,
        lambda_lt=request.lambda_lt,
        m_c_rd=request.m_c_rd,
    )


def combined_form(request: s.CombinedCase) -> services.CombinedForm:
    nodes, links = (
        ([], [])
        if request.custom_section is None
        else custom_nodes_and_links(request.custom_section)
    )
    return services.CombinedForm(
        section_type=request.section_type,
        compression=_deformation(request),
        area=request.area,
        gamma_m0=request.gamma_m0,
        n_ed=request.n_ed,
        m_y_ed=request.m_y_ed,
        m_z_ed=request.m_z_ed,
        bending_y=_axis_form(request.bending_y),
        bending_z=_axis_form(request.bending_z),
        m_ed=request.m_ed,
        bending=_axis_form(request.bending),
        rhs_b=request.rhs_b,
        rhs_h=request.rhs_h,
        rhs_t=request.rhs_t,
        i_b=request.i_b,
        i_t_f=request.i_t_f,
        custom_nodes=tuple(nodes),
        custom_links=tuple(links),
    )


def _points(points: tuple[tuple[float, float], ...] | None) -> list[s.CurvePointOut] | None:
    if points is None:
        return None
    return [s.CurvePointOut(x=x, y=y) for x, y in points]


def combined_curves_out(curves: InteractionCurves) -> s.InteractionCurvesOut:
    return s.InteractionCurvesOut(
        y_curve=_points(curves.y_curve),
        z_curve=_points(curves.z_curve),
        alpha_curve=_points(curves.alpha_curve) or [],
        contour=_points(curves.contour),
        chs_b28=_points(curves.chs_b28),
        chs_b29=_points(curves.chs_b29),
    )


def combined_component_out(
    deformation: services.DeformationOutcome,
    strain_ratio: float,
    formula_label: str,
    resistance: float,
) -> s.CombinedComponentOut:
    return s.CombinedComponentOut(
        slenderness=slenderness_out(deformation.slenderness, deformation.template_plates),
        strain_limit=strain_limit_out(deformation.capacity),
        strain_ratio=strain_ratio,
        formula_label=formula_label,
        resistance=resistance,
    )


# --- comparison ------------------------------------------------------------------------


def comparison_form(request: s.ComparisonRequest) -> services.DeformationForm:
    return deformation_form(
        s.DeformationRequest(
            material=request.material,
            geometry=request.geometry,
            omega=request.omega,
            poisson_ratio=request.poisson_ratio,
        )
    )


def comparison_point_out(point: services.ComparisonPoint) -> s.ComparisonPointOut:
    capacity = point.capacity
    return s.ComparisonPointOut(
        factor=point.factor,
        slenderness=point.slenderness,
        zone=s.ZoneKey[capacity.zone.name],
        strain_ratio=capacity.strain_ratio,
        strain=capacity.strain,
        stress=point.stress,
        governing_label=point.governing_label,
    )


def reference_out(reference: services.ReferenceSection) -> s.ReferenceSectionOut:
    return s.ReferenceSectionOut(
        key=reference.key, label=reference.label, point=comparison_point_out(reference.point)
    )


# --- section properties ----------------------------------------------------------------


def custom_nodes_and_links(
    request: s.CustomPropertiesRequest,
) -> tuple[list[props.CustomNode], list[props.CustomLink]]:
    """The tables of a custom section as the engine reads them."""
    return (
        [props.CustomNode(id=n.id, x=n.x, y=n.y) for n in request.nodes],
        [
            props.CustomLink(
                from_node=link.from_node, to_node=link.to_node, thickness=link.thickness
            )
            for link in request.links
        ],
    )


def section_geometry_form(request: s.SectionPropertiesRequest) -> services.GeometryForm:
    """The dimensions of a properties request as the template geometry the engine reads."""
    return services.GeometryForm(
        kind=services.GeometryKind.TEMPLATE,
        shape=request.shape,
        fabrication=None if request.fabrication is None else Fabrication(request.fabrication.value),
        d=request.d,
        t=request.t,
        h=request.h,
        b=request.b,
        tw=request.t_w,
        tf=request.t_f,
        r=request.r,
        s=request.s,
        r_o=request.r_o,
    )


def _six(value: float) -> float:
    """Six significant figures: what the table shows and what Use copies. Rounding noise is 0."""
    return 0.0 if abs(value) < 1e-9 else float(f"{value:.6g}")


def _differ(a: float, b: float) -> bool:
    return abs(a - b) > 1e-9 * max(abs(a), abs(b), 1.0)


def property_rows(p: props.SectionProperties) -> list[s.PropertyRowOut]:
    """The table in reading order. Names and units are the engine's; the browser only shows them."""
    rows: list[s.PropertyRowOut] = []

    def add(
        group: str,
        key: str,
        symbol: str,
        name: str,
        value: float,
        unit: str,
        note: str | None = None,
    ) -> None:
        row = s.PropertyRowOut(
            key=key, symbol=symbol, name=name, value=_six(value), unit=unit, group=group, note=note
        )
        rows.append(row)

    area = "Area and centroid"
    from_origin = f"from {p.origin}"
    area_note = (
        "gross, with the fillets and welds"
        if p.from_box
        else "sum of length × thickness of the links; overlaps at the joints are not removed"
    )
    add(area, "A", "A", "Cross-sectional area", p.area, "mm²", area_note)
    add(area, "y_c", "y_c", "Centroid, horizontal", p.y_c, "mm", from_origin)
    add(area, "z_c", "z_c", "Centroid, vertical", p.z_c, "mm", from_origin)
    add(area, "e_top", "e_top", "Centroid to the top fibre", p.e_top, "mm")
    add(area, "e_bottom", "e_bottom", "Centroid to the bottom fibre", p.e_bottom, "mm")
    add(area, "e_left", "e_left", "Centroid to the left fibre", p.e_left, "mm")
    add(area, "e_right", "e_right", "Centroid to the right fibre", p.e_right, "mm")

    second = "Second moment of area (about the centroid)"
    add(second, "I_y", "I_y", "Second moment about y-y", p.i_y, "mm⁴")
    add(second, "I_z", "I_z", "Second moment about z-z", p.i_z, "mm⁴")
    if p.principal is not None:
        add(second, "I_yz", "I_yz", "Product of inertia", p.i_yz, "mm⁴")

    elastic = "Elastic section modulus"
    for axis, sides in (
        ("y", {"top": p.w_el_y_top, "bottom": p.w_el_y_bottom}),
        ("z", {"left": p.w_el_z_left, "right": p.w_el_z_right}),
    ):
        smaller = min(sides, key=lambda side: sides[side])
        differing = _differ(*sides.values())
        note = f"the smaller one, at the {smaller} fibre" if differing else None
        name = f"Elastic modulus about {axis}-{axis}"
        add(elastic, f"W_el_{axis}", f"W_el,{axis}", name, sides[smaller], "mm³", note)
        if differing:
            for side, value in sides.items():
                key = f"W_el_{axis}_{side}"
                add(elastic, key, f"W_el,{axis}", f"{name}, {side} fibre", value, "mm³")

    plastic = "Plastic section modulus"
    note_y = (
        "height of the equal-area line above the lowest point"
        if p.from_box
        else "y of the equal-area horizontal line, in your coordinates"
    )
    note_z = (
        "distance of the equal-area line from the leftmost point"
        if p.from_box
        else "x of the equal-area vertical line, in your coordinates"
    )
    add(plastic, "z_pl_y", "z_pl,y", "Plastic neutral axis for y-y", p.plastic_axis_y, "mm", note_y)
    add(plastic, "W_pl_y", "W_pl,y", "Plastic modulus about y-y", p.w_pl_y, "mm³")
    add(plastic, "y_pl_z", "y_pl,z", "Plastic neutral axis for z-z", p.plastic_axis_z, "mm", note_z)
    add(plastic, "W_pl_z", "W_pl,z", "Plastic modulus about z-z", p.w_pl_z, "mm³")

    if p.shear_centre_y is not None and p.shear_centre_z is not None:
        shear = f"Shear centre ({props.SHEAR_CENTRE_LABEL})"
        shear_note = f"{props.SHEAR_CENTRE_LABEL}: {p.shear_centre_note}"
        add(shear, "y_s", "y_s", "Shear centre, horizontal", p.shear_centre_y, "mm", shear_note)
        add(shear, "z_s", "z_s", "Shear centre, vertical", p.shear_centre_z, "mm", shear_note)

    if p.principal is not None:
        axes = "Principal axes (angle)" if p.from_box else "Principal axes"
        angle = p.principal.angle_deg
        add(axes, "theta_u", "θ_u", "Major axis u from the y axis", angle, "°",
            "counter-clockwise, z up")  # fmt: skip
        add(axes, "I_u", "I_u", "Second moment about the major axis u", p.principal.i_u, "mm⁴")
        add(axes, "I_v", "I_v", "Second moment about the minor axis v", p.principal.i_v, "mm⁴")
        for name, about in (("u", p.principal.about_u), ("v", p.principal.about_v)):
            add(axes, f"W_el_{name}", f"W_el,{name}", f"Elastic modulus about {name}-{name}, "
                "the fibre that yields first", about.w_el, "mm³")  # fmt: skip
            add(axes, f"W_pl_{name}", f"W_pl,{name}", f"Plastic modulus about {name}-{name}",
                about.w_pl, "mm³")  # fmt: skip
    return rows


def _principal_bending(about: props.PrincipalBending) -> s.PrincipalBendingOut:
    return s.PrincipalBendingOut(
        normal=s.PointOut(y=about.normal[0], z=about.normal[1]),
        depth=about.depth,
        elastic_axis=about.elastic_axis,
        plastic_axis=about.plastic_axis,
        w_el_low=about.w_el_low,
        w_el_high=about.w_el_high,
        w_el=about.w_el,
        w_pl=about.w_pl,
    )


def _modulus(sides: dict[str, float]) -> s.ElasticModulusOut:
    smaller = min(sides, key=lambda side: sides[side])
    equal = not _differ(*sides.values())
    return s.ElasticModulusOut(
        value=sides[smaller], smaller_side="equal" if equal else smaller, sides=sides
    )


def _node_point(point: tuple[float, float]) -> s.NodePointOut:
    return s.NodePointOut(x=point[0], y=point[1])


def detected_section_out(d: detect.DetectedSection | None) -> s.DetectedSectionOut | None:
    """The detection of a custom section; None where there is none."""
    if d is None:
        return None
    return s.DetectedSectionOut(
        shape=d.shape,
        description=d.description,
        reason=d.reason,
        label=d.label,
        symmetric_about_y=d.symmetric_about_y,
        symmetric_about_z=d.symmetric_about_z,
        symmetric_about_diagonal=d.symmetric_about_diagonal,
        legs_equal=d.legs_equal,
        major_axis="y" if d.major_axis == "y" else "z" if d.major_axis == "z" else None,
        web_horizontal=d.web_horizontal,
        dimensions=dict(d.dimensions),
        width=d.width,
        height=d.height,
        plates=[
            s.DetectedPlateOut(
                links=[i + 1 for i in plate.links],
                start=_node_point(plate.start),
                end=_node_point(plate.end),
                thickness=plate.thickness,
                length=plate.length,
                role=_role(plate.role),
            )
            for plate in d.plates
        ],
        plate_roles=[_role(role) for role in d.plate_roles],
        notes=list(d.notes),
        tolerance=d.tolerance,
    )


def _role(role: str) -> Literal["internal", "outstand", "free"]:
    if role == detect.INTERNAL:
        return "internal"
    return "outstand" if role == detect.OUTSTAND else "free"


def section_properties_out(
    p: props.SectionProperties, detected: detect.DetectedSection | None = None
) -> s.SectionPropertiesResponse:
    return s.SectionPropertiesResponse(
        shape=p.shape,
        label=props.LABEL,
        method=(
            "The outline is a polygon (fillets and corner radii are arcs of many segments, welds "
            "are triangles of leg s); Green's theorem gives A, the centroid and the second "
            "moments. The plastic neutral axis cuts the area in two equal halves."
            if p.from_box
            else "Each link is a rectangle of its length and thickness (the thin-walled line "
            "model, overlaps at the joints are not removed); Green's theorem gives A, the "
            "centroid and the second moments. The plastic neutral axis cuts the area in two "
            "equal halves."
        ),
        origin=p.origin,
        width=p.width,
        height=p.height,
        area=p.area,
        centroid=s.PointOut(y=p.y_c, z=p.z_c),
        fibres=s.FibreDistancesOut(top=p.e_top, bottom=p.e_bottom, left=p.e_left, right=p.e_right),
        i_y=p.i_y,
        i_z=p.i_z,
        i_yz=p.i_yz,
        w_el_y=_modulus({"top": p.w_el_y_top, "bottom": p.w_el_y_bottom}),
        w_el_z=_modulus({"left": p.w_el_z_left, "right": p.w_el_z_right}),
        plastic_axis_y=p.plastic_axis_y,
        plastic_axis_z=p.plastic_axis_z,
        w_pl_y=p.w_pl_y,
        w_pl_z=p.w_pl_z,
        shear_centre=None
        if p.shear_centre_y is None or p.shear_centre_z is None
        else s.ShearCentreOut(
            point=s.PointOut(y=p.shear_centre_y, z=p.shear_centre_z),
            label=props.SHEAR_CENTRE_LABEL,
            note=p.shear_centre_note,
        ),
        principal=None
        if p.principal is None
        else s.PrincipalAxesOut(
            angle_deg=p.principal.angle_deg,
            i_u=p.principal.i_u,
            i_v=p.principal.i_v,
            about_u=_principal_bending(p.principal.about_u),
            about_v=_principal_bending(p.principal.about_v),
        ),
        rows=property_rows(p),
        notes=[
            "Reference values. The area A is the area of every calculation; W_el and W_pl enter "
            "a calculation only when you click Use, which copies the value into its input field.",
            "No torsion constant or warping constant: Annex B does not use them.",
        ],
        detected=detected_section_out(detected),
    )


# --- B.1 to B.3: the summary ------------------------------------------------------------------

_SCOPE_KEYS = {
    ScopeStatus.SATISFIED: s.ScopeStatusKey.SATISFIED,
    ScopeStatus.NOT_SATISFIED: s.ScopeStatusKey.NOT_SATISFIED,
    ScopeStatus.NOT_CHECKED: s.ScopeStatusKey.NOT_CHECKED,
}
_CASE_KEYS = {
    services.CaseStatus.COMPUTED: s.CaseStatusKey.COMPUTED,
    services.CaseStatus.NOT_APPLICABLE: s.CaseStatusKey.NOT_APPLICABLE,
    services.CaseStatus.WAITING: s.CaseStatusKey.WAITING,
    services.CaseStatus.INVALID: s.CaseStatusKey.INVALID,
}


def summary_form(request: s.SummaryRequest) -> services.SummaryForm:
    return services.SummaryForm(
        material=material_form(request.material),
        tension=None if request.tension is None else tension_form(request.tension),
        compression=None if request.compression is None else compression_form(request.compression),
        bending=tuple(bending_form(case) for case in request.bending),
        combined=None if request.combined is None else combined_form(request.combined),
        member_type=None if request.member_type is None else MemberType(request.member_type.value),
        member_lambda_major=request.member_lambda_major,
        member_lambda_minor=request.member_lambda_minor,
    )


def scope_report_out(report: ScopeReport, trace: CalcTrace) -> s.ScopeReportOut:
    return s.ScopeReportOut(
        status=_SCOPE_KEYS[report.status],
        checks=[
            s.ScopeCheckOut(
                name=c.name,
                status=_SCOPE_KEYS[c.status],
                reason=c.reason,
                clause=c.clause,
                case=c.case,
            )
            for c in report.checks
        ],
        notes=list(report.notes),
        trace=trace_steps(trace),
    )


def summary_case_out(case: services.SummaryCase) -> s.SummaryCaseOut:
    verdict = case.verdict
    return s.SummaryCaseOut(
        key=case.key,
        label=case.label,
        status=_CASE_KEYS[case.status],
        reason=case.reason,
        missing=list(case.missing),
        resistances=[
            s.NamedResistanceOut(
                replaces=r.replaces,
                equals=r.equals,
                formula=r.formula,
                clause=r.clause,
                value=r.value,
                unit="N" if r.unit == "N" else "N mm",
            )
            for r in case.resistances
        ],
        verdict=None
        if verdict is None
        else s.CombinedVerdictOut(
            formula=verdict.formula,
            criterion=verdict.criterion,
            satisfied=verdict.satisfied,
            reason=verdict.reason,
            clause=verdict.clause,
            verdict_label=VERDICT_LABEL,
        ),
        decision_path=decision_path_out(case.decision_path),
        notes=list(case.notes),
    )


def member_types_out() -> list[s.MemberTypeOut]:
    """Table 8.3 (λ̄0 only), grouped by member type."""
    out: list[s.MemberTypeOut] = []
    for member in MemberType:
        rows = [r for r in member_limit_rows() if r.member_type == member.value]
        out.append(
            s.MemberTypeOut(
                key=s.MemberTypeKey(member.value),
                label=member.label,
                limits=[
                    s.MemberLimitOut(
                        axis=r.axis,  # type: ignore[arg-type]
                        austenitic=r.lambda_0["austenitic"],
                        duplex=r.lambda_0["duplex"],
                        ferritic=r.lambda_0["ferritic"],
                    )
                    for r in rows
                ],
            )
        )
    return out
