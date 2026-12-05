"""A register operand: a register of the group that its field selects."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.instruction.operand.register import RegisterOperand
from bedrock.tablegen.instruction.operand import Context, OperandKind
from bedrock.tablegen.register.group import group_class


@dataclass(frozen=True)
class RegisterOperandRecord:
    name: str
    register_class: str


def register_record(context: Context, register_class: str) -> str:
    return context.records.add(RegisterOperandRecord("Reg" + register_class, register_class))


class RegisterOperandKind(OperandKind[RegisterOperand]):
    operand_type = RegisterOperand

    def record(self, operand: RegisterOperand, context: Context) -> str:
        return register_record(context, group_class(operand.group.target))
