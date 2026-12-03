from __future__ import annotations

from enum import StrEnum

from bedrock.bits.field import BitField


class CpuidFieldKind(StrEnum):
    """A predicate is one bit that permits a feature; a number encodes a value in its unit."""

    PREDICATE = "predicate"
    NUMBER = "number"


class CpuidField(BitField):
    """value is the value that this specification fixes for the field; the implementation does not choose it."""

    kind: CpuidFieldKind
    value: int | None = None
