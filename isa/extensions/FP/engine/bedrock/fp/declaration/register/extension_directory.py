"""`registers/` of FP: its register groups and its register formats."""

from typing import Annotated

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.fp.declaration.register.extension_group_collection import RegisterExtensionGroupCollectionDeclaration
from bedrock.isa.declaration.register.format_collection import RegisterFormatCollectionDeclaration


class RegisterExtensionDirectoryDeclaration(DirectoryDeclaration):
    """The register groups of FP, with their registers, and the register formats it adds."""

    FILE = None

    groups: Annotated[RegisterExtensionGroupCollectionDeclaration, Child(".")]
    formats: Annotated[RegisterFormatCollectionDeclaration, Child("formats")]
