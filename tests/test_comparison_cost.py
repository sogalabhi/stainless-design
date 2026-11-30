"""Cost model of the comparison study: arithmetic, monotonicity, inputs and ISSDA example.

The inputs are in ``comparison_cost_inputs.json``; the expected values below are typed from
``docs/comparison/cost-data.md`` (the "Suggested base case" table and sections 1-6), not read back
from the JSON.
"""

import pytest

from stainless_csm.comparison.cost import (
    BASE,
    HIGH,
    LOW,
    DesignCase,
    MaintenanceItem,
    Scenario,
    break_even_year,
    design_lives,
    discount_rates,
    initial_cost,
    life_cycle,
    life_cycle_from_items,
    load_inputs,
    present_value_schedule,
    real_discount_rate,
    run_matrix,
)

# ---------------------------------------------------------------------------------------------
# Inputs against cost-data.md


# (input id, low, base, high) copied from the "Suggested base case" table and sections 1-6.
BASE_CASE_TABLE = [
    ("price_mild_e250", 48, 67, 77),
    ("price_1_4301", 195, 230, 260),
    ("price_1_4404", 295, 445, 445),
    ("price_1_4162", 370, 450, 550),
    ("price_1_4462", 320, 480, 700),
    ("fab_multiplier_stainless", 1.3, 1.5, 2.0),
    ("galvanising_kg", 18, 25, 35),
    ("paint_initial_m2", 500, 720, 1000),
    ("fab_erect_mild", 18, 22, 25),
    ("fab_erect_mild_all_in_reference", 85, 100, 110),
    ("repaint_first_year_coastal", 8, 15, 25),
    ("repaint_interval_coastal", 5, 5, 5),
    ("discount_rate", 7.3, 10, 12),
    ("inflation", 4, 5, 6),
    ("esc_om", 3, 3, 3),
    ("esc_painting", 8, 8, 8),
    ("design_life", 50, 50, 100),
    ("inspection_pct_mild", 5, 5, 5),
    ("inspection_interval_mild", 5, 5, 5),
    ("inspection_pct_stainless", 3, 3, 3),
    ("inspection_interval_stainless", 10, 10, 10),
    ("om_pct", 1, 1, 1),
]


@pytest.mark.parametrize(("input_id", "low", "base", "high"), BASE_CASE_TABLE)
def test_json_matches_cost_data_base_case(
    input_id: str, low: float, base: float, high: float
) -> None:
    record = load_inputs()["inputs"][input_id]
    assert record["low"] == pytest.approx(low)
    assert record["value"] == pytest.approx(base)
    assert record["high"] == pytest.approx(high)


def test_every_input_has_its_fields_and_a_listed_source() -> None:
    data = load_inputs()
    for input_id, record in data["inputs"].items():
        for key in ("value", "low", "high", "unit", "source_id", "source_note", "kind", "category"):
            assert key in record, (input_id, key)
        assert record["source_id"] in data["sources"], input_id
        assert record["kind"] in ("sourced", "derived", "assumption", "reference"), input_id
        assert record["low"] <= record["value"] <= record["high"], input_id
        assert len(record["source_note"]) > 20, input_id
    for sid, source in data["sources"].items():
        assert sid.startswith("S")
        for key in ("title", "publisher", "date", "url"):
            assert source[key], (sid, key)


def test_assumptions_are_flagged() -> None:
    inputs = load_inputs()["inputs"]
    assert inputs["fab_multiplier_stainless"]["kind"] == "assumption"
    assert inputs["repaint_first_year_inland"]["kind"] == "assumption"
    assert inputs["price_1_4301"]["kind"] == "assumption"


def test_materials_point_at_price_inputs() -> None:
    data = load_inputs()
    assert set(data["materials"]) == {"mild_e250", "1.4301", "1.4404", "1.4162", "1.4462"}
    for material in data["materials"].values():
        assert material["price_id"] in data["inputs"]


def test_study_discount_rates_and_lives() -> None:
    assert discount_rates() == pytest.approx((0.073, 0.10, 0.12))
    assert design_lives() == (50, 100)


# ---------------------------------------------------------------------------------------------
# Initial cost, hand numbers (50 kg/m, 0.8 m2/m)


