"""The C stack: the bytes of one stack word, and the offset of the first stack argument from SP at the entry of a
callee.
"""

from __future__ import annotations

from typing import Self

from pydantic import Field, model_validator

from bedrock.entity import Entity
from bedrock.loader.kind import DeclarationKind


class Stack(Entity):
    """Between call boundaries SP is a multiple of word, and the stack figures show one word per row. The first stack
    argument is at SP plus first_argument at the entry of a callee.
    """

    description: str
    word: int = Field(gt=0)
    first_argument: int = Field(gt=0)

    @model_validator(mode="after")
    def _words(self) -> Self:
        if self.first_argument % self.word:
            raise ValueError(f"the first stack argument at {self.first_argument} is not at a whole stack word")
        return self


STACK = DeclarationKind("stack", "stack.yaml", Stack)
