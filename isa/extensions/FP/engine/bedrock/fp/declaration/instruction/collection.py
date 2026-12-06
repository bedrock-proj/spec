"""`instruction.yaml` in FP's `instructions/`: the list of its instructions."""

from bedrock.fp.declaration.instruction.main import InstructionDeclaration
from bedrock.isa.declaration.instruction.collection import GenericInstructionCollectionDeclaration


class InstructionCollectionDeclaration(GenericInstructionCollectionDeclaration[InstructionDeclaration]):
    """The instructions of FP."""
