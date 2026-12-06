"""An instruction of VECTOR: VECTOR forms."""

from bedrock.isa.declaration.instruction.main import GenericInstructionDeclaration
from bedrock.vector.declaration.instruction.form.main import InstructionFormDeclaration


class InstructionDeclaration(GenericInstructionDeclaration[InstructionFormDeclaration]):
    """An instruction of VECTOR."""
