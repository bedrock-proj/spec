"""A form of VECTOR: VECTOR fixed and payload operands."""

from bedrock.isa.declaration.instruction.form.main import GenericInstructionFormDeclaration
from bedrock.vector.declaration.instruction.form.fixed import InstructionFormFixedOperandDeclaration
from bedrock.vector.declaration.instruction.form.payload import InstructionFormPayloadOperandDeclaration


class InstructionFormDeclaration(
    GenericInstructionFormDeclaration[InstructionFormFixedOperandDeclaration, InstructionFormPayloadOperandDeclaration]
):
    """A form of VECTOR."""
