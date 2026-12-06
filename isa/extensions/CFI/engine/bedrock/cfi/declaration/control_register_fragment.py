"""`control_register.yaml` of CFI under a base control register: the base control register and the layout CFI gives
it."""

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.layout.field.main import BitLayoutFieldDeclaration
from bedrock.declaration.layout.main import BitLayoutDeclaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class ControlRegisterFragmentDeclaration(DirectoryDeclaration):
    """A base control register whose bits CFI names: `augments` refers to it, and `layout` names the bits."""

    FILE = "control_register.yaml"

    augments: SpecificationReferenceDeclaration
    layout: BitLayoutDeclaration[BitLayoutFieldDeclaration]
