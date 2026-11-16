from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any, TypeVar, get_args

from pydantic import GetCoreSchemaHandler
from pydantic_core import core_schema

from bedrock.entity import Entity
from bedrock.errors import LoadError

if TYPE_CHECKING:
    from bedrock.loader.registry import Registry

PATH = re.compile(r"[a-z0-9_]+(?:/[A-Za-z0-9_]+)+(?:#[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*)?")

E = TypeVar("E", bound=Entity)


class Ref[E: Entity]:
    """A single path. The type argument says what it points at; the loader resolves the target."""

    __slots__ = ("path", "target", "_value")

    def __init__(self, path: str, target: type[Entity]) -> None:
        self.path = path
        self.target = target
        self._value: Entity | None = None

    def get(self) -> E:
        if self._value is None:
            raise RuntimeError(f"reference {self.path} is not resolved")
        return self._value  # type: ignore[return-value]

    def resolve(self, registry: Registry) -> None:
        found = registry.get(self.path)
        if found is None:
            raise LoadError(f"{self.path}: no declaration at this path")
        if not isinstance(found, self.target):
            raise LoadError(f"{self.path}: expected {self.target.__name__}, found {type(found).__name__}")
        self._value = found

    def __repr__(self) -> str:
        return f"Ref<{self.target.__name__}>({self.path})"

    @classmethod
    def __get_pydantic_core_schema__(cls, source: Any, handler: GetCoreSchemaHandler) -> core_schema.CoreSchema:
        arguments = get_args(source)
        target = arguments[0] if arguments else Entity
        # A parametrized pydantic model (ValueTable[Any]) is checked as its generic origin.
        target = getattr(target, "__pydantic_generic_metadata__", {}).get("origin") or target

        def make(path: str) -> Ref[Any]:
            if not PATH.fullmatch(path):
                raise ValueError(f"not a path: {path!r}")
            return cls(path, target)

        return core_schema.no_info_after_validator_function(make, core_schema.str_schema())
