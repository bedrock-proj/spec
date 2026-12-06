"""`group.yaml` in a base register group directory, with the registers listed beside it."""

from typing import Annotated

from bedrock.declaration.child import Child
from bedrock.isa.declaration.register.collection import RegisterCollectionDeclaration
from bedrock.isa.declaration.register.group import RegisterGroupDeclaration


class RegisterGroupDirectoryDeclaration(RegisterGroupDeclaration):
    """A register group of the base module and its registers."""

    registers: Annotated[RegisterCollectionDeclaration, Child(".")]
