"""`format.yaml`: a register format that layouts refer to."""

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.layout.field.main import BitLayoutFieldDeclaration
from bedrock.declaration.layout.main import BitLayoutDeclaration


class RegisterFormatDeclaration(DirectoryDeclaration):
    """A named layout shared by the registers and control registers that refer to it."""

    FILE = "format.yaml"

    title: LatexString
    description: LatexString
    layout: BitLayoutDeclaration[BitLayoutFieldDeclaration]
