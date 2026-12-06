"""Text written in the assembly language."""

from typing import Self

from pydantic import GetCoreSchemaHandler
from pydantic_core import CoreSchema, core_schema


class AssemblyString(str):
    """Assembly source text: one or more statements. Reading it keeps the text; nothing parses its instructions yet."""

    __slots__ = ()

    @classmethod
    def __get_pydantic_core_schema__(cls, source: object, handler: GetCoreSchemaHandler) -> CoreSchema:
        return core_schema.no_info_after_validator_function(cls._wrap, core_schema.str_schema())

    @classmethod
    def _wrap(cls, text: str) -> Self:
        return cls(text)
