"""`control_register.yaml` in `control_registers/`: the list of control registers."""

from typing import Generic, TypeVar

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.item_collection import GenericItemCollectionDeclaration
from bedrock.isa.declaration.control_register import ControlRegisterDeclaration

ControlRegisterT = TypeVar("ControlRegisterT", bound=DirectoryDeclaration, covariant=True)


# A module closes this frame with its item type: CFI's items are fragments of base control registers.
class GenericControlRegisterCollectionDeclaration(
    GenericItemCollectionDeclaration[ControlRegisterT],
    Generic[ControlRegisterT],  # noqa: UP046
):
    """The control registers of a module, each read at its directory."""

    FILE = "control_register.yaml"


class ControlRegisterCollectionDeclaration(GenericControlRegisterCollectionDeclaration[ControlRegisterDeclaration]):
    """The control registers of the base module."""
