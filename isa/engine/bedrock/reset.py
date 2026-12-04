"""Reset values of architectural state."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from bedrock.entity import Entity
from bedrock.ref import Ref


class ResetFrom(BaseModel):
    """Takes the value of other state at reset."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    source: Ref[ArchitecturalState] = Field(alias="from")


# preserve keeps the value across the reset; platform takes a value the platform supplies (cold reset only);
# implementation is the value the implementation fixes, which no reset changes.
ResetValue = int | Literal["preserve", "platform", "implementation"] | ResetFrom


class Reset(BaseModel):
    """Reset values; an omitted value is zero."""

    model_config = ConfigDict(extra="forbid")

    warm: ResetValue = 0
    cold: ResetValue = 0


class ResetMixin(BaseModel):
    """State with warm and cold reset values."""

    reset: Reset = Field(default_factory=lambda: Reset())


class ArchitecturalState(Entity, ResetMixin):
    """Architectural state other state may take its reset value from."""


ResetFrom.model_rebuild()
Reset.model_rebuild()
