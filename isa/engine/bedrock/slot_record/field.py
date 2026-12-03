from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, NonNegativeInt

from bedrock.bits.field import BitField
from bedrock.ref import Ref
from bedrock.register import Register
from bedrock.value_set import RelativeName


class ValueField(BitField):
    """Holds the value of a register; the field is as wide as the register."""

    kind: Literal["value"]
    state: Ref[Register]


class SlotSpan(BaseModel):
    """Slot units start..end of the same record, in record order."""

    model_config = ConfigDict(extra="forbid")

    start: RelativeName
    end: RelativeName


class PresenceField(BitField):
    """One bit per slot unit, from the least significant bit: set means the unit holds saved state, clear means the
    state is initial and the unit is not read. initial is the initial value of the register of each unit.
    """

    kind: Literal["presence"]
    slots: SlotSpan
    initial: NonNegativeInt


PackedField = ValueField | PresenceField
