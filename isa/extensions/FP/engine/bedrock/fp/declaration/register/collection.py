"""`register.yaml` in a register group directory of FP: the list of its registers."""

from bedrock.fp.declaration.register.main import RegisterDeclaration
from bedrock.isa.declaration.register.collection import GenericRegisterCollectionDeclaration


class RegisterCollectionDeclaration(GenericRegisterCollectionDeclaration[RegisterDeclaration]):
    """The registers of a group of FP."""
