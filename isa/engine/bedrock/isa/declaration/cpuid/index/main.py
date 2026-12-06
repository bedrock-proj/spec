"""`index.yaml`: the CPUID word one or more indices of a leaf return."""

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.layout.main import GenericBitLayoutDeclaration
from bedrock.declaration.main import Declaration
from bedrock.declaration.set import ScalarSetDeclaration
from bedrock.isa.declaration.cpuid.index.field.main import CpuidIndexBitLayoutFieldDeclaration


class CpuidIndexDeclaration(Declaration):
    """A CPUID index: the indices it covers and the layout of the word they return."""

    description: LatexString
    indices: ScalarSetDeclaration[int]
    layout: GenericBitLayoutDeclaration[CpuidIndexBitLayoutFieldDeclaration]
