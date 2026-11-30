"""The material a calculation is run on. Immutable, so a trace can never go stale."""

import math
from dataclasses import dataclass

from stainless_csm.core.enums import StainlessFamily
from stainless_csm.core.errors import InvalidMaterialError
from stainless_csm.core.trace import CalcStep
from stainless_csm.materials.grade import Grade


@dataclass(frozen=True, slots=True)
class ColdFormedInfo:
    """What a material computed by 5.1.2.3 remembers about its basic values (for the report)."""

    product: str
    basic_fy: float
    basic_fu: float
    notes: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Material:
    """family, f_y, f_u and E, plus where those numbers came from (for the report)."""

    family: StainlessFamily
    fy: float
    fu: float
    elastic_modulus: float
    source: str = "user-defined"
    # the working of fy and fu where they were computed (5.1.2.3, f_ya and f_ua); shown at the head
    # of every trace that uses this material
    derivation: tuple[CalcStep, ...] = ()
    cold_formed: ColdFormedInfo | None = None  # set where fy and fu are f_ya, f_ua of 5.1.2.3

    def __post_init__(self) -> None:
        if not isinstance(self.family, StainlessFamily):
            raise InvalidMaterialError(
                f"family must be a StainlessFamily, got {self.family!r}. "
                f"Choose one of: {', '.join(f.value for f in StainlessFamily)}."
            )
        for name, value in (
            ("yield strength fy", self.fy),
            ("ultimate strength fu", self.fu),
            ("elastic modulus E", self.elastic_modulus),
        ):
            if not math.isfinite(value) or value <= 0:
                raise InvalidMaterialError(f"{name} must be a positive number, got {value!r}.")
        if self.fu <= self.fy:
            raise InvalidMaterialError(
                f"Ultimate strength fu ({self.fu:g}) must be greater than "
                f"yield strength fy ({self.fy:g})."
            )

    @classmethod
    def from_grade(cls, grade: Grade, elastic_modulus: float) -> "Material":
        return cls(
            family=grade.family,
            fy=grade.fy,
            fu=grade.fu,
            elastic_modulus=elastic_modulus,
            source=f"Table 5.1 – {grade.designation}",
        )

    @classmethod
    def custom(
        cls,
        family: StainlessFamily,
        fy: float,
        fu: float,
        elastic_modulus: float,
        source: str = "user-defined",
        derivation: tuple[CalcStep, ...] = (),
        cold_formed: ColdFormedInfo | None = None,
    ) -> "Material":
        """Typed-in values, e.g. source="user-enhanced (cold-formed)" for f_ya / f_ua."""
        return cls(family, fy, fu, elastic_modulus, source, derivation, cold_formed)
