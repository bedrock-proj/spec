"""`isa/extensions/VECTORFP/`: what VECTORFP adds there."""

from typing import Annotated

from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.vectorfp.declaration.instruction.collection import InstructionCollectionDeclaration


class ModuleDeclaration(DirectoryDeclaration):
    """What VECTORFP adds in its directory: its instructions. Its `extension.yaml` is read from the base module's list
    of extensions."""

    FILE = None

    instructions: Annotated[InstructionCollectionDeclaration, Child("instructions")]
