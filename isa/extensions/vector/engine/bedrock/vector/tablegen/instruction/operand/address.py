"""A gather or scatter address, which the assembly string writes as `[base + index * scale + displacement]` of the
operands it is made of.
"""

from __future__ import annotations

from bedrock.instruction.operand import Operand, ScaleBytes
from bedrock.tablegen.instruction.operand import Context, OperandKind, kind
from bedrock.vector.instruction.operand.address import AddressOperand


class AddressOperandKind(OperandKind[AddressOperand]):
    operand_type = AddressOperand

    def record(self, operand: AddressOperand, context: Context) -> str:
        raise AssertionError("the instruction record holds the parts of an address, not the address")

    def parts(self, operand: AddressOperand) -> list[Operand]:
        return [found for part in operand.parts for found in kind(part.target).parts(part.target)]

    def written(self, operand: AddressOperand, context: Context) -> tuple[str, list[tuple[str, Operand]]]:
        terms: list[str] = []
        entries: list[tuple[str, Operand]] = []
        for slot in (operand.base, operand.stride, operand.index, operand.displacement):
            if slot is None:
                continue
            text, written = kind(slot.target).written(slot.target, context)
            if slot is operand.index and operand.scaled:
                scale = context.scale(operand)
                text += f" * {scale.bytes if isinstance(scale, ScaleBytes) else scale.group.target.identity}"
            terms.append(text)
            entries += written
        return "[" + " + ".join(terms) + "]", entries