def test_initial_cost_mild_painted_base() -> None:
    # material 50 x 67 = 3350; fabrication 50 x 22 = 1100; paint 0.8 x 720 = 576.
    cost = initial_cost(50, 0.8, "mild_e250", "paint", BASE)
    assert cost.material == pytest.approx(3350)
    assert cost.fabrication == pytest.approx(1100)
    assert cost.protection_cost == pytest.approx(576)
    assert cost.total == pytest.approx(5026)
    assert set(cost.inputs_used) == {
        "price_mild_e250",
        "fab_erect_mild",
        "paint_initial_m2",
    }


def test_initial_cost_mild_galvanised_base() -> None:
    # galvanising 50 x 25 = 1250 instead of paint.
    cost = initial_cost(50, 0.8, "mild_e250", "galvanised", BASE)
    assert cost.protection_cost == pytest.approx(1250)
    assert cost.total == pytest.approx(3350 + 1100 + 1250)


def test_initial_cost_stainless_base_and_length() -> None:
    # 30 kg/m 1.4301: material 30 x 230 = 6900; fabrication 30 x 22 x 1.5 = 990; no protection.
    cost = initial_cost(30, 0.8, "1.4301", "none", BASE, length_m=10.0)
    assert cost.material == pytest.approx(69000)
    assert cost.fabrication == pytest.approx(9900)
    assert cost.protection_cost == 0.0
    assert cost.total == pytest.approx(78900)
    assert cost.mass_kg == pytest.approx(300)
    assert cost.surface_area_m2 == pytest.approx(8.0)
    assert "fab_multiplier_stainless" in cost.inputs_used


def test_initial_cost_low_and_high_price_sets() -> None:
    low = initial_cost(50, 0.8, "mild_e250", "paint", LOW)
    high = initial_cost(50, 0.8, "mild_e250", "paint", HIGH)
    assert low.total == pytest.approx(50 * 48 + 50 * 18 + 0.8 * 500)  # 3700
    assert high.total == pytest.approx(50 * 77 + 50 * 25 + 0.8 * 1000)  # 5900
    low_ss = initial_cost(30, 0.8, "1.4404", "none", LOW)
    assert low_ss.total == pytest.approx(30 * 295 + 30 * 18 * 1.3)


def test_scenario_override_wins() -> None:
    scenario = BASE.with_overrides(price_mild_e250=60.0)
    assert initial_cost(10, 0.5, "mild_e250", "paint", scenario).material == pytest.approx(600)


def test_protection_rules() -> None:
    with pytest.raises(ValueError):
        initial_cost(30, 0.8, "1.4301", "paint", BASE)
    with pytest.raises(ValueError):
        initial_cost(30, 0.8, "mild_e250", "none", BASE)
    with pytest.raises(ValueError):
        initial_cost(30, 0.8, "1.4999", "none", BASE)


# ---------------------------------------------------------------------------------------------
# Discounting arithmetic


def test_single_cost_discounted_by_hand() -> None:
    item = MaintenanceItem("x", 100.0, 2, 100, 0.0)
    pv = present_value_schedule([item], 5, 0.10)["x"]
    assert pv[2] == pytest.approx(100 / 1.21)  # 82.6446
    assert sum(pv) == pytest.approx(82.644628)


def test_escalation_by_hand() -> None:
    item = MaintenanceItem("x", 100.0, 2, 100, 0.08)
    assert present_value_schedule([item], 5, 0.10)["x"][2] == pytest.approx(100 * 1.08**2 / 1.21)
    # 96.3967; with escalation counted from year 1 the year-2 cost is 100 x 1.08.
    shifted = present_value_schedule([item], 5, 0.10, escalation_base_year=1)["x"][2]
    assert shifted == pytest.approx(100 * 1.08 / 1.21)


def test_annual_series_matches_annuity_formula() -> None:
    item = MaintenanceItem("annual", 1.0, 1, 1, 0.0)
    pv = sum(present_value_schedule([item], 50, 0.10)["annual"])
    assert pv == pytest.approx((1 - 1.1**-50) / 0.10)  # 9.91481


