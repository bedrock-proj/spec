from __future__ import annotations

from enum import StrEnum
from typing import Literal

from bedrock.instruction.operand import Access, Operand, Width
from bedrock.instruction.operand.constraint import ValueConstraintMixin
from bedrock.ref import Ref
from bedrock.register.group import RegisterGroup


class RegisterRole(StrEnum):
    """value reads or writes the register; address uses its value as a memory address ([Rn(r)])."""

    VALUE = "value"
    ADDRESS = "address"


class RegisterOperand(Operand, ValueConstraintMixin):
    """Encodes a register of the group by its encoding number."""

    kind: Literal["register"]
    group: Ref[RegisterGroup]
    role: RegisterRole = RegisterRole.VALUE
    access: Access
    width: Width | None = None
