"""`format.yaml`: a register format that layouts refer to."""

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.layout.field.main import BitLayoutFieldDeclaration
from bedrock.declaration.layout.main import BitLayoutDeclaration
from bedrock.declaration.main import Declaration


class RegisterFormatDeclaration(Declaration):
    """A named layout shared by the registers and control registers that refer to it."""

    title: LatexString
    description: LatexString
    layout: BitLayoutDeclaration[BitLayoutFieldDeclaration]