def test_escalating_series_matches_geometric_sum() -> None:
    item = MaintenanceItem("annual", 1.0, 1, 1, 0.03)
    q = 1.03 / 1.10
    expected = q * (1 - q**50) / (1 - q)
    assert sum(present_value_schedule([item], 50, 0.10)["annual"]) == pytest.approx(expected)


def test_interval_dates() -> None:
    item = MaintenanceItem("repaint", 10.0, 15, 5, 0.0)
    pv = present_value_schedule([item], 30, 0.0)["repaint"]
    assert [t for t, v in enumerate(pv) if v] == [15, 20, 25, 30]
    assert sum(pv) == pytest.approx(40.0)


def test_real_discount_rate() -> None:
    assert real_discount_rate(0.10, 0.05) == pytest.approx(1.10 / 1.05 - 1)  # 4.762 %


def test_life_cycle_curve_structure() -> None:
    cost = initial_cost(50, 0.8, "mild_e250", "paint", BASE)
    lcc = life_cycle(cost, "mild_e250", "inland", "paint", BASE, 50, 0.10)
    assert len(lcc.cumulative) == 51 and len(lcc.maintenance_pv_by_year) == 51
    assert lcc.cumulative[0] == pytest.approx(cost.total)
    assert lcc.maintenance_pv_by_year[0] == 0.0
    assert lcc.total == pytest.approx(cost.total + sum(lcc.maintenance_pv_by_year))
    assert lcc.total == pytest.approx(lcc.cumulative[-1])
    assert all(b >= a for a, b in zip(lcc.cumulative, lcc.cumulative[1:], strict=False))
    assert lcc.npv_ratio == pytest.approx(lcc.total / cost.total)
    # Annual O&M is 1 % of initial, escalating 3 %, at 10 %: geometric sum by hand.
    q = 1.03 / 1.10
    om = 0.01 * cost.total * q * (1 - q**50) / (1 - q)
    assert sum(lcc.maintenance_by_item["annual O&M"]) == pytest.approx(om)
    # Inland painted: first repaint at year 18, then every 18 years, 8 % escalation.
    repaint = lcc.maintenance_by_item["repaint"]
    assert [t for t, v in enumerate(repaint) if v] == [18, 36]
    assert repaint[18] == pytest.approx(0.8 * 720 * 1.08**18 / 1.10**18)


def test_life_cycle_wrong_breakdown_rejected() -> None:
    cost = initial_cost(50, 0.8, "mild_e250", "paint", BASE)
    with pytest.raises(ValueError):
        life_cycle(cost, "mild_e250", "inland", "galvanised", BASE, 50, 0.10)
    with pytest.raises(ValueError):
        life_cycle(cost, "mild_e250", "marine", "paint", BASE, 50, 0.10)


# ---------------------------------------------------------------------------------------------
# Monotonicity and ordering


def _lcc(
    material: str,
    protection: str,
    environment: str,
    years: int,
    rate: float,
    mass: float = 50.0,
):
    cost = initial_cost(mass, 0.8, material, protection, BASE)  # type: ignore[arg-type]
    return life_cycle(cost, material, environment, protection, BASE, years, rate)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("material", "protection", "environment"),
    [
        ("mild_e250", "paint", "inland"),
        ("mild_e250", "paint", "coastal"),
        ("mild_e250", "galvanised", "coastal"),
        ("1.4301", "none", "inland"),
    ],
)
def test_higher_discount_rate_lowers_maintenance_npv(
    material: str, protection: str, environment: str
) -> None:
    pvs = [
        _lcc(material, protection, environment, 50, r).maintenance_pv_total
        for r in (0.073, 0.10, 0.12)
    ]
    assert pvs[0] > pvs[1] > pvs[2] > 0


@pytest.mark.parametrize(
    ("material", "protection", "environment"),
    [
        ("mild_e250", "paint", "inland"),
        ("mild_e250", "paint", "coastal"),
        ("1.4404", "none", "coastal"),
    ],
)
def test_longer_life_raises_maintenance_npv(
    material: str, protection: str, environment: str
) -> None:
    short = _lcc(material, protection, environment, 50, 0.10).maintenance_pv_total
    long = _lcc(material, protection, environment, 100, 0.10).maintenance_pv_total
    assert long > short


