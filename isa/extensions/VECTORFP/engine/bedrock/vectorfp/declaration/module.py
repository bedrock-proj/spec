"""`isa/extensions/VECTORFP/`: the VECTORFP module."""

from typing import Annotated

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.isa.declaration.extension import ExtensionDeclaration
from bedrock.vectorfp.declaration.instruction.collection import InstructionCollectionDeclaration


class ModuleDeclaration(DirectoryDeclaration):
    """The VECTORFP module: its `extension.yaml` and its instructions."""

    FILE = None

    extension: Annotated[ExtensionDeclaration, Child(".")]
    instructions: Annotated[InstructionCollectionDeclaration, Child("instructions")]
