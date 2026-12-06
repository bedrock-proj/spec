"""Text written as LaTeX source."""

from typing import Self

from pydantic import GetCoreSchemaHandler
from pydantic_core import CoreSchema, core_schema

# pylatexenc ships no types; this file and latex_math_string.py are the places the engine calls it.
from pylatexenc.latexwalker import (  # pyright: ignore[reportMissingTypeStubs]
    LatexWalker,
    LatexWalkerParseError,
)


class LatexString(str):
    """LaTeX source text. Reading it checks that its groups, math and environments close."""

    __slots__ = ()

    @classmethod
    def __get_pydantic_core_schema__(cls, source: object, handler: GetCoreSchemaHandler) -> CoreSchema:
        return core_schema.no_info_after_validator_function(cls._parse, core_schema.str_schema())

    @classmethod
    def _parse(cls, text: str) -> Self:
        try:
            LatexWalker(text, tolerant_parsing=False).get_latex_nodes()  # pyright: ignore[reportUnknownMemberType]
        except LatexWalkerParseError as error:
            raise ValueError(f"not LaTeX: {error}") from error
        return cls(text)
