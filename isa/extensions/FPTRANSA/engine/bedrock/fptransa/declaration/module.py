"""`isa/extensions/FPTRANSA/`: the FPTRANSA module."""

from typing import Annotated

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.fptransa.declaration.instruction.collection import InstructionCollectionDeclaration
from bedrock.isa.declaration.extension import ExtensionDeclaration


class ModuleDeclaration(DirectoryDeclaration):
    """The FPTRANSA module: its `extension.yaml` and its instructions."""

    FILE = None

    extension: Annotated[ExtensionDeclaration, Child(".")]
    instructions: Annotated[InstructionCollectionDeclaration, Child("instructions")]
