"""`index.yaml`: the CPUID word one or more indices of a leaf return."""

from typing import Literal

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.layout.field.main import GenericBitLayoutFieldDeclaration
from bedrock.declaration.layout.main import BitLayoutDeclaration
from bedrock.declaration.set import ScalarSetDeclaration


class CpuidIndexBitLayoutFieldDeclaration(GenericBitLayoutFieldDeclaration[Literal["number", "predicate"]]):
    """A field of the returned word: a number the implementation reports, or a one-bit answer that what the
    description names is present."""


class CpuidIndexDeclaration(DirectoryDeclaration):
    """A CPUID index: the indices it covers and the layout of the word they return."""

    FILE = "index.yaml"

    description: LatexString
    indices: ScalarSetDeclaration[int]
    layout: BitLayoutDeclaration[CpuidIndexBitLayoutFieldDeclaration]
