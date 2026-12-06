"""A stack record slot that saves a register."""

from pydantic import Field

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class StackRecordRegisterSlotDeclaration(Declaration):
    """A slot holding the register `register` names; the slot takes the register's name."""

    register_: SpecificationReferenceDeclaration = Field(alias="register")
