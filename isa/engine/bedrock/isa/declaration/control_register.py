"""`control_register.yaml`: one control register of the base module."""

from typing import Literal

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.layout.field.main import BitLayoutFieldDeclaration
from bedrock.declaration.layout.main import BitLayoutDeclaration
from bedrock.isa.declaration.register.reset import RegisterResetDeclaration


class ControlRegisterDeclaration(DirectoryDeclaration):
    """A control register. Its layout is written in place or is a reference to a register format."""

    FILE = "control_register.yaml"

    description: LatexString
    selector: int
    layout: BitLayoutDeclaration[BitLayoutFieldDeclaration] | None = None
    access: Literal["read_only"] | None = None
    reset: Literal["implementation"] | RegisterResetDeclaration[Literal["platform"]] | None = None
