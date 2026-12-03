"""The CFI landing instructions (CFI Landing Checks section): landing.yaml names the instructions that a fetch doing the
landing check accepts.
"""

from __future__ import annotations

from pydantic import Field

from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.instruction import Instruction
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import DeclarationKind
from bedrock.ref import Ref
from bedrock.unit import Unit


class LandingInstructions(Entity):
    """The instructions that pass the CFI landing check."""

    instructions: list[Ref[Instruction]] = Field(min_length=1)


class LandingKind(DeclarationKind[Unit, LandingInstructions]):
    def check(self, context: LoadContext, owner: Unit, content: LandingInstructions) -> None:
        paths = [instruction.path for instruction in content.instructions]
        for path in paths:
            if paths.count(path) > 1:
                raise LoadError(f"{content.path}: {path} is named twice")


LANDING = LandingKind("landing", "landing.yaml", LandingInstructions)
