"""An implicit operand that is a register."""

from typing import Literal

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class InstructionImplicitRegisterDeclaration(Declaration):
    """The instruction uses `register` without an operand naming it."""

    kind: Literal["register"]
    register: SpecificationReferenceDeclaration
