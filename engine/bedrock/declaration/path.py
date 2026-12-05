"""Path: the address of a declaration, and of a name inside it after `#`."""

import re
from dataclasses import dataclass
from typing import Self

from pydantic import GetCoreSchemaHandler
from pydantic_core import CoreSchema, core_schema

_NAME = r"[A-Za-z0-9_]+"
_SYNTAX = re.compile(rf"{_NAME}(?:/{_NAME})*(?:#{_NAME}(?:\.{_NAME})*)?")


@dataclass(frozen=True)
class Path:
    """`declaration_parts` holds the parts before `#`. `inner_names` holds the names after `#`, outermost first."""

    declaration_parts: tuple[str, ...]
    inner_names: tuple[str, ...] = ()

    @classmethod
    def parse(cls, text: str) -> Self:
        if _SYNTAX.fullmatch(text) is None:
            raise ValueError(f"{text!r} is not a path")
        declaration, _, inner = text.partition("#")
        return cls(tuple(declaration.split("/")), tuple(inner.split(".")) if inner else ())

    def __str__(self) -> str:
        declaration = "/".join(self.declaration_parts)
        return f"{declaration}#{'.'.join(self.inner_names)}" if self.inner_names else declaration

    @classmethod
    def __get_pydantic_core_schema__(cls, source: object, handler: GetCoreSchemaHandler) -> CoreSchema:
        return core_schema.no_info_after_validator_function(cls.parse, core_schema.str_schema(strict=True))
