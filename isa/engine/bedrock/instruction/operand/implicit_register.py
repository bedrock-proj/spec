from __future__ import annotations

from typing import ClassVar, Literal

from pydantic import Field

from bedrock.control_register import ControlRegister
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.place import Place
from bedrock.ref import Ref
from bedrock.register import Register


class ImplicitRegisterOperand(Operand):
    """A register or control register the instruction always uses, named neither in syntax nor in an encoding."""

    places: ClassVar = frozenset({Place.IMPLICIT})

    kind: Literal["register"]
    target: Ref[Register | ControlRegister] = Field(alias="register")
