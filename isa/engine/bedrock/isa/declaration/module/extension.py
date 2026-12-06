"""`isa/extensions/<X>/` of an extension that adds only instructions of the base module's type (WAIT)."""

from typing import Annotated

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.isa.declaration.extension import ExtensionDeclaration
from bedrock.isa.declaration.instruction.collection import InstructionCollectionDeclaration


class ExtensionModuleDeclaration(DirectoryDeclaration):
    """An extension module whose files are its `extension.yaml` and its instructions of the base module's type."""

    FILE = None

    extension: Annotated[ExtensionDeclaration, Child(".")]
    instructions: Annotated[InstructionCollectionDeclaration, Child("instructions")]
