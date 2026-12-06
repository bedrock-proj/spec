"""A register group directory of FP."""

from bedrock.fp.declaration.register.collection import RegisterCollectionDeclaration
from bedrock.isa.declaration.register.extension_group_directory import (
    GenericRegisterExtensionGroupDirectoryDeclaration,
)


class RegisterExtensionGroupDirectoryDeclaration(
    GenericRegisterExtensionGroupDirectoryDeclaration[RegisterCollectionDeclaration]
):
    """A register group of FP and its registers."""
