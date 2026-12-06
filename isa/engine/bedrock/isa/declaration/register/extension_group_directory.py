"""A register group directory of an extension: `group.yaml`, the group itself or the base group it adds to, and the
registers listed beside it."""

from typing import Annotated, Generic, TypeVar

from pydantic import Discriminator, Tag

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.key_discriminator import KeyDiscriminator
from bedrock.isa.declaration.register.collection import (
    GenericRegisterCollectionDeclaration,
    RegisterCollectionDeclaration,
)
from bedrock.isa.declaration.register.group import RegisterGroupDeclaration
from bedrock.isa.declaration.register.group_augments import RegisterGroupAugmentsDeclaration
from bedrock.isa.declaration.register.main import GenericRegisterDeclaration

RegisterCollectionT = TypeVar(
    "RegisterCollectionT",
    bound=GenericRegisterCollectionDeclaration[GenericRegisterDeclaration[object]],
    covariant=True,
)


# A module closes this frame with its register list.
class GenericRegisterExtensionGroupDirectoryDeclaration(DirectoryDeclaration, Generic[RegisterCollectionT]):  # noqa: UP046
    """A register group an extension adds registers to. `group` is the group itself for a group the extension adds,
    and the base group it adds to otherwise, told apart by the key `augments`."""

    FILE = None

    group: Annotated[
        Annotated[RegisterGroupDeclaration, Tag("group")]
        | Annotated[RegisterGroupAugmentsDeclaration, Tag("augments")],
        Discriminator(KeyDiscriminator({"augments": RegisterGroupAugmentsDeclaration}, default="group")),
        Child("."),
    ]
    registers: Annotated[RegisterCollectionT, Child(".")]


class RegisterExtensionGroupDirectoryDeclaration(
    GenericRegisterExtensionGroupDirectoryDeclaration[RegisterCollectionDeclaration]
):
    """A register group of an extension that adds no register roles (CFI, VECTOR)."""
