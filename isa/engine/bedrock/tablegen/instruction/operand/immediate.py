"""An immediate operand, and the immediate record that the operands written as a number share."""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass

from bedrock.instruction.operand import Operand, Place
from bedrock.instruction.operand.immediate import ImmediateOperand
from bedrock.tablegen.instruction.operand import Context, OperandKind


@dataclass(frozen=True)
class ImmediateOperandRecord:
    name: str
    bits: int
    signed: int
    width: int
    payload: int
    allowed_set: int


def immediate_record(
    operand: Operand, context: Context, signed: bool, width: int, allowed: Collection[int] | None
) -> str:
    """The record of `operand` written as a number: its bits, whether it is signed, the bits of the value it gives
    (0 for its own bits), whether it is a payload, and the values it may take (None for all of them).
    """
    bits = context.bits(operand)
    payload = context.place(operand) is Place.PAYLOAD
    allowed_set = context.records.allowed_set(allowed)
    name = (
        f"Imm{bits}{'s' if signed else 'u'}W{width}{'Payload' if payload else ''}"
        f"{f'A{allowed_set}' if allowed_set else ''}"
    )
    return context.records.add(ImmediateOperandRecord(name, bits, int(signed), width, int(payload), allowed_set))


class ImmediateOperandKind(OperandKind[ImmediateOperand]):
    operand_type = ImmediateOperand

    def record(self, operand: ImmediateOperand, context: Context) -> str:
        return immediate_record(
            operand, context, operand.value_signed(), context.width(operand) or 0, context.allowed(operand)
        )
