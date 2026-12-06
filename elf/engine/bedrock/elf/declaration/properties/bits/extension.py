"""A program property bit that stands for an extension."""

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class ProgramPropertyExtensionBitDeclaration(Declaration):
    """A bit that stands for an extension."""

    name: str
    bit: int
    extension: SpecificationReferenceDeclaration
