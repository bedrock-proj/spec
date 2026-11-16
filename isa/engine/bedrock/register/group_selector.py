from __future__ import annotations

from typing import ClassVar

from pydantic import BaseModel

from bedrock.errors import LoadError
from bedrock.ref import Ref
from bedrock.register.group import RegisterGroup


class GroupSelectorMixin(BaseModel):
    """An encoding field that selects a register of a group by its encoding: field value * per_value."""

    per_value: ClassVar[int] = 1

    name: str
    group: Ref[RegisterGroup]

    def check_field_width(self, letter: str, width: int, where: str) -> None:
        """Every encoding of the group fits the field. Needs resolved references."""
        for register in self.group.get().members:
            if register.encoding is not None and register.encoding // self.per_value >= 1 << width:
                raise LoadError(
                    f"{where}: field {letter} ({self.name}) is {width} bits; "
                    f"{register.name} encodes as {register.encoding}"
                )
