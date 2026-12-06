"""A register group directory of an extension: `group.yaml` when the group is new, and the registers listed beside
it."""

from typing import Annotated, Generic, TypeVar

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.isa.declaration.register.collection import (
    GenericRegisterCollectionDeclaration,
    RegisterCollectionDeclaration,
)
from bedrock.isa.declaration.register.group import RegisterGroupDeclaration
from bedrock.isa.declaration.register.main import GenericRegisterDeclaration

RegisterCollectionT = TypeVar(
    "RegisterCollectionT",
    bound=GenericRegisterCollectionDeclaration[GenericRegisterDeclaration[object]],
    covariant=True,
)


# A module closes this frame with its register list.
class GenericExtensionRegisterGroupDirectoryDeclaration(DirectoryDeclaration, Generic[RegisterCollectionT]):  # noqa: UP046
    """A register group an extension adds registers to. `group` is the group itself, written only for a group the
    extension adds; a base group's directory has none."""

    FILE = None

    group: Annotated[RegisterGroupDeclaration | None, Child(".", optional=True)]
    registers: Annotated[RegisterCollectionT, Child(".")]


class ExtensionRegisterGroupDirectoryDeclaration(
    GenericExtensionRegisterGroupDirectoryDeclaration[RegisterCollectionDeclaration]
):
    """A register group of an extension that adds no register roles (CFI, VECTOR)."""
