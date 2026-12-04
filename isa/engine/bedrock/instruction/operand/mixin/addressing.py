from __future__ import annotations

from dataclasses import dataclass

from bedrock.bits import BYTE
from bedrock.errors import LoadError
from bedrock.instruction.operand.mixin.width import WidthMixin
from bedrock.local_name import LocalName
from bedrock.register.group import RegisterGroup
from bedrock.register.group_selector import GroupSelectorMixin
from bedrock.register.width import WidthRule


@dataclass(frozen=True)
class ScaleBytes:
    """The scale of an index is a number of bytes."""

    bytes: int


@dataclass(frozen=True, eq=False)
class ScaleGroup:
    """The scale of an index is the width of a register of group, which an implementation width rule gives. A
    declaration is not hashable, so two scales are equal only when they are one object.
    """

    group: RegisterGroup


type Scale = ScaleBytes | ScaleGroup


class AddressingMixin(WidthMixin):
    """An explicit operand that can address memory. The memory-operand number of an access is the place of its operand
    among the operands of the form that have this property, in operand order.
    """

    def scale(self, size: int | None, where: str) -> Scale:
        """What a scaled index is multiplied by when the operation size is size bits: the operand's width in bytes, or
        the register group whose implementation width the operand takes (Profiles and Operands section, U-285).
        Needs resolved references.
        """
        bits = self.value_bits(size, where)
        if isinstance(bits, int):
            return ScaleBytes(bits // BYTE)
        if isinstance(bits, WidthRule) and isinstance(self.width, LocalName):
            target = self.width.get()
            assert isinstance(target, GroupSelectorMixin), "only a register group's width follows a width rule"
            return ScaleGroup(target.group.get())
        raise LoadError(f"{where}: {self.name} has no width, so its index has no scale")
