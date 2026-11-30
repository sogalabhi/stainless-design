"""The /api/v1 endpoints. Each one: build inputs, call services, map to the response."""

from typing import Any

from fastapi import APIRouter

from stainless_csm import services
from stainless_csm.api import mappers
from stainless_csm.api import schemas as s
from stainless_csm.input_help import load_input_help
from stainless_csm.material_models.csm_bilinear import CSMBilinearModel
from stainless_csm.symbols import symbols_for
from stainless_csm.viz import plotly_figures

router = APIRouter(prefix="/api/v1")

ERRORS: dict[int | str, dict[str, Any]] = {422: {"model": s.ErrorResponse}}


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/grades", response_model=list[s.GradeOut])
def grades() -> list[s.GradeOut]:
    """Table 5.1."""
    return mappers.grades()


@router.get("/symbols", response_model=list[s.SymbolOut])
def symbols(topic: str | None = None) -> list[s.SymbolOut]:
    """The symbol glossary, one line per symbol. `topic` filters it (material, tension, ...)."""
    return [
        s.SymbolOut(
            symbol=e.symbol,
            latex=e.latex,
            name=e.name,
            meaning=e.meaning,
            unit=e.unit,
            clause=e.clause,
            group=e.group,
            topics=list(e.topics),
            detail=e.detail,
            diagram=e.diagram,
        )
        for e in symbols_for(topic)
    ]


@router.get("/input-help", response_model=list[s.InputHelpOut])
def input_help() -> list[s.InputHelpOut]:
    """The "?" help for every input: what, why, where to get it, and its source tag."""
    return [
        s.InputHelpOut(
            key=e.key,
            name=e.name,
            what=e.what,
            why=e.why,
            where=e.where,
            source=e.source,
            in_standard=e.in_standard,
        )
        for e in load_input_help()
    ]


@router.get("/csm-coefficients", response_model=list[s.CoefficientsOut])
def csm_coefficients() -> list[s.CoefficientsOut]:
    """Table B.1."""
    return mappers.coefficients()


@router.post("/material-model", response_model=s.MaterialModelResponse, responses=ERRORS)
def material_model(request: s.MaterialModelRequest) -> s.MaterialModelResponse:
    """B.4: the CSM bilinear model for a material."""
    material = services.build_material(mappers.material_form(request.material))
    model = CSMBilinearModel(material)
    schematic = request.graph_view is s.GraphView.SCHEMATIC
    return s.MaterialModelResponse(
        material=mappers.material_out(material, request.material.designation),
        values=mappers.model_values(model),
        hint=services.material_hint(model),
        coefficients=mappers.coefficients(material.family),
        trace=mappers.trace_steps(model.trace),
        figure=plotly_figures.stress_strain_figure(model, schematic),
    )


@router.post("/tension", response_model=s.TensionResponse, responses=ERRORS)
def tension(request: s.TensionRequest) -> s.TensionResponse:
    """B.6.1: CSM tension resistance."""
    material = services.build_material(mappers.material_form(request.material))
    model = CSMBilinearModel(material)
    form = mappers.tension_form(request.tension)
    result = services.run_tension(model, form)
    schematic = request.graph_view is s.GraphView.SCHEMATIC
    return s.TensionResponse(
        material=mappers.material_out(material, request.material.designation),
        strain_ratio=result.strain_ratio,
        governing=s.GoverningKey[result.governing.name],
        governing_label=result.governing.value,
        strain=result.strain,
        design_stress=result.design_stress,
        resistance=result.resistance,
        yield_resistance=result.yield_resistance,
        above_yield=result.above_yield,
        frames=mappers.stage_frames_out(result.frames),
        notes=list(result.notes),
        trace=mappers.trace_steps(result.trace),
        decision_path=mappers.decision_path_out(result.decision_path),
        figure=plotly_figures.stress_strain_figure(model, schematic, result),
    )


@router.post("/deformation-capacity", response_model=s.DeformationResponse, responses=ERRORS)
def deformation_capacity(request: s.DeformationRequest) -> s.DeformationResponse:
    """B.5: cross-section slenderness and the strain limit eps_csm / eps_y (B.6, B.7)."""
    material = services.build_material(mappers.material_form(request.material))
    model = CSMBilinearModel(material)
    outcome = services.run_deformation_capacity(model, mappers.deformation_form(request))
    return s.DeformationResponse(
        material=mappers.material_out(material, request.material.designation),
        family=mappers.family_key(outcome.family),
        slenderness=mappers.slenderness_out(outcome.slenderness, outcome.template_plates),
        strain_limit=mappers.strain_limit_out(outcome.capacity),
        notes=list(outcome.notes),
        trace=mappers.trace_steps(outcome.trace),
        figure=plotly_figures.base_curve_figure(outcome.capacity),
    )


