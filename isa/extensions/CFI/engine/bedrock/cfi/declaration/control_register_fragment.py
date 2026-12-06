"""`control_register.yaml` of CFI under a base control register: the layout CFI gives it."""

from bedrock.declaration.layout.field.main import BitLayoutFieldDeclaration
from bedrock.declaration.layout.main import BitLayoutDeclaration
from bedrock.declaration.main import Declaration


class ControlRegisterFragmentDeclaration(Declaration):
    """The layout of a base control register whose bits CFI names."""

    layout: BitLayoutDeclaration[BitLayoutFieldDeclaration]
