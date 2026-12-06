"""`registers/`: how a call treats the registers."""

from typing import Annotated

from bedrock.c_abi.declaration.registers.preservation import RegisterPreservationDeclaration
from bedrock.c_abi.declaration.registers.return_ import RegisterReturnDeclaration
from bedrock.declaration.child import Child
from bedrock.declaration.directory import DirectoryDeclaration


class CallRegistersDeclaration(DirectoryDeclaration):
    """Which registers a call preserves and which carry its result."""

    FILE = None

    preservation: Annotated[RegisterPreservationDeclaration, Child(".")]
    return_: Annotated[RegisterReturnDeclaration, Child(".")]
