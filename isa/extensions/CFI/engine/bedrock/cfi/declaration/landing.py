"""`landing.yaml`: the instructions an indirect control transfer may land on."""

from collections.abc import Sequence

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class ControlTransferLandingDeclaration(Declaration):
    """The instructions that pass the landing check after an indirect control transfer."""

    instructions: Sequence[SpecificationReferenceDeclaration]
