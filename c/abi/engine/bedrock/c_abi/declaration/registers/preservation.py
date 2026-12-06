"""`registers/preservation.yaml`: which registers a call preserves."""

from collections.abc import Sequence

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.reference_set.main import SpecificationReferenceSetDeclaration


class RegisterPreservationDeclaration(DirectoryDeclaration):
    """The registers a callee preserves and the ones a call may change."""

    FILE = "preservation.yaml"

    preserved: Sequence[SpecificationReferenceSetDeclaration]
    volatile: Sequence[SpecificationReferenceSetDeclaration]
