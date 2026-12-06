"""A field of an EA form that selects a register."""

from bedrock.declaration.layout.field.main import BitLayoutFieldDeclaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class EaFormRegisterBitLayoutFieldDeclaration(BitLayoutFieldDeclaration):
    """A field that selects a register of `group`."""

    group: SpecificationReferenceDeclaration
