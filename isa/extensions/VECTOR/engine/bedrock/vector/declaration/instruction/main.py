"""`instruction.yaml` of VECTOR: the base keys, with VECTOR's forms."""

from bedrock.isa.declaration.instruction.main import GenericInstructionDeclaration
from bedrock.vector.declaration.instruction.form.main import InstructionFormDeclaration


class InstructionDeclaration(GenericInstructionDeclaration[InstructionFormDeclaration]):
    """A VECTOR instruction."""
