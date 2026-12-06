"""`registers/` of an extension that adds no register formats: the register groups it adds registers to."""

from typing import Annotated

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.isa.declaration.register.extension_group_collection import ExtensionRegisterGroupCollectionDeclaration


class ExtensionRegisterDirectoryDeclaration(DirectoryDeclaration):
    """The register groups of an extension that adds no register roles or formats (CFI, VECTOR), with their
    registers."""

    FILE = None

    groups: Annotated[ExtensionRegisterGroupCollectionDeclaration, Child(".")]
