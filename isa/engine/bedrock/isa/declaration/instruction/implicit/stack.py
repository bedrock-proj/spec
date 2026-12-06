"""An implicit operand that is a record on the stack."""

from typing import Literal

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class InstructionImplicitStackDeclaration(Declaration):
    """The instruction reads or writes the stack `record`."""

    kind: Literal["stack"]
    record: SpecificationReferenceDeclaration
    access: Literal["read", "write"]
