"""An implicit operand that is a record in memory."""

from typing import Literal

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class InstructionImplicitMemoryDeclaration(Declaration):
    """The instruction reads or writes the memory `record` at the address `address` names."""

    kind: Literal["memory"]
    record: SpecificationReferenceDeclaration
    access: Literal["read", "write"]
    address: Literal["record"]