@router.post("/plastic-zone-strain-limits", response_model=s.PlasticZoneResponse, responses=ERRORS)
def plastic_zone_strain_limits(request: s.PlasticZoneRequest) -> s.PlasticZoneResponse:
    """7.4.3.5: CSM strain limits for the plastic zone method (Formulae 7.7 to 7.12)."""
    material = services.build_material(mappers.material_form(request.material))
    model = CSMBilinearModel(material)
    outcome = services.run_plastic_zone(model, mappers.plastic_zone_form(request))
    r = outcome.result
    custom = outcome.custom
    return s.PlasticZoneResponse(
        material=mappers.material_out(material, request.material.designation),
        slenderness=mappers.slenderness_out(
            outcome.deformation.slenderness, outcome.deformation.template_plates
        ),
        material_model=s.MaterialRouteKey(r.route.value),
        zone=r.zone,  # type: ignore[arg-type]
        upper_limit=r.upper_limit,
        cap=r.cap,
        capped=r.capped,
        strain_ratio=r.strain_ratio,
        strain=r.strain,
        n=r.n,
        strain_check=mappers.criterion_out(r.strain_check),  # type: ignore[arg-type]
        shear_check=mappers.criterion_out(r.shear_check),
        rho=r.rho,
        rho_csm=r.rho_csm,
        resistance_check=mappers.criterion_out(r.resistance_check),
        f_rd=r.f_rd,
        eps_ed=r.eps_ed,
        averaging=mappers.averaged_strain_out(r.averaged),
        notes=list(outcome.notes),
        warnings=list(outcome.warnings),
        trace=mappers.trace_steps(outcome.trace),
        decision_path=mappers.decision_path_out(r.decision_path),
        detected_section=mappers.detected_section_out(None if custom is None else custom.detected),
    )


@router.post("/deflection", response_model=s.DeflectionResponse, responses=ERRORS)
def deflection(request: s.DeflectionRequest) -> s.DeflectionResponse:
    """9.1 and 9.2: secant modulus for deflections (Formulae 9.1, 9.2) and the 9.1(3) limits."""
    material = services.build_material(mappers.material_form(request.material))
    outcome = services.run_deflection(material, mappers.deflection_form(request))
    r = outcome.result
    return s.DeflectionResponse(
        material=mappers.material_out(material, request.material.designation),
        n=r.n,
        e_s_1=r.e_s_1,
        e_s_2=r.e_s_2,
        e_s_ser=r.e_s_ser,
        ratio=r.ratio,
        deflection=r.deflection,
        slenderness=None
        if outcome.slenderness is None
        else mappers.slenderness_out(outcome.slenderness, outcome.template_plates),
        local_check=mappers.criterion_out(r.local_check),
        distortional_check=mappers.criterion_out(r.distortional_check),
        notes=list(outcome.notes),
        trace=mappers.trace_steps(outcome.trace),
        decision_path=mappers.decision_path_out(r.decision_path),
    )


@router.post("/compression", response_model=s.CompressionResponse, responses=ERRORS)
def compression(request: s.CompressionRequest) -> s.CompressionResponse:
    """B.6.2: CSM compression resistance (B.5 for the section, then B.15 to B.17)."""
    material = services.build_material(mappers.material_form(request.material))
    model = CSMBilinearModel(material)
    outcome = services.run_compression(model, mappers.compression_form(request))
    result = outcome.result
    schematic = request.graph_view is s.GraphView.SCHEMATIC
    deformation = outcome.deformation
    custom_notes = [] if outcome.custom is None else list(outcome.custom.notes)
    return s.CompressionResponse(
        material=mappers.material_out(material, request.material.designation),
        family=mappers.family_key(deformation.family),
        slenderness=mappers.slenderness_out(deformation.slenderness, deformation.template_plates),
        strain_limit=mappers.strain_limit_out(deformation.capacity),
        strain_ratio=result.strain_ratio,
        formula=s.CompressionFormulaKey[result.formula.name],
        formula_label=result.formula.value,
        design_stress=result.design_stress,
        resistance=result.resistance,
        yield_resistance=result.yield_resistance,
        above_yield=result.above_yield,
        frames=mappers.stage_frames_out(result.frames),
        notes=list(deformation.notes) + list(result.notes) + custom_notes,
        trace=mappers.trace_steps(outcome.trace),
        decision_path=mappers.decision_path_out(result.decision_path),
        detected_section=mappers.detected_section_out(
            None if outcome.custom is None else outcome.custom.detected
        ),
        capacity_figure=plotly_figures.compression_capacity_figure(
            model, deformation.capacity, result
        ),
        point_figure=plotly_figures.compression_point_figure(model, schematic, result),
    )


