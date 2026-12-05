"""A fixed register operand: one register that the instruction always names."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.instruction.operand.fixed.register import FixedRegisterOperand
from bedrock.tablegen.declaration.entity import identifier
from bedrock.tablegen.instruction.operand import Context, OperandKind
from bedrock.tablegen.register.group import fixed_class


@dataclass(frozen=True)
class FixedRegisterOperandRecord:
    name: str
    register_class: str
    register: str


class FixedRegisterOperandKind(OperandKind[FixedRegisterOperand]):
    operand_type = FixedRegisterOperand

    def record(self, operand: FixedRegisterOperand, context: Context) -> str:
        register = operand.target.target
        context.records.fixed(register)
        register_class = fixed_class(register)
        return context.records.add(
            FixedRegisterOperandRecord("Reg" + register_class, register_class, identifier(register.identity))
        )
