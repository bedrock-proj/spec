"""LaTeX math written without its `$` delimiters."""

from typing import Self

# pylatexenc ships no types; this file and latex_string.py are the places the engine calls it.
from pylatexenc.latexwalker import (  # pyright: ignore[reportMissingTypeStubs]
    LatexMathNode,
    LatexWalker,
    LatexWalkerParseError,
)

from bedrock.declaration.string import DeclarationString


class LatexMathString(DeclarationString):
    """The source of one LaTeX math formula, without `$`. Reading it checks that it is one formula and that its groups
    close."""

    __slots__ = ()

    @classmethod
    def _parse(cls, text: str) -> Self:
        try:
            nodes, _, _ = LatexWalker(f"${text}$", tolerant_parsing=False).get_latex_nodes()  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
        except LatexWalkerParseError as error:
            raise ValueError(f"not LaTeX math: {error}") from error
        # A `$` inside the text closes the formula early: more than one node, or `$$` delimiters around the whole.
        if (
            len(nodes) != 1  # pyright: ignore[reportUnknownArgumentType]
            or not isinstance(nodes[0], LatexMathNode)
            or nodes[0].delimiters != ("$", "$")  # pyright: ignore[reportUnknownMemberType]
        ):
            raise ValueError(f"not one formula: {text!r}")
        return cls(text)
