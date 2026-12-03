"""The VECTOR operands in the TableGen records: the address of VGATHER and VSCATTER and its displacement."""

from __future__ import annotations

from typing import Any

from bedrock.instruction.operand import Operand
from bedrock.tablegen.operand import Context, OperandRenderer, Renderers
from bedrock.tablegen.operand.value import immediate_operand
from bedrock.vector.operand.address import AddressOperand
from bedrock.vector.operand.displacement import DisplacementOperand

# The width of the sum that a displacement joins (Assembler Source Grammar section).
DISPLACEMENT_WIDTH = 64


class AddressRenderer(OperandRenderer[AddressOperand]):
    """An address is written as its parts in brackets ([Rn + Vn * scale + disp]); each part is an operand of the
    record, and the brackets, signs and scale are text of the asm string.
    """

    operand_type = AddressOperand

    def operand(self, operand: AddressOperand, context: Context) -> str:
        raise AssertionError("an address is written as its parts")

    def written(
        self, operand: AddressOperand, context: Context, renderers: Renderers
    ) -> tuple[str, list[tuple[str, Operand]]]:
        terms: list[str] = []
        parts: list[tuple[str, Operand]] = []
        for slot in (operand.base, operand.stride, operand.index, operand.displacement):
            if slot is None:
                continue
            part = slot.get()
            text, written = renderers.of(part, context.where).written(part, context, renderers)
            if slot is operand.index and operand.scaled:
                width = context.width(operand)
                assert width is not None
                text += f" * {width // 8}"
            terms.append(text)
            parts += written
        return "[" + " + ".join(terms) + "]", parts


class DisplacementRenderer(OperandRenderer[DisplacementOperand]):
    operand_type = DisplacementOperand

    def operand(self, operand: DisplacementOperand, context: Context) -> str:
        return immediate_operand(operand, context, operand.signed, DISPLACEMENT_WIDTH)


RENDERERS: tuple[OperandRenderer[Any], ...] = (AddressRenderer(), DisplacementRenderer())
