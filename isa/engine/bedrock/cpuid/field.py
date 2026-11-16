from __future__ import annotations

from enum import StrEnum

from bedrock.bit_field import BitField
from bedrock.ref import Ref
from bedrock.state_record import StateRecord


class CpuidFieldKind(StrEnum):
    """A predicate is one bit that permits a feature; a number encodes a value in its unit."""

    PREDICATE = "predicate"
    NUMBER = "number"


class CpuidField(BitField):
    """revision_of names the state record whose format revision a number field reports (U-140)."""

    kind: CpuidFieldKind
    revision_of: Ref[StateRecord] | None = None
