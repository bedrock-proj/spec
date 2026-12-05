"""CFI `LandingInstructions` declaration (`isa/extensions/cfi/landing.yaml`, D5, U-262)."""

from __future__ import annotations

from pydantic import Field

from bedrock.declaration.entity import Entity
from bedrock.declaration.kind import Kind
from bedrock.declaration.reference import Ref
from bedrock.instruction import Instruction


class LandingInstructions(Entity):
    """Instructions permitted at an indirect call/jump landing target (`landing.yaml`)."""

    instructions: tuple[Ref[Instruction], ...] = Field(min_length=1)


LANDING: Kind[LandingInstructions] = Kind(model=LandingInstructions, file="landing.yaml")
