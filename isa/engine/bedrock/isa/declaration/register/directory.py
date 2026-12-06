"""`registers/`: the register groups and the register formats."""

from typing import Annotated

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.isa.declaration.register.format_collection import RegisterFormatCollectionDeclaration
from bedrock.isa.declaration.register.group_collection import RegisterGroupCollectionDeclaration


class RegisterDirectoryDeclaration(DirectoryDeclaration):
    """The register groups of the base module, with their registers, and the register formats."""

    FILE = None

    groups: Annotated[RegisterGroupCollectionDeclaration, Child(".")]
    formats: Annotated[RegisterFormatCollectionDeclaration, Child("formats")]
