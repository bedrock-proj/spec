from __future__ import annotations

import re
import types
from typing import TYPE_CHECKING, Any, TypeVar, Union, get_args, get_origin

from pydantic import GetCoreSchemaHandler
from pydantic_core import core_schema

from bedrock.entity import Entity
from bedrock.errors import LoadError

if TYPE_CHECKING:
    from bedrock.loader.registry import Registry

PATH = re.compile(r"[a-z0-9_]+(?:/[A-Za-z0-9_]+)+(?:#[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*)?")

E = TypeVar("E", bound=Entity)


class Ref[E: Entity]:
    """A single path. The type argument says what it points at, one type or a union of types; the loader resolves the
    target.
    """

    __slots__ = ("path", "target", "_value")

    def __init__(self, path: str, target: tuple[type[Entity], ...]) -> None:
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
            raise LoadError(f"{self.path}: expected {self._names()}, found {type(found).__name__}")
        self._value = found

    def _names(self) -> str:
        return " or ".join(target.__name__ for target in self.target)

    def __repr__(self) -> str:
        return f"Ref<{self._names()}>({self.path})"

    @classmethod
    def __get_pydantic_core_schema__(cls, source: Any, handler: GetCoreSchemaHandler) -> core_schema.CoreSchema:
        arguments = get_args(source)
        argument = arguments[0] if arguments else Entity
        members = get_args(argument) if get_origin(argument) in (Union, types.UnionType) else (argument,)
        # A parametrized pydantic model (ValueTable[Any]) is checked as its generic origin.
        targets = tuple(
            getattr(member, "__pydantic_generic_metadata__", {}).get("origin") or member for member in members
        )

        def make(path: str) -> Ref[Any]:
            if not PATH.fullmatch(path):
                raise ValueError(f"not a path: {path!r}")
            return cls(path, targets)

        return core_schema.no_info_after_validator_function(make, core_schema.str_schema())
