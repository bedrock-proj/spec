from __future__ import annotations

from pydantic import PrivateAttr

from bedrock.entity import Entity
from bedrock.ref import Ref
from bedrock.register import Register


class RegisterGroup(Entity):
    """registers/<group>/group.yaml. width is bits, or the name of a width rule an extension defines.

    In an encoded group a register may have an encoding that register fields select it by. A register
    without one (CS) is not selectable by a register field; an implicit operand names it by path.
    """

    description: str
    width: int | str
    encoded: bool

    _members: list[Register] = PrivateAttr(default_factory=list)

    @property
    def members(self) -> tuple[Register, ...]:
        return tuple(self._members)

    def member(self, name: str) -> Register | None:
        return next((register for register in self._members if register.name == name), None)


class GroupAugment(Entity):
    """Registers a unit adds to a group of a unit it depends on."""

    augments: Ref[RegisterGroup]

    _members: list[Register] = PrivateAttr(default_factory=list)

    @property
    def members(self) -> tuple[Register, ...]:
        return tuple(self._members)
