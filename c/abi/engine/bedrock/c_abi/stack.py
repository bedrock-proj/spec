"""The C stack: its pointer register, the size of one stack word, and the offset of the first stack argument from the
pointer at the entry of a callee.
"""

from __future__ import annotations

from pydantic import Field

from bedrock.entity import Entity
from bedrock.errors import LoadError
from bedrock.loader.context import LoadContext
from bedrock.loader.kind import DeclarationKind
from bedrock.ref import Ref
from bedrock.register import Register
from bedrock.size import Size


class Stack(Entity):
    """pointer is the stack pointer. Between call boundaries it is a multiple of word, and the stack figures show one
    word per row. The first stack argument is at the pointer plus first_argument bytes at the entry of a callee.
    """

    description: str
    pointer: Ref[Register]
    word: Ref[Size]
    first_argument: int = Field(gt=0)

    @property
    def word_bytes(self) -> int:
        """The bytes of one stack word. Needs resolved references."""
        return self.word.get().bytes


class StackKind(DeclarationKind[object, Stack]):
    def check(self, context: LoadContext, owner: object, stack: Stack) -> None:
        if stack.first_argument % stack.word_bytes:
            raise LoadError(
                f"{stack.path}: the first stack argument at {stack.first_argument} is not at a whole stack word"
            )


STACK = StackKind("stack", "stack.yaml", Stack)
