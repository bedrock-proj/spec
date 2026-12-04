"""How far an autoupdate moves a base or index register. Its meaning is in Sail; the engine checks the name."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated

from pydantic import BaseModel, ConfigDict

from bedrock.loader.context import FamilyMember


@dataclass(frozen=True)
class UpdateAmount:
    """A named update quantity a unit's engine code contributes (scale, one, VLEN/8 bytes, element count).
    notation is how a figure writes the amount; description is a noun phrase that a sentence can hold.
    """

    name: str
    notation: str
    description: str


# An update amount named in a declaration: one that the declaring unit sees.
NamedUpdateAmount = Annotated[UpdateAmount, FamilyMember(UpdateAmount, "update amount")]


class ProfileUpdate(BaseModel):
    """The amounts a profile's autoupdate forms add to or subtract from the base and the index register."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    base: NamedUpdateAmount
    index: NamedUpdateAmount

    @property
    def amounts(self) -> tuple[UpdateAmount, UpdateAmount]:
        """The base and the index amount."""
        return (self.base, self.index)
