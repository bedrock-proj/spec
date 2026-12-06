"""`register.yaml` in an extension's `registers/`: the list of the register groups it adds registers to."""

from typing import Generic, TypeVar

from bedrock.declaration.item_collection import GenericItemCollectionDeclaration
from bedrock.isa.declaration.register.collection import GenericRegisterCollectionDeclaration
from bedrock.isa.declaration.register.extension_group_directory import (
    ExtensionRegisterGroupDirectoryDeclaration,
    GenericExtensionRegisterGroupDirectoryDeclaration,
)
from bedrock.isa.declaration.register.main import GenericRegisterDeclaration

GroupT = TypeVar(
    "GroupT",
    bound=GenericExtensionRegisterGroupDirectoryDeclaration[
        GenericRegisterCollectionDeclaration[GenericRegisterDeclaration[object]]
    ],
    covariant=True,
)


# A module closes this frame with its register group directory type.
class GenericExtensionRegisterGroupCollectionDeclaration(GenericItemCollectionDeclaration[GroupT], Generic[GroupT]):  # noqa: UP046
    """The register groups of an extension, each read at its directory with its registers."""

    FILE = "register.yaml"


class ExtensionRegisterGroupCollectionDeclaration(
    GenericExtensionRegisterGroupCollectionDeclaration[ExtensionRegisterGroupDirectoryDeclaration]
):
    """The register groups of an extension that adds no register roles (CFI, VECTOR)."""
