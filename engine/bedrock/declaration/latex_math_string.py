"""LaTeX math written without its `$` delimiters."""

from typing import Self

from pydantic import GetCoreSchemaHandler
from pydantic_core import CoreSchema, core_schema

# pylatexenc ships no types; this file and latex_string.py are the places the engine calls it.
from pylatexenc.latexwalker import (  # pyright: ignore[reportMissingTypeStubs]
    LatexMathNode,
    LatexWalker,
    LatexWalkerParseError,
)


class LatexMathString(str):
    """The source of one LaTeX math formula, without `$`. Reading it checks that it is one formula and that its groups
    close."""

    __slots__ = ()

    @classmethod
    def __get_pydantic_core_schema__(cls, source: object, handler: GetCoreSchemaHandler) -> CoreSchema:
        return core_schema.no_info_after_validator_function(cls._parse, core_schema.str_schema())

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
