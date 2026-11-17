"""How far an autoupdate moves a base or index register. Its meaning is in Sail; the engine checks the name."""

from __future__ import annotations

from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict


@dataclass(frozen=True)
class UpdateAmount:
    """A named update quantity a unit's engine code contributes (scale, one, VLEN/8 bytes, element count)."""

    name: str
    description: str


class ProfileUpdate(BaseModel):
    """The amounts a profile's autoupdate forms add to or subtract from the base and the index register."""

    model_config = ConfigDict(extra="forbid")

    base: str
    index: str
