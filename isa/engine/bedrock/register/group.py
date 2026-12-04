from __future__ import annotations

from typing import Annotated, ClassVar

from pydantic import Field

from bedrock.collection import Collection
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.entity import Entity
from bedrock.key.keys import Keys
from bedrock.key.name import Name
from bedrock.key.number import Number
from bedrock.key.scope import CollectionScope
from bedrock.loader.context import FamilyMember
from bedrock.register import Register
from bedrock.register.width import WidthRule
from bedrock.unit.scope import RegisterName


class RegisterGroup(Entity):
    """registers/<group>/group.yaml; its registers are the member directories that register.yaml lists.

    width is bits, or the name of a width rule that the declaring unit sees. In an encoded group a register may have
    an encoding that register fields select it by. A register without one (CS) is not selectable; a fixed operand
    names it by path.
    """

    children: ClassVar = {"members": DirectoryLayout("", "register", "register")}

    description: str
    width: int | Annotated[WidthRule, FamilyMember(WidthRule, "width rule")] = Field(union_mode="left_to_right")
    encoded: bool
    # How assembler syntax writes an operand that selects a register (Rn) or a register pair (PAIRn) of this group.
    notation: str | None = None
    pair_notation: str | None = None
    members: Collection[Keys[Name[RegisterName], Number[int, CollectionScope]], Register] = Field(
        default_factory=lambda: Collection((), ())
    )

    @property
    def bits(self) -> int | None:
        """The bits of each register, or None when a width rule gives them."""
        return self.width if isinstance(self.width, int) else None

    @property
    def rule(self) -> WidthRule | None:
        """The width rule that width names, or None when width is bits."""
        return self.width if isinstance(self.width, WidthRule) else None

    @property
    def width_text(self) -> str:
        """width as the declaration writes it: bits, or the name of the width rule."""
        return str(self.width) if isinstance(self.width, int) else self.width.name
