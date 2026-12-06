"""An address term from one fixed register."""

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration


class EaFormAddressRegisterTermDeclaration(Declaration):
    """A term from the register `register` names."""

    register: SpecificationReferenceDeclaration