@router.post("/bending", response_model=s.BendingResponse, responses=ERRORS)
def bending(request: s.BendingRequest) -> s.BendingResponse:
    """B.6.3.1 to B.6.3.3: CSM bending resistance (B.5 for the section in bending, then B.19 or
    B.20 with the α of Table B.2; B.18 for 0.2 < λ_LT <= 0.4; ε_csm,max for an axis that is not
    one of symmetry)."""
    material = services.build_material(mappers.material_form(request.material))
    model = CSMBilinearModel(material)
    form = mappers.bending_form(request)
    outcome = services.run_bending(model, form)
    result = outcome.result
    deformation = outcome.deformation
    custom = outcome.custom
    custom_notes = [] if custom is None else list(custom.notes)
    return s.BendingResponse(
        material=mappers.material_out(material, request.material.designation),
        family=mappers.family_key(deformation.family),
        slenderness=mappers.slenderness_out(deformation.slenderness, deformation.template_plates),
        strain_limit=mappers.strain_limit_out(deformation.capacity),
        strain_ratio=result.strain_ratio,
        design_strain_ratio=result.design_strain_ratio,
        formula=s.BendingFormulaKey[result.formula.name],
        formula_label=result.formula.value,
        alpha=result.alpha,
        table_b2=mappers.table_b2_out(result),
        w_el=outcome.w_el,
        w_pl=outcome.w_pl,
        w_el_source=outcome.w_el_source,
        w_pl_source=outcome.w_pl_source,
        elastic_moment=result.elastic_moment,
        plastic_moment=result.plastic_moment,
        resistance=result.resistance,
        m_c_rd=result.m_c_rd,
        m_c_rd_source=None
        if result.m_c_rd is None
        else ("typed" if outcome.m_c_rd_computed is None else "computed"),
        m_c_rd_class=None
        if outcome.m_c_rd_computed is None
        else outcome.m_c_rd_computed.section_class,
        m_c_rd_basis=None if outcome.m_c_rd_computed is None else outcome.m_c_rd_computed.basis,
        interpolated_resistance=result.interpolated_resistance,
        design_resistance=result.design_resistance,
        max_strain=mappers.max_strain_out(result),
        above_elastic=result.above_elastic,
        above_plastic=result.above_plastic,
        frames=mappers.stage_frames_out(result.frames),
        notes=custom_notes
        + list(outcome.moduli_notes)
        + ([] if outcome.m_c_rd_computed is None else list(outcome.m_c_rd_computed.notes))
        + list(deformation.notes)
        + list(result.notes),
        trace=mappers.trace_steps(outcome.trace),
        decision_path=mappers.decision_path_out(result.decision_path),
        detected_section=mappers.detected_section_out(None if custom is None else custom.detected),
        symmetry_used=None if custom is None else custom.symmetric,
        symmetry_source=None if custom is None else custom.symmetry_source,
        section_type_matches=None if custom is None else custom.shape_matches,
        moment_figure=plotly_figures.bending_moment_figure(
            model, deformation.capacity, result, outcome.w_el, outcome.w_pl, form.gamma_m0
        ),
        blocks_figure=plotly_figures.bending_blocks_figure(model, result),
    )


@router.post("/combined", response_model=s.CombinedResponse, responses=ERRORS)
def combined(request: s.CombinedRequest) -> s.CombinedResponse:
    """B.6.4.1 (rectangular hollow section), B.6.4.2 (I-section) or B.6.4.3 (circular hollow
    section) under compression and bending (B.5 and B.6.2 in compression, B.5 and B.6.3 about each
    axis with a moment, then B.21 to B.24, B.23 to B.27 or B.28 and B.29). The one place
    where the verdict is shown: the Annex B criterion alone, not member buckling."""
    material = services.build_material(mappers.material_form(request.material))
    model = CSMBilinearModel(material)
    outcome = services.run_combined(model, mappers.combined_form(request))
    result = outcome.result
    comp = outcome.compression
    custom = outcome.custom

    def bending_out(run: services.BendingOutcome | None) -> s.CombinedComponentOut | None:
        if run is None:
            return None
        return mappers.combined_component_out(
            run.deformation,
            run.result.strain_ratio,
            run.result.formula.value,
            run.result.design_resistance,
        )

    return s.CombinedResponse(
        material=mappers.material_out(material, request.material.designation),
        family=mappers.family_key(comp.deformation.family),
        formula=s.CombinedFormulaKey[result.formula.name],
        formula_label=result.formula.value,
        n_csm=result.n_csm,
        lambda_p_cs=result.lambda_p_cs,
        a_w=result.a_w,
        a_f=result.a_f,
        a=result.a,
        m_n_y_rd=result.m_n_y_rd,
        m_n_z_rd=result.m_n_z_rd,
        m_n_rd=result.m_n_rd,
        m_ed=result.m_ed,
        alpha_csm=result.alpha,
        alpha_csm_z=result.alpha_z,
        criterion=result.criterion,
        satisfied=result.satisfied,
        verdict_label=mappers.VERDICT_LABEL,
        reason=result.reason,
        compression=mappers.combined_component_out(
            comp.deformation,
            comp.result.strain_ratio,
            comp.result.formula.value,
            comp.result.resistance,
        ),
        bending_y=bending_out(outcome.bending_y),
        bending_z=bending_out(outcome.bending_z),
        bending=bending_out(outcome.bending),
        n_ed=request.n_ed,
        m_y_ed=request.m_y_ed,
        m_z_ed=request.m_z_ed,
        b=outcome.dimensions.get("b"),
        h=outcome.dimensions.get("h"),
        t=outcome.dimensions.get("t_f", outcome.dimensions.get("t")),
        dimensions_source=outcome.dimensions_source,
        curves=mappers.combined_curves_out(result.curves),
        notes=list(outcome.notes)
        + ([] if custom is None else [n for n in custom.notes if n not in outcome.notes])
        + list(result.notes),
        trace=mappers.trace_steps(outcome.trace),
        decision_path=mappers.decision_path_out(outcome.decision_path),
        detected_section=mappers.detected_section_out(None if custom is None else custom.detected),
    )


