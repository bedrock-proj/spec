"""`register.yaml` in a register group directory: the list of its registers."""

from typing import Generic, TypeVar

from bedrock.declaration.item_collection import GenericItemCollectionDeclaration
from bedrock.isa.declaration.register.main import GenericRegisterDeclaration, RegisterDeclaration

RegisterT = TypeVar("RegisterT", bound=GenericRegisterDeclaration[object], covariant=True)


# A module closes this frame with its register type.
class GenericRegisterCollectionDeclaration(GenericItemCollectionDeclaration[RegisterT], Generic[RegisterT]):  # noqa: UP046
    """The registers of a group, each read at its directory."""

    FILE = "register.yaml"


class RegisterCollectionDeclaration(GenericRegisterCollectionDeclaration[RegisterDeclaration]):
    """The registers of a group of a module that adds no register roles (the base module, CFI, VECTOR)."""
