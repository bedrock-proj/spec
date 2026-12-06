"""An operand an instruction uses without encoding it."""

from typing import Literal

from pydantic import Field

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class InstructionImplicitDeclaration(Declaration):
    """A `register`, a `stack` record or a `memory` record the instruction uses. A record is read or written as
    `access` says; `address: record` puts the record at the address the instruction's address operand gives."""

    kind: Literal["memory", "register", "stack"]
    register_: SpecificationReferenceDeclaration | None = Field(default=None, alias="register")
    record: SpecificationReferenceDeclaration | None = None
    access: Literal["read", "write"] | None = None
    address: Literal["record"] | None = None
