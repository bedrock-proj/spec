"""A form of FP: base fixed operands and FP payload operands."""

from bedrock.fp.declaration.instruction.form.payload.main import InstructionFormPayloadOperandDeclaration
from bedrock.isa.declaration.instruction.form.fixed import InstructionFormFixedOperandDeclaration
from bedrock.isa.declaration.instruction.form.main import GenericInstructionFormDeclaration


class InstructionFormDeclaration(
    GenericInstructionFormDeclaration[InstructionFormFixedOperandDeclaration, InstructionFormPayloadOperandDeclaration]
):
    """A form of FP."""
