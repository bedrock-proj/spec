"""`control_register.yaml` in CFI's `control_registers/`: the list of the base control registers whose bits CFI
names."""

from bedrock.cfi.declaration.control_register_fragment import ControlRegisterFragmentDeclaration
from bedrock.isa.declaration.control_register_collection import GenericControlRegisterCollectionDeclaration


class ControlRegisterFragmentCollectionDeclaration(
    GenericControlRegisterCollectionDeclaration[ControlRegisterFragmentDeclaration]
):
    """The base control registers whose bits CFI names, each read at its directory."""
