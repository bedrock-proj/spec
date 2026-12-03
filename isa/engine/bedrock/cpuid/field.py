from __future__ import annotations

from enum import StrEnum

from bedrock.bits.field import BitField
from bedrock.value_set import ValueRange


class CpuidFieldKind(StrEnum):
    """A predicate is one bit that permits a feature; a number encodes a value in its unit."""

    PREDICATE = "predicate"
    NUMBER = "number"


class CpuidField(BitField):
    """value is the value that this specification fixes for the field; the implementation does not choose it. range
    is the values a number field takes, when they are a range of numbers.
    """

    kind: CpuidFieldKind
    value: int | None = None
    range: ValueRange | None = None
