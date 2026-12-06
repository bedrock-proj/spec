"""DWARF numbers for registers."""

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference_set.main import SpecificationReferenceSetDeclaration


class DwarfRegisterNumberDeclaration(Declaration):
    """Numbers from `number` up, one for each register in order."""

    number: int
    registers: SpecificationReferenceSetDeclaration
