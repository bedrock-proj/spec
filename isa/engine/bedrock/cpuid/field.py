from __future__ import annotations

from enum import StrEnum

from bedrock.bit_field import BitField


class CpuidFieldKind(StrEnum):
    """A predicate is one bit that permits a feature; a number encodes a value in its unit."""

    PREDICATE = "predicate"
    NUMBER = "number"


class CpuidField(BitField):
    """parameter names the implementation parameter of the Sail model that gives the field's value (U-012); the Sail
    beside the declaration that uses it declares it as a register of a range type. value is the value that this
    specification fixes for the field; the implementation does not choose it.
    """

    kind: CpuidFieldKind
    parameter: str | None = None
    value: int | None = None