def test_galvanised_against_painted_ordering() -> None:
    inland_p = _lcc("mild_e250", "paint", "inland", 50, 0.10)
    inland_g = _lcc("mild_e250", "galvanised", "inland", 50, 0.10)
    # Galvanising costs more up front (25 x 50 = 1250 against 0.8 x 720 = 576) ...
    assert inland_g.initial_total > inland_p.initial_total
    # ... and inland postpones the first repaint to year 40 (against 18), so it has less
    # maintenance to pay for.
    assert inland_g.maintenance_pv_total < inland_p.maintenance_pv_total
    # Coastal: the zinc is spent at year 15, the same year as the first repaint of the paint
    # system, so galvanising has no maintenance advantage; inspection (a percentage of a
    # larger initial cost) makes its maintenance dearer.
    coast_p = _lcc("mild_e250", "paint", "coastal", 50, 0.10)
    coast_g = _lcc("mild_e250", "galvanised", "coastal", 50, 0.10)
    assert coast_g.initial_total > coast_p.initial_total
    assert coast_g.maintenance_pv_total > coast_p.maintenance_pv_total
    assert coast_g.total > coast_p.total
    # Coastal galvanised delayed to year 40 (override) restores the ordering of maintenance.
    late = BASE.with_overrides(galv_first_maintenance_coastal=40.0)
    cost = initial_cost(50, 0.8, "mild_e250", "galvanised", late)
    delayed = life_cycle(cost, "mild_e250", "coastal", "galvanised", late, 50, 0.10)
    assert delayed.maintenance_pv_total < coast_g.maintenance_pv_total


def test_coastal_painted_costs_more_than_inland_painted() -> None:
    inland = _lcc("mild_e250", "paint", "inland", 50, 0.10)
    coastal = _lcc("mild_e250", "paint", "coastal", 50, 0.10)
    assert coastal.maintenance_pv_total > inland.maintenance_pv_total


def test_stainless_has_no_repaint_and_less_inspection() -> None:
    ss = _lcc("1.4301", "none", "coastal", 50, 0.10, mass=30)
    assert set(ss.maintenance_by_item) == {"annual O&M", "inspection and repair"}
    inspection = ss.maintenance_by_item["inspection and repair"]
    assert [t for t, v in enumerate(inspection) if v] == [10, 20, 30, 40, 50]


# ---------------------------------------------------------------------------------------------
# Break-even


def test_break_even_first_year_b_at_or_below_a() -> None:
    a = [10.0, 11.0, 12.0, 13.0, 14.0]
    b = [15.0, 14.0, 12.5, 12.0, 11.0]
    assert break_even_year(a, b) == 3


def test_break_even_equal_counts_and_year_zero() -> None:
    assert break_even_year([5.0, 6.0], [5.0, 9.0]) == 0
    assert break_even_year([5.0, 6.0, 7.0], [6.0, 6.0, 9.0]) == 1


def test_break_even_none_when_never() -> None:
    assert break_even_year([1.0, 2.0, 3.0], [2.0, 3.0, 4.0]) is None


def test_break_even_uses_the_shorter_curve() -> None:
    assert break_even_year([1.0, 2.0], [2.0, 3.0, 0.0]) is None


def test_break_even_from_life_cycle_items() -> None:
    mild = life_cycle_from_items(100.0, [MaintenanceItem("m", 10.0, 1, 1, 0.0)], 20, 0.0)
    ss = life_cycle_from_items(150.0, [MaintenanceItem("m", 5.0, 1, 1, 0.0)], 20, 0.0)
    # cumulative: mild 100 + 10 t, stainless 150 + 5 t; equal at t = 10.
    assert break_even_year(mild.cumulative, ss.cumulative) == 10


# ---------------------------------------------------------------------------------------------
# run_matrix


def _designs() -> list[DesignCase]:
    return [
        DesignCase("mild inland", "mild_e250", 50.0, 0.8, "paint", "inland"),
        DesignCase("mild coastal", "mild_e250", 50.0, 0.8, "paint", "coastal"),
        DesignCase("ss inland", "1.4301", 30.0, 0.8, "none", "inland"),
        DesignCase("ss coastal", "1.4404", 30.0, 0.8, "none", "coastal"),
    ]


