from __future__ import annotations

from collections.abc import Callable
from typing import Literal

from bedrock.instruction.operand import Lookup, Operand, bind_name
from bedrock.instruction.operand.group.register import OperandRegisterRole, RegisterOperand
from bedrock.instruction.operand.record_memory import RecordMemoryOperand
from bedrock.local_name import LocalName


class MemoryOperand(RecordMemoryOperand):
    """Memory at the address an address-role register operand of the form holds."""

    kind: Literal["memory"]
    address: LocalName[Operand]

    def bind(self, lookup: Lookup) -> None:
        target = bind_name(self.address, lookup, (RegisterOperand,), "a register operand of this form")
        assert isinstance(target, RegisterOperand)
        if target.role is not OperandRegisterRole.ADDRESS:
            raise ValueError(f"{self.address.name} holds no address, so {self.name} has no memory to lay out")

    def location(self, code: Callable[[str], str]) -> str:
        return f"Memory at the address in {code(self.address.name)}"
