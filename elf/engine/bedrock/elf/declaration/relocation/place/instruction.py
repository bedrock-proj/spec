"""A relocation place on an instruction itself."""

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class RelocationInstructionPlaceDeclaration(Declaration):
    """The instruction `instruction` names."""

    instruction: SpecificationReferenceDeclaration