def test_run_matrix_covers_all_combinations() -> None:
    result = run_matrix(
        _designs(), pairs=[("mild inland", "ss inland"), ("mild coastal", "ss coastal")]
    )
    # 3 price sets x 3 rates x 2 lives x 4 designs; 2 pairs per combination.
    assert len(result.rows) == 3 * 3 * 2 * 4
    assert len(result.break_even) == 3 * 3 * 2 * 2
    row = result.row("mild inland", "base", 0.10, 50)
    assert row.initial.total == pytest.approx(5026)
    assert row.life_cycle.years == 50
    assert len(row.life_cycle.cumulative) == 51


def test_run_matrix_accepts_plain_tuples_and_filters() -> None:
    result = run_matrix(
        [("a", "mild_e250", 50.0, 0.8, "paint", "inland")],
        scenarios=[Scenario("base", "base")],
        rates=[0.10],
        lives=[50],
    )
    assert len(result.rows) == 1


def test_run_matrix_break_even_matches_curves() -> None:
    result = run_matrix(
        _designs(), pairs=[("mild coastal", "ss coastal")], scenarios=[BASE], rates=[0.10]
    )
    for entry in result.break_even:
        mild = result.row("mild coastal", "base", 0.10, entry.years).life_cycle.cumulative
        ss = result.row("ss coastal", "base", 0.10, entry.years).life_cycle.cumulative
        assert entry.year == break_even_year(mild, ss)


def test_run_matrix_rejects_bad_input() -> None:
    with pytest.raises(ValueError):
        run_matrix(_designs(), pairs=[("mild inland", "nope")])
    with pytest.raises(ValueError):
        run_matrix([_designs()[0], _designs()[0]])


def test_cheaper_discount_rate_favours_the_lower_maintenance_option() -> None:
    # Stainless pays maintenance less often, so its NPV ratio falls less than mild steel's as
    # the discount rate rises: the ratio gap is widest at the lowest rate.
    gaps = []
    for rate in (0.073, 0.12):
        mild = _lcc("mild_e250", "paint", "coastal", 50, rate)
        ss = _lcc("1.4404", "none", "coastal", 50, rate, mass=30)
        gaps.append(mild.npv_ratio - ss.npv_ratio)
    assert gaps[0] > gaps[1] > 0


# ---------------------------------------------------------------------------------------------
# ISSDA Bridge Manual chapter 12 example (source S12), 30 m two-lane composite bridge
#
# What cost-data.md records: initial cost 174 lakh (IRS 350 CR stainless, 59 t) and 180 lakh
# (E350 carbon steel, coastal, painted, 71 t); NPV/initial 1.16 and 1.34 at 50 years and 1.17 and
# 1.40 at 100 years; discount 10 %; annual O&M 1 % of construction cost escalating 3 %;
# inspection 5 % every 5 years (carbon) and 3 % every 10 years (stainless) escalating 3 %;
# repaint 5,500 INR/t at year-0 prices, first at year 15 then every 5 years, escalating 8 %.
# What it does not record, and so is chosen here: the year from which escalation counts
# (year-0 prices, escalation_base_year 0), whether costs fall at the start or end of the year
# (end), whether inspection starts at year 5 / 10 (yes), and whether the percentages apply to the
# whole initial cost (yes, 174 and 180 lakh). The ratios are quoted to two decimals.
#
# Result of the reproduction: the model gives 1.363, 1.173 (50 years) and 1.427, 1.179 (100
# years), which differ from the published ratios by 0.023, 0.013, 0.027 and 0.009. The tolerance
# of 0.03 on the ratio (about 2 % of its value) covers the unrecorded timing conventions: with
# escalation counted from year 1 instead of year 0 the same inputs give 1.348, 1.168, 1.408
# and 1.174, within 0.01. The reproduction is therefore of structure and size, not exact.

ISSDA_TOLERANCE = 0.03


def _issda(key: str) -> float:
    return float(load_inputs()["inputs"][key]["value"])


