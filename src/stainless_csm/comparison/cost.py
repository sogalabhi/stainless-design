"""Initial and life-cycle cost of mild steel and stainless steel members (comparison study).

Every number comes from ``stainless_csm/data/comparison_cost_inputs.json``, which cites
``docs/comparison/cost-data.md`` by source id (S1 ...). There are no price or rate defaults
in this module. Money is in INR; percentages in the JSON are percent, rates in this API are
fractions (0.10 is 10 %).

Initial cost of a length of member::

    material      = mass x price of the grade                      (INR/kg)
    fabrication   = mass x fab_erect_mild  (x fab_multiplier_stainless for stainless)
    protection    = paint:       blast + paint, area x paint_initial_m2
                    galvanised:  mass x galvanising_kg
                    none:        stainless only
    total         = material + fabrication + protection

Life-cycle cost = initial cost + present value of maintenance. Maintenance follows the ISSDA
Bridge Manual chapter 12 treatment (source S12):

* annual O&M, ``om_pct`` of the initial cost, escalating at ``esc_om``;
* inspection and repair, ``inspection_pct_*`` of the initial cost every ``inspection_interval_*``
  years (mild steel 5 % every 5 years, stainless 3 % every 10 years), escalating at ``esc_om``;
* repainting of mild steel (area x ``paint_repaint_m2``, first repaint and interval by
  environment), escalating at ``esc_painting``. Galvanised mild steel is first repainted when the
  zinc is spent (``galv_first_maintenance_*``) and then at the painted interval.

A cost of ``c0`` at year-0 prices, escalating at ``g`` and falling due in year t, has present
value ``c0 (1 + g)^(t - b) / (1 + r)^t`` where b is ``escalation_base_year`` (0 by default,
the natural reading of "year-0 prices"). Costs fall at the end of their year; year 0 holds the
initial cost only. The NPV of the structure is initial cost + sum of those present values, and
``npv_ratio`` is that NPV divided by the initial cost, as in the ISSDA manual.

Simplifications, all stated here and not hidden elsewhere:

* No residual or scrap value, no cost of user delay, no end-of-life disposal.
* Escalation rates are nominal and the discount rate is nominal (as in ISSDA); ``inflation`` is
  not added on top and is only used by ``real_discount_rate`` for reporting.
* ``inspection_pct_*`` and ``om_pct`` are applied to the whole initial cost of the member
  (material, fabrication, protection), as the ISSDA percentages apply to construction cost.
* The same repaint cost per m2 is used for the coastal 5-year cycle as for the first full repaint.
  The ISSDA coastal repaint (5,500 INR/t, two coats of aluminium paint) is much cheaper than a
  full system, so the coastal painted case is conservative against mild steel in this model.
* The stainless fabrication multiplier is one number for all stainless grades (an assumption, S9).
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from functools import cache
from importlib.resources import files
from typing import Any, Literal, NamedTuple

Level = Literal["low", "base", "high"]
Protection = Literal["paint", "galvanised", "none"]
Environment = Literal["inland", "coastal"]

_LEVEL_FIELD = {"low": "low", "base": "value", "high": "high"}
_ENVIRONMENTS = ("inland", "coastal")


@cache
def load_inputs() -> dict[str, Any]:
    """The cost inputs with their sources. Treat the result as read-only."""
    text = (
        files("stainless_csm.data")
        .joinpath("comparison_cost_inputs.json")
        .read_text(encoding="utf-8")
    )
    data: dict[str, Any] = json.loads(text)
    return data


@dataclass(frozen=True)
class Scenario:
    """A named price set. ``level`` selects low, base or high for every input of category
    ``price``; other inputs stay at their base value. ``overrides`` replaces single inputs by
    id, for sensitivity runs (for example a different repaint interval)."""

    name: str
    level: Level = "base"
    overrides: tuple[tuple[str, float], ...] = ()

    def resolve(self, input_id: str) -> float:
        """Value of an input under this scenario."""
        for key, value in self.overrides:
            if key == input_id:
                return value
        record = _record(input_id)
        field_name = _LEVEL_FIELD[self.level] if record["category"] == "price" else "value"
        return float(record[field_name])

    def with_overrides(self, **values: float) -> Scenario:
        """A copy of this scenario with extra overrides (keyword = input id)."""
        merged = dict(self.overrides)
        merged.update(values)
        return Scenario(self.name, self.level, tuple(sorted(merged.items())))


LOW = Scenario("low", "low")
BASE = Scenario("base", "base")
HIGH = Scenario("high", "high")
SCENARIOS: tuple[Scenario, ...] = (LOW, BASE, HIGH)


def _record(input_id: str) -> dict[str, Any]:
    record: dict[str, Any] = load_inputs()["inputs"][input_id]
    return record


def input_range(input_id: str) -> tuple[float, float, float]:
    """(low, base, high) of an input as stored in the JSON."""
    record = _record(input_id)
    return float(record["low"]), float(record["value"]), float(record["high"])


def discount_rates() -> tuple[float, float, float]:
    """The three discount rates of the study as fractions: 7.3 %, 10 %, 12 %."""
    low, base, high = input_range("discount_rate")
    return low / 100.0, base / 100.0, high / 100.0


def design_lives() -> tuple[int, int]:
    """The design lives of the study, years: 50 and 100."""
    low, _, high = input_range("design_life")
    return int(low), int(high)


def real_discount_rate(nominal: float, inflation: float) -> float:
    """Fisher conversion (1 + nominal) / (1 + inflation) - 1; both as fractions."""
    return (1.0 + nominal) / (1.0 + inflation) - 1.0


def _family(material_key: str) -> str:
    try:
        family: str = load_inputs()["materials"][material_key]["family"]
    except KeyError as exc:
        known = ", ".join(load_inputs()["materials"])
        raise ValueError(f"unknown material {material_key!r}; known: {known}") from exc
    return family


def _check_protection(material_key: str, protection: str) -> None:
    family = _family(material_key)
    if family == "stainless" and protection != "none":
        raise ValueError("stainless steel carries no protection system (protection='none')")
    if family == "mild" and protection not in ("paint", "galvanised"):
        raise ValueError("mild steel needs protection 'paint' or 'galvanised'")


def _check_environment(environment: str) -> None:
    if environment not in _ENVIRONMENTS:
        raise ValueError(f"environment must be one of {_ENVIRONMENTS}, got {environment!r}")


@dataclass(frozen=True)
class InitialCost:
    """Initial cost of ``length_m`` of member, INR, with the inputs that produced it."""

    material_key: str
    protection: str
    length_m: float
    mass_kg: float
    surface_area_m2: float
    material: float
    fabrication: float
    protection_cost: float
    total: float
    inputs_used: Mapping[str, float] = field(default_factory=dict)


def initial_cost(
    mass_per_m: float,
    surface_area_per_m: float,
    material_key: str,
    protection: Protection,
    scenario: Scenario,
    length_m: float = 1.0,
) -> InitialCost:
    """Initial cost of a member. ``mass_per_m`` in kg/m, ``surface_area_per_m`` in m2/m."""
    _check_protection(material_key, protection)
    if mass_per_m <= 0 or surface_area_per_m <= 0 or length_m <= 0:
        raise ValueError("mass, surface area and length must be positive")
    used: dict[str, float] = {}

    def pick(input_id: str) -> float:
        used[input_id] = scenario.resolve(input_id)
        return used[input_id]

    mass = mass_per_m * length_m
    area = surface_area_per_m * length_m
    price_id = load_inputs()["materials"][material_key]["price_id"]
    material = mass * pick(price_id)
    fabrication = mass * pick("fab_erect_mild")
    if _family(material_key) == "stainless":
        fabrication *= pick("fab_multiplier_stainless")
    if protection == "paint":
        protect = area * pick("paint_initial_m2")
    elif protection == "galvanised":
        protect = mass * pick("galvanising_kg")
    else:
        protect = 0.0
    return InitialCost(
        material_key=material_key,
        protection=protection,
        length_m=length_m,
        mass_kg=mass,
        surface_area_m2=area,
        material=material,
        fabrication=fabrication,
        protection_cost=protect,
        total=material + fabrication + protect,
        inputs_used=used,
    )


@dataclass(frozen=True)
class MaintenanceItem:
    """A recurring maintenance cost: ``base_cost`` at year-0 prices, first due in
    ``first_year`` and then every ``interval`` years, escalating at ``escalation`` per year."""

    label: str
    base_cost: float
    first_year: int
    interval: int
    escalation: float


def present_value_schedule(
    items: Sequence[MaintenanceItem],
    years: int,
    discount_rate: float,
    escalation_base_year: int = 0,
) -> dict[str, list[float]]:
    """Present value of each maintenance item by year (index 0 .. years, index 0 is zero).

    PV in year t = base_cost (1 + escalation)^(t - escalation_base_year) / (1 + discount_rate)^t.
    """
    if years < 1:
        raise ValueError("years must be at least 1")
    if discount_rate <= -1.0:
        raise ValueError("discount_rate must be above -1")
    schedule: dict[str, list[float]] = {}
    for item in items:
        if item.interval < 1 or item.first_year < 1:
            raise ValueError(f"{item.label}: first_year and interval must be at least 1")
        by_year = [0.0] * (years + 1)
        for t in range(item.first_year, years + 1, item.interval):
            cost = item.base_cost * (1.0 + item.escalation) ** (t - escalation_base_year)
            by_year[t] = cost / (1.0 + discount_rate) ** t
        schedule[item.label] = by_year
    return schedule


@dataclass(frozen=True)
class LifeCycle:
    """Life-cycle cost over ``years``: NPV of maintenance by year, cumulative curve, total."""

    years: int
    discount_rate: float
    initial_total: float
    maintenance_by_item: Mapping[str, list[float]]
    maintenance_pv_by_year: list[float]
    cumulative: list[float]
    maintenance_pv_total: float
    total: float
    npv_ratio: float
    inputs_used: Mapping[str, float] = field(default_factory=dict)


def life_cycle_from_items(
    initial_total: float,
    items: Sequence[MaintenanceItem],
    years: int,
    discount_rate: float,
    escalation_base_year: int = 0,
    inputs_used: Mapping[str, float] | None = None,
) -> LifeCycle:
    """Life-cycle cost from an explicit list of maintenance items."""
    if initial_total <= 0:
        raise ValueError("initial_total must be positive")
    by_item = present_value_schedule(items, years, discount_rate, escalation_base_year)
    per_year = [sum(values[t] for values in by_item.values()) for t in range(years + 1)]
    cumulative: list[float] = []
    running = initial_total
    for t in range(years + 1):
        running += per_year[t]
        cumulative.append(running)
    total = cumulative[-1]
    return LifeCycle(
        years=years,
        discount_rate=discount_rate,
        initial_total=initial_total,
        maintenance_by_item=by_item,
        maintenance_pv_by_year=per_year,
        cumulative=cumulative,
        maintenance_pv_total=total - initial_total,
        total=total,
        npv_ratio=total / initial_total,
        inputs_used=dict(inputs_used or {}),
    )


def maintenance_items(
    initial: InitialCost,
    environment: Environment,
    scenario: Scenario,
) -> tuple[list[MaintenanceItem], dict[str, float]]:
    """The maintenance items of a member and the input ids used, per the module docstring."""
    _check_environment(environment)
    used: dict[str, float] = {}

    def pick(input_id: str) -> float:
        used[input_id] = scenario.resolve(input_id)
        return used[input_id]

    stainless = _family(initial.material_key) == "stainless"
    esc_om = pick("esc_om") / 100.0
    items = [MaintenanceItem("annual O&M", pick("om_pct") / 100.0 * initial.total, 1, 1, esc_om)]
    kind = "stainless" if stainless else "mild"
    items.append(
        MaintenanceItem(
            "inspection and repair",
            pick(f"inspection_pct_{kind}") / 100.0 * initial.total,
            round(pick(f"inspection_interval_{kind}")),
            round(pick(f"inspection_interval_{kind}")),
            esc_om,
        )
    )
    if not stainless:
        if initial.protection == "galvanised":
            first = round(pick(f"galv_first_maintenance_{environment}"))
        else:
            first = round(pick(f"repaint_first_year_{environment}"))
        items.append(
            MaintenanceItem(
                "repaint",
                initial.surface_area_m2 * pick("paint_repaint_m2"),
                first,
                round(pick(f"repaint_interval_{environment}")),
                pick("esc_painting") / 100.0,
            )
        )
    return items, used


def life_cycle(
    initial_breakdown: InitialCost,
    material_key: str,
    environment: Environment,
    protection: Protection,
    scenario: Scenario,
    years: int,
    discount_rate: float,
    escalation_base_year: int = 0,
) -> LifeCycle:
    """Life-cycle cost of a member. ``discount_rate`` is a fraction (0.10)."""
    if initial_breakdown.material_key != material_key or initial_breakdown.protection != protection:
        raise ValueError("initial_breakdown was computed for another material or protection")
    items, used = maintenance_items(initial_breakdown, environment, scenario)
    return life_cycle_from_items(
        initial_breakdown.total,
        items,
        years,
        discount_rate,
        escalation_base_year,
        {**initial_breakdown.inputs_used, **used},
    )


def break_even_year(curve_a: Sequence[float], curve_b: Sequence[float]) -> int | None:
    """First year in which curve b is at or below curve a, else None. Curves are cumulative cost
    by year (index 0 is the initial cost); the shorter curve sets the range."""
    for year, (a, b) in enumerate(zip(curve_a, curve_b, strict=False)):
        if b <= a:
            return year
    return None


class DesignCase(NamedTuple):
    """One design to cost: a plain tuple in this order also works."""

    label: str
    material_key: str
    mass_per_m: float
    surface_area_per_m: float
    protection: Protection
    environment: Environment


@dataclass(frozen=True)
class MatrixRow:
    """Costs of one design under one scenario, discount rate and life."""

    design: DesignCase
    scenario: str
    discount_rate: float
    years: int
    initial: InitialCost
    life_cycle: LifeCycle


@dataclass(frozen=True)
class BreakEvenRow:
    """Break-even of a stainless design against a mild steel design under one combination."""

    mild_label: str
    stainless_label: str
    scenario: str
    discount_rate: float
    years: int
    year: int | None


@dataclass(frozen=True)
class Matrix:
    rows: list[MatrixRow]
    break_even: list[BreakEvenRow]

    def row(self, label: str, scenario: str, discount_rate: float, years: int) -> MatrixRow:
        for candidate in self.rows:
            if (
                candidate.design.label == label
                and candidate.scenario == scenario
                and abs(candidate.discount_rate - discount_rate) < 1e-12
                and candidate.years == years
            ):
                return candidate
        raise KeyError((label, scenario, discount_rate, years))


def run_matrix(
    designs: Sequence[DesignCase | tuple[str, str, float, float, Protection, Environment]],
    pairs: Sequence[tuple[str, str]] = (),
    scenarios: Sequence[Scenario] = SCENARIOS,
    rates: Sequence[float] | None = None,
    lives: Sequence[int] | None = None,
    length_m: float = 1.0,
    escalation_base_year: int = 0,
) -> Matrix:
    """Cost every design under every price set x discount rate x design life.

    ``pairs`` are (mild label, stainless label); each gets a break-even year per combination.
    ``rates`` default to the three discount rates of the JSON, ``lives`` to its 50 and 100 years.
    """
    cases = [DesignCase(*d) for d in designs]
    labels = [c.label for c in cases]
    if len(set(labels)) != len(labels):
        raise ValueError("design labels must be unique")
    for mild_label, stainless_label in pairs:
        if mild_label not in labels or stainless_label not in labels:
            raise ValueError(f"pair ({mild_label}, {stainless_label}) names an unknown design")
    use_rates = tuple(rates) if rates is not None else discount_rates()
    use_lives = tuple(lives) if lives is not None else design_lives()
    rows: list[MatrixRow] = []
    breaks: list[BreakEvenRow] = []
    for scenario in scenarios:
        initials = {
            c.label: initial_cost(
                c.mass_per_m,
                c.surface_area_per_m,
                c.material_key,
                c.protection,
                scenario,
                length_m,
            )
            for c in cases
        }
        for rate in use_rates:
            for years in use_lives:
                found: dict[str, MatrixRow] = {}
                for c in cases:
                    lcc = life_cycle(
                        initials[c.label],
                        c.material_key,
                        c.environment,
                        c.protection,
                        scenario,
                        years,
                        rate,
                        escalation_base_year,
                    )
                    row = MatrixRow(c, scenario.name, rate, years, initials[c.label], lcc)
                    rows.append(row)
                    found[c.label] = row
                for mild_label, stainless_label in pairs:
                    year = break_even_year(
                        found[mild_label].life_cycle.cumulative,
                        found[stainless_label].life_cycle.cumulative,
                    )
                    breaks.append(
                        BreakEvenRow(mild_label, stainless_label, scenario.name, rate, years, year)
                    )
    return Matrix(rows, breaks)
