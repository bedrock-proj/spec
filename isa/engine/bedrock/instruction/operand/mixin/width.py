from __future__ import annotations

from typing import ClassVar

from pydantic import BaseModel

from bedrock.instruction.operand import Lookup, Operand
from bedrock.local_name import LocalName
from bedrock.ref import Ref
from bedrock.register.width import WidthRule
from bedrock.size import Size

# The width an operand's value is read or written at: an operation-size operand of the same form, or a fixed size.
Width = Ref[Size] | LocalName[Operand]


class WidthMixin(BaseModel):
    """The operand's value is read or written at width."""

    name: str
    width: Width | None = None

    # What a width name may point at; an EA widens this to registers.
    width_targets: ClassVar[str] = "a size operand"

    def accepts_width(self, target: Operand | None) -> bool:
        return target is not None and target.sets_size

    def bind(self, lookup: Lookup) -> None:
        if isinstance(self.width, LocalName):
            target = lookup(self.width.name)
            if target is None or not self.accepts_width(target):
                raise ValueError(f"{self.width.name} is not {self.width_targets} (width of {self.name})")
            self.width.bind(target)

    def value_bits(self, size: int | None, where: str) -> int | WidthRule | None:
        """The bits of the value that the operand reads or writes when the operation size is size bits; the width rule
        when the implementation sets the width; None when the operand states no width.
        """
        if self.width is None:
            return None
        if isinstance(self.width, Ref):
            return self.width.get().bits
        return self.width.get().named_width(size, where)
