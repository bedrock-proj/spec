from __future__ import annotations

from typing import Any, TypeVar

from pydantic import GetCoreSchemaHandler
from pydantic_core import core_schema

from bedrock.path import is_identifier

T = TypeVar("T")


class LocalName[T]:
    """A name inside the same declaration. The declaring kind resolves it."""

    __slots__ = ("name", "_value")

    def __init__(self, name: str) -> None:
        self.name = name
        self._value: object | None = None

    def bind(self, value: T) -> None:
        self._value = value

    def get(self) -> T:
        if self._value is None:
            raise RuntimeError(f"local name {self.name} is not resolved")
        return self._value  # type: ignore[return-value]

    def __repr__(self) -> str:
        return f"LocalName({self.name})"

    @classmethod
    def __get_pydantic_core_schema__(cls, source: Any, handler: GetCoreSchemaHandler) -> core_schema.CoreSchema:
        def make(name: str) -> LocalName[Any]:
            if not is_identifier(name):
                raise ValueError(f"not a local name: {name!r}")
            return cls(name)

        return core_schema.no_info_after_validator_function(make, core_schema.str_schema())
