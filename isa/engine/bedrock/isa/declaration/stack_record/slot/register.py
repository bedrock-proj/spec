"""A stack record slot that saves a register."""

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class StackRecordRegisterSlotDeclaration(Declaration):
    """A slot holding the register `register` names; the slot takes the register's name."""

    register: SpecificationReferenceDeclaration
