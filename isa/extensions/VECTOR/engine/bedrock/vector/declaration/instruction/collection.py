"""`instruction.yaml` in VECTOR's `instructions/`: the list of its instructions."""

from bedrock.isa.declaration.instruction.collection import GenericInstructionCollectionDeclaration
from bedrock.vector.declaration.instruction.main import InstructionDeclaration


class InstructionCollectionDeclaration(GenericInstructionCollectionDeclaration[InstructionDeclaration]):
    """The instructions of VECTOR."""
