"""`register.yaml` in FP's `registers/`: the list of its register groups."""

from bedrock.fp.declaration.register.extension_group_directory import RegisterExtensionGroupDirectoryDeclaration
from bedrock.isa.declaration.register.extension_group_collection import (
    GenericRegisterExtensionGroupCollectionDeclaration,
)


class RegisterExtensionGroupCollectionDeclaration(
    GenericRegisterExtensionGroupCollectionDeclaration[RegisterExtensionGroupDirectoryDeclaration]
):
    """The register groups of FP, each read at its directory with its registers."""
