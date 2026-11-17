from __future__ import annotations

from typing import ClassVar

from pydantic import Field

from bedrock.collection import Collection
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.entity import Entity
from bedrock.key.keys import Keys
from bedrock.key.name import Name
from bedrock.key.number import Number
from bedrock.key.scope import CollectionScope
from bedrock.register import Register
from bedrock.unit.scope import RegisterName


class RegisterGroup(Entity):
    """registers/<group>/group.yaml; its registers are the member directories that register.yaml lists.

    width is bits, or the name of a width rule a unit defines. In an encoded group a register may have an encoding
    that register fields select it by. A register without one (CS) is not selectable; an implicit operand names it
    by path.
    """

    children: ClassVar = {"members": DirectoryLayout("", "register", "register")}

    description: str
    width: int | str
    encoded: bool
    # How assembler syntax writes an operand that selects a register (Rn) or a canonical pair (PAIRn) of this group.
    notation: str | None = None
    pair_notation: str | None = None
    members: Collection[Keys[Name[RegisterName], Number[int, CollectionScope]], Register] = Field(
        default_factory=lambda: Collection((), ())
    )
