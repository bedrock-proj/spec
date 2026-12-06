"""A payload that holds a branch target relative to the instruction."""

from typing import Literal

from bedrock.isa.declaration.instruction.form.payload.main import InstructionFormPayloadOperandDeclaration


class InstructionFormRelativeTargetPayloadOperandDeclaration(InstructionFormPayloadOperandDeclaration):
    """A target address as an offset from the instruction."""

    kind: Literal["relative_target"]
