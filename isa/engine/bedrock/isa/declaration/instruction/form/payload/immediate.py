"""A payload that holds an immediate value."""

from typing import Literal

from bedrock.isa.declaration.instruction.form.payload.main import InstructionFormPayloadOperandDeclaration
from bedrock.isa.declaration.instruction.operand_width import InstructionOperandWidthDeclaration


class InstructionFormImmediatePayloadOperandDeclaration(InstructionFormPayloadOperandDeclaration):
    """An integer, `signed` or not, used at `width`."""

    kind: Literal["immediate"]
    signed: bool
    width: InstructionOperandWidthDeclaration | None = None
