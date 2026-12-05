"""Packed slot bit field tracking saved vs initial-value state for a slot span (D5)."""

from __future__ import annotations

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, model_validator
from pydantic import Field as PydanticField

from bedrock.declaration.path import is_identifier
from bedrock.record.field import RecordField


class SlotSpan(BaseModel):
    """Inclusive `{start, end}` span of slot unit names within the same `Record`."""

    model_config = ConfigDict(extra="forbid")

    start: str
    end: str

    @model_validator(mode="after")
    def _valid_identifiers(self) -> Self:
        if not is_identifier(self.start) or not is_identifier(self.end):
            raise ValueError(f"slot span endpoints must be identifiers, got {self.start!r}..{self.end!r}")
        return self


class PresenceField(RecordField):
    """Bitmask field with one bit per slot unit in `slots`."""

    kind: Literal["presence"]
    slots: SlotSpan
    initial: int = PydanticField(ge=0)
