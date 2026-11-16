from __future__ import annotations

from enum import StrEnum

from bedrock.bit_field import BitField


class CpuidFieldKind(StrEnum):
    """A predicate is one bit that permits a feature; a number encodes a value in its unit."""

    PREDICATE = "predicate"
    NUMBER = "number"


class CpuidField(BitField):
    kind: CpuidFieldKind
