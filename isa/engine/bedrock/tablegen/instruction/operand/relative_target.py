"""A relative target operand: an offset from the next instruction, in a header byte or in the payload."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.declaration.error import LoadError
from bedrock.instruction.operand import Place
from bedrock.instruction.operand.relative_target import RelativeTargetOperand
from bedrock.size import BYTE
from bedrock.tablegen.instruction.operand import Context, OperandKind


@dataclass(frozen=True)
class RelativeTargetOperandRecord:
    name: str
    bits: int
    payload: int
    byte_offset: int


class RelativeTargetOperandKind(OperandKind[RelativeTargetOperand]):
    operand_type = RelativeTargetOperand

    def record(self, operand: RelativeTargetOperand, context: Context) -> str:
        bits = context.bits(operand)
        if context.place(operand) is Place.PAYLOAD:
            return context.records.add(RelativeTargetOperandRecord(f"Rel{bits}Payload", bits, 1, 0))
        site = next(found.site for found in context.encoding.fields if found.operand is operand)
        if site.start % BYTE or site.bits % BYTE:
            raise LoadError(f"{context.where}: the relative field {operand.name} is not one aligned header byte")
        byte = site.byte_offset()
        return context.records.add(RelativeTargetOperandRecord(f"Rel{bits}Byte{byte}", bits, 0, byte))
