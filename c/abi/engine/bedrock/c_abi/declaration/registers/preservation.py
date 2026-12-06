"""`registers/preservation.yaml`: which registers a call preserves."""

from collections.abc import Sequence

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference_set.main import SpecificationReferenceSetDeclaration


class RegisterPreservationDeclaration(Declaration):
    """The registers a callee preserves and the ones a call may change."""

    preserved: Sequence[SpecificationReferenceSetDeclaration]
    volatile: Sequence[SpecificationReferenceSetDeclaration]