@router.get("/member-types", response_model=list[s.MemberTypeOut])
def member_types() -> list[s.MemberTypeOut]:
    """Table 8.3: the member types and their limit slenderness lambda_0 (B.2 member limits)."""
    return mappers.member_types_out()


@router.post("/summary", response_model=s.SummaryResponse, responses=ERRORS)
def summary(request: s.SummaryRequest) -> s.SummaryResponse:
    """B.1 to B.3: every load case whose inputs are complete, each CSM resistance under the name
    B.3(1) gives it, the B.6.4 criterion as B.3(2) allows, the scope checks of B.2 and the decision
    path of each case. A case with gaps is "waiting for inputs"; a refused case is "not
    applicable" with the reason; neither stops the others."""
    material = services.build_material(mappers.material_form(request.material))
    model = CSMBilinearModel(material)
    outcome = services.run_summary(model, mappers.summary_form(request))
    return s.SummaryResponse(
        material=mappers.material_out(material, request.material.designation),
        cases=[mappers.summary_case_out(case) for case in outcome.cases],
        scope=mappers.scope_report_out(outcome.scope, outcome.trace),
        notes=list(outcome.notes),
    )


@router.post("/section-properties", response_model=s.SectionPropertiesResponse, responses=ERRORS)
def section_properties(request: s.SectionPropertiesRequest) -> s.SectionPropertiesResponse:
    """A, centroid, I, W_el, W_pl, plastic axes and shear centre from the template dimensions.

    Reference values (geometry, not a rule of EN 1993-1-4): they enter no calculation unless the
    user copies one into an input field.
    """
    result = services.run_section_properties(mappers.section_geometry_form(request))
    return mappers.section_properties_out(result)


@router.post(
    "/section-properties/custom", response_model=s.SectionPropertiesResponse, responses=ERRORS
)
def custom_section_properties(request: s.CustomPropertiesRequest) -> s.SectionPropertiesResponse:
    """A, centroid, I, W_el, W_pl, plastic axes and principal axes of a section typed as nodes
    and links. Each link is a rectangle of its length and thickness (the thin-walled line model)."""
    nodes, links = mappers.custom_nodes_and_links(request)
    result = services.run_custom_properties(nodes, links)
    detected = services.run_custom_detection(nodes, links)
    return mappers.section_properties_out(result, detected)


@router.post("/section-comparison", response_model=s.ComparisonResponse, responses=ERRORS)
def section_comparison(request: s.ComparisonRequest) -> s.ComparisonResponse:
    """B.5 for the same section made thicker and thinner, to compare stocky with slender."""
    material = services.build_material(mappers.material_form(request.material))
    model = CSMBilinearModel(material)
    comparison = services.run_comparison(model, mappers.comparison_form(request))
    return s.ComparisonResponse(
        material=mappers.material_out(material, request.material.designation),
        family=mappers.family_key(comparison.family),
        values=mappers.model_values(model),
        switch=comparison.switch,
        upper=comparison.upper,
        cap=comparison.your_capacity.cap,
        points=[mappers.comparison_point_out(point) for point in comparison.points],
        references=[mappers.reference_out(ref) for ref in comparison.references],
        base_curve_figure=plotly_figures.comparison_base_curve_figure(comparison),
        stress_figure=plotly_figures.comparison_stress_figure(model, comparison),
        notes=[
            "Every thickness is multiplied by one factor; widths, diameter and k_σ stay as "
            "entered. Each point is a full B.5 calculation on the same B.4 material."
        ],
    )