def _issda_items(initial_lakh: float, mass_t: float, carbon: bool) -> list[MaintenanceItem]:
    items = [
        MaintenanceItem("O&M", 0.01 * initial_lakh, 1, 1, 0.03),
        MaintenanceItem(
            "inspection",
            (0.05 if carbon else 0.03) * initial_lakh,
            5 if carbon else 10,
            5 if carbon else 10,
            0.03,
        ),
    ]
    if carbon:
        repaint_lakh = _issda("issda_repaint_per_t") * mass_t / 1e5
        items.append(MaintenanceItem("repaint", repaint_lakh, 15, 5, 0.08))
    return items


def _issda_ratio(carbon: bool, years: int, base_year: int = 0) -> float:
    initial = _issda("issda_initial_carbon" if carbon else "issda_initial_stainless")
    mass = _issda("issda_mass_carbon" if carbon else "issda_mass_stainless")
    return life_cycle_from_items(
        initial, _issda_items(initial, mass, carbon), years, 0.10, base_year
    ).npv_ratio


@pytest.mark.parametrize(
    ("carbon", "years", "published_key"),
    [
        (False, 50, "issda_ratio_stainless_50"),
        (True, 50, "issda_ratio_carbon_50"),
        (False, 100, "issda_ratio_stainless_100"),
        (True, 100, "issda_ratio_carbon_100"),
    ],
)
def test_issda_ratios_within_tolerance(carbon: bool, years: int, published_key: str) -> None:
    assert _issda_ratio(carbon, years) == pytest.approx(_issda(published_key), abs=ISSDA_TOLERANCE)


def test_issda_ratios_closer_with_escalation_from_year_one() -> None:
    for carbon, years, key in [
        (False, 50, "issda_ratio_stainless_50"),
        (True, 50, "issda_ratio_carbon_50"),
        (False, 100, "issda_ratio_stainless_100"),
        (True, 100, "issda_ratio_carbon_100"),
    ]:
        assert _issda_ratio(carbon, years, base_year=1) == pytest.approx(_issda(key), abs=0.01)


def test_issda_structure_of_the_stainless_calculation() -> None:
    # Hand numbers (lakh): O&M 1.74 escalating 3 % at 10 % over 50 years is 1.74 x 14.1475 =
    # 24.65; inspection 5.22 at years 10 .. 50 gives 5.40; NPV = 174 + 24.65 + 5.40 = 204.05,
    # ratio 1.1727.
    q = 1.03 / 1.10
    om = 1.74 * q * (1 - q**50) / (1 - q)
    insp = sum(5.22 * 1.03**t / 1.10**t for t in (10, 20, 30, 40, 50))
    assert om == pytest.approx(24.647, abs=0.001)
    assert insp == pytest.approx(5.403, abs=0.001)
    lcc = life_cycle_from_items(174.0, _issda_items(174.0, 59.0, False), 50, 0.10)
    assert lcc.total == pytest.approx(174 + om + insp)
    assert lcc.total == pytest.approx(204.05, abs=0.01)


def test_issda_carbon_repaint_dates_and_size() -> None:
    lcc = life_cycle_from_items(180.0, _issda_items(180.0, 71.0, True), 50, 0.10)
    dates = [t for t, v in enumerate(lcc.maintenance_by_item["repaint"]) if v]
    assert dates == [15, 20, 25, 30, 35, 40, 45, 50]
    # 5,500 INR/t x 71 t = 3.905 lakh at year-0 prices; at year 15 it is 3.905 x 1.08^15 = 12.39.
    assert pytest.approx(12.387, abs=0.001) == 3.905 * 1.08**15
    assert lcc.maintenance_by_item["repaint"][15] == pytest.approx(3.905 * 1.08**15 / 1.1**15)


def test_issda_ordering_matches_the_manual() -> None:
    # Carbon steel is costlier over the life than stainless, and the gap widens from 50 to 100
    # years (1.34 against 1.16, then 1.40 against 1.17 in the manual).
    gap_50 = _issda_ratio(True, 50) - _issda_ratio(False, 50)
    gap_100 = _issda_ratio(True, 100) - _issda_ratio(False, 100)
    assert gap_50 > 0.15
    assert gap_100 > gap_50
