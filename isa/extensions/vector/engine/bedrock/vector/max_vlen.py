"""VECTOR `MAX_VLEN` parameter declaration deriving supported vector lengths in bits (D5, Q9)."""

from __future__ import annotations

from bedrock.cpuid.field.number import NumberField
from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.kind import Kind
from bedrock.declaration.reference import Ref
from bedrock.declaration.specification import Spec
from bedrock.size import Size


class MaxVlen(Entity):
    """Maximum vector length bound (`max_vlen.yaml`), computed from `field` exponent and `unit`."""

    field: Ref[NumberField]
    unit: Ref[Size]

    def values(self, _spec: Spec | None = None) -> tuple[int, ...]:
        """Return all valid architectural `MAX_VLEN` bit widths from the CPUID parameter range."""
        unit_bits = self.unit.target.bits
        num_range = self.field.target.range
        if num_range is None:
            raise LoadError(f"{self.path}: CPUID parameter {self.field.path} must declare a range")
        resolved = num_range.resolve((1 << self.field.target.bits.width) - 1)
        return tuple(unit_bits * (1 << exp) for exp in resolved.expand())


MAX_VLEN: Kind[MaxVlen] = Kind(model=MaxVlen, file="max_vlen.yaml")
