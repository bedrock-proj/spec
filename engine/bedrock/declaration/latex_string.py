"""Text written as LaTeX source."""

from typing import Self

# pylatexenc ships no types; this file and latex_math_string.py are the places the engine calls it.
from pylatexenc.latexwalker import (  # pyright: ignore[reportMissingTypeStubs]
    LatexWalker,
    LatexWalkerParseError,
)

from bedrock.declaration.string import DeclarationString


class LatexString(DeclarationString):
    """LaTeX source text. Reading it checks that its groups, math and environments close."""

    __slots__ = ()

    @classmethod
    def _parse(cls, text: str) -> Self:
        try:
            LatexWalker(text, tolerant_parsing=False).get_latex_nodes()  # pyright: ignore[reportUnknownMemberType]
        except LatexWalkerParseError as error:
            raise ValueError(f"not LaTeX: {error}") from error
        return cls(text)
