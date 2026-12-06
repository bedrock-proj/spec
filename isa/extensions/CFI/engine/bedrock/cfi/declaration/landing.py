"""`landing.yaml`: the instructions an indirect control transfer may land on."""

from collections.abc import Sequence

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class ControlTransferLandingDeclaration(DirectoryDeclaration):
    """The instructions that pass the landing check after an indirect control transfer."""

    FILE = "landing.yaml"

    instructions: Sequence[SpecificationReferenceDeclaration]
