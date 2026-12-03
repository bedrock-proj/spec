from __future__ import annotations

from collections.abc import Sequence
from typing import ClassVar, Literal

from bedrock.control_register import ControlRegister
from bedrock.errors import LoadError
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.place import Place
from bedrock.statement.line import Hole, ToOperand
from bedrock.statement.spelled import Spelled, Writing
from bedrock.statement.value import field_integers, integer_name


class ControlRegisterOperand(Operand):
    """A payload holding a control-register selector (RDCR, WRCR). Its width is the selector width."""

    places: ClassVar = frozenset({Place.PAYLOAD})

    kind: Literal["control_register"]

    def check_bits(self, bits: int, where: str) -> None:
        if bits != ControlRegister.selector_bits:
            raise LoadError(f"{where}: {self.name} is {bits} bits; a selector is {ControlRegister.selector_bits}")

    def spelled(self, writing: Writing) -> Sequence[Spelled]:
        values = field_integers(
            writing.bits[self.name],
            self.value_signed(),
            None,
            writing.allowed.get(self.name),
            self.name in writing.payload,
        )
        return [Spelled((Hole(values, (self.name,), into=ToOperand(self.name)),))]

    def value_signed(self) -> bool:
        return False

    def notation(self, bits: int | None) -> str:
        assert bits is not None, "a control register selector is a field or a payload"
        return integer_name("imm", bits, self.value_signed())

    def summary(self) -> str:
        return "Control-register selector"
