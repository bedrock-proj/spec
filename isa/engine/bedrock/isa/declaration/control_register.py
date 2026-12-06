"""`control_register.yaml`: one control register of the base module."""

from typing import Literal

from bedrock.declaration.latex_string import LatexString
from bedrock.declaration.layout.main import BitLayoutDeclaration
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.register.reset import RegisterResetDeclaration


class ControlRegisterDeclaration(Declaration):
    """A control register. Its layout is written in place or is a reference to a register format."""

    description: LatexString
    selector: int
    layout: BitLayoutDeclaration | SpecificationReferenceDeclaration | None = None
    access: Literal["read_only"] | None = None
    reset: Literal["implementation"] | RegisterResetDeclaration[Literal["platform"]] | None = None
