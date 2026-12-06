"""Text a declaration reads from a YAML string, as a type of its own."""

from typing import Self

from pydantic import GetCoreSchemaHandler
from pydantic_core import CoreSchema, core_schema


class DeclarationString(str):
    """A YAML string read as a type of its own. Reading it keeps the text; a subclass that checks the text overrides
    `_parse`."""

    __slots__ = ()

    @classmethod
    def __get_pydantic_core_schema__(cls, source: object, handler: GetCoreSchemaHandler) -> CoreSchema:
        return core_schema.no_info_after_validator_function(cls._parse, core_schema.str_schema())

    @classmethod
    def _parse(cls, text: str) -> Self:
        return cls(text)
