"""`control_register.yaml` of CFI under a base control register: the layout CFI gives it."""

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.layout.field.main import BitLayoutFieldDeclaration
from bedrock.declaration.layout.main import BitLayoutDeclaration


class ControlRegisterFragmentDeclaration(DirectoryDeclaration):
    """The layout of a base control register whose bits CFI names."""

    FILE = "control_register.yaml"

    layout: BitLayoutDeclaration[BitLayoutFieldDeclaration]
