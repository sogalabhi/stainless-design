"""Loads the JSON tables into objects."""

import json
from collections.abc import Iterable
from dataclasses import dataclass
from functools import cache
from importlib.resources import files
from typing import Any

from stainless_csm.core.enums import CorrosionClass, StainlessFamily, StrengthClass
from stainless_csm.core.errors import InvalidMaterialError
from stainless_csm.material_models.csm_coefficients import CSMCoefficients
from stainless_csm.materials.grade import Grade


def _read_json(name: str) -> dict[str, Any]:
    text = files("stainless_csm.data").joinpath(name).read_text(encoding="utf-8")
    data: dict[str, Any] = json.loads(text)
    return data


def _grade_from_record(record: dict[str, Any]) -> Grade:
    strength = record.get("strength_class")
    corrosion = record.get("corrosion_class")
    return Grade(
        designation=record["designation"],
        family=StainlessFamily(record["family"]),
        fy=float(record["fy"]),
        fu=float(record["fu"]),
        strength_class=StrengthClass(strength) if strength else None,
        corrosion_class=CorrosionClass(corrosion) if corrosion else None,
        note=record.get("note"),
    )


class GradeRepository:
    """Table 5.1, looked up by designation such as "1.4307"."""

    def __init__(self, grades: Iterable[Grade]) -> None:
        self._grades = {grade.designation: grade for grade in grades}

    @classmethod
    def load_default(cls) -> "GradeRepository":
        return _default_grade_repository()

    def get(self, designation: str) -> Grade:
        try:
            return self._grades[designation]
        except KeyError:
            raise InvalidMaterialError(
                f"Unknown grade {designation!r}. Available: {', '.join(self.designations())}."
            ) from None

    def designations(self) -> list[str]:
        return sorted(self._grades)

    def __contains__(self, designation: object) -> bool:
        return designation in self._grades

    def __len__(self) -> int:
        return len(self._grades)


@cache
def _default_grade_repository() -> GradeRepository:
    records = _read_json("grades.json")["grades"]
    return GradeRepository(_grade_from_record(record) for record in records)


@cache
def _csm_coefficient_table() -> dict[StainlessFamily, CSMCoefficients]:
    raw = _read_json("csm_coefficients.json")
    return {family: CSMCoefficients(**raw[family.value]) for family in StainlessFamily}


def csm_coefficients_for(family: StainlessFamily) -> CSMCoefficients:
    """Table B.1 lookup."""
    return _csm_coefficient_table()[family]


@cache
def _strain_hardening_exponents() -> dict[StainlessFamily, float]:
    raw = _read_json("strain_hardening_exponent.json")
    return {family: float(raw[family.value]) for family in StainlessFamily}


def strain_hardening_exponent_for(family: StainlessFamily) -> float:
    """Table 9.1 lookup: the strain hardening exponent n."""
    return _strain_hardening_exponents()[family]


@dataclass(frozen=True, slots=True)
class ColdFormedParameters:
    """The numbers printed in Tables 5.3 and 5.4 of EN 1993-1-4:2025, 5.1.2.3."""

    enhancement_factor: float  # 0,85 in f_yc, f_yf and f_yCHS
    proof_strain_offset: float  # 0,002 in epsilon_p0,2
    flat_strain_thickness_divisor: float  # 900 in epsilon_f = t/900 + ...
    rhs_corner_extra_area_factor: float  # 4 in A_c = ... + 4 n_c t^2
    rhs_corners: int  # four 90 degree corners of a rectangular hollow section
    bend_radius_factor_if_unknown: float  # r may be taken as 2t if not known
    ultimate_strain_factor: dict[StainlessFamily, float]  # epsilon_u = k (1 - f_y/f_u)
    fua_constant: dict[StainlessFamily, float]  # Table 5.4: f_ua = f_ya / (c + s f_ya / E)
    fua_slope: dict[StainlessFamily, float]


@cache
def cold_formed_parameters() -> ColdFormedParameters:
    """Tables 5.3 and 5.4 (5.1.2.3): the parameters of the average strengths f_ya and f_ua."""
    raw = _read_json("cold_formed_strength.json")
    t53, t54 = raw["table_5_3"], raw["table_5_4"]
    return ColdFormedParameters(
        enhancement_factor=float(t53["enhancement_factor"]),
        proof_strain_offset=float(t53["proof_strain_offset"]),
        flat_strain_thickness_divisor=float(t53["flat_strain_thickness_divisor"]),
        rhs_corner_extra_area_factor=float(t53["rhs_corner_extra_area_factor"]),
        rhs_corners=int(t53["rhs_corners"]),
        bend_radius_factor_if_unknown=float(t53["bend_radius_factor_if_unknown"]),
        ultimate_strain_factor={
            family: float(t53["ultimate_strain_factor"][family.value]) for family in StainlessFamily
        },
        fua_constant={family: float(t54[family.value]["constant"]) for family in StainlessFamily},
        fua_slope={family: float(t54[family.value]["slope"]) for family in StainlessFamily},
    )


@dataclass(frozen=True, slots=True)
class BendingParameterRow:
    """One printed row of Table B.2, the CSM bending parameter α."""

    section_type: str  # a SectionType value
    section: str  # as printed: "Equal angle", "I-section", ...
    axis: str  # "major", "minor" or "any"
    aspect_ratio: str  # as printed: "Any", "h/b < 2", "-"
    ratio_min: float | None  # the row holds for ratio_min <= h/b < ratio_max (None = unbounded)
    ratio_max: float | None
    legs: str | None  # "equal" or "unequal" (angles only)
    alpha: float


@cache
def bending_parameter_rows() -> tuple[BendingParameterRow, ...]:
    """Table B.2, in the order it is printed."""
    records = _read_json("bending_parameters.json")["rows"]
    return tuple(BendingParameterRow(**record) for record in records)


@dataclass(frozen=True, slots=True)
class MemberLimitRow:
    """One printed row of Table 8.3: the limit slenderness λ̄0 below which buckling is ignored."""

    member_type: str  # machine key, e.g. "cold_formed_rhs"
    label: str  # as printed
    axis: str  # "major", "minor" or "any"
    lambda_0: dict[str, float]  # by StainlessFamily value


@cache
def member_limit_rows() -> tuple[MemberLimitRow, ...]:
    """Table 8.3 (λ̄0 only), in the order it is printed."""
    records = _read_json("member_slenderness.json")["rows"]
    return tuple(
        MemberLimitRow(
            member_type=r["member_type"],
            label=r["label"],
            axis=r["axis"],
            lambda_0={family.value: float(r[family.value]) for family in StainlessFamily},
        )
        for r in records
    )
