"""`isa/extensions/<X>/` of an extension that adds only instructions of the base module's type (WAIT): what it adds
there."""

from typing import Annotated

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.isa.declaration.instruction.collection import InstructionCollectionDeclaration


class ExtensionModuleDeclaration(DirectoryDeclaration):
    """What an extension adds in its directory when that is only instructions of the base module's type: its
    instructions. Its `extension.yaml` is read from the base module's list of extensions."""

    FILE = None

    instructions: Annotated[InstructionCollectionDeclaration, Child("instructions")]
