from __future__ import annotations

import importlib
from pathlib import PurePosixPath
from types import ModuleType
from typing import TYPE_CHECKING, Any

from pydantic import PrivateAttr

from bedrock.entity import Entity
from bedrock.loader.kind import Kind
from bedrock.loader.registry import Registry
from bedrock.ref import Ref

if TYPE_CHECKING:
    # The CPUID modules reach the unit's scopes, so the ISA loader rebuilds Unit once CpuidField exists.
    from bedrock.cpuid.field import CpuidField


class Unit(Entity):
    """The base ISA or one extension. Each kind it has puts its content under that kind."""

    description: str | None = None
    depends: list[Ref[Unit]] = []
    # The extension's availability bit in the CPUID extension directory (manual 16.6); the base has none.
    availability: Ref[CpuidField] | None = None

    _root: str = PrivateAttr(default="")
    _contents: dict[Kind[Any, Any], Any] = PrivateAttr(default_factory=dict)

    @property
    def root(self) -> str:
        """The directory of this unit's files (isa for the base)."""
        return self._root

    def content[C](self, kind: Kind[Unit, C]) -> C | None:
        return self._contents.get(kind)

    def contents(self) -> list[tuple[Kind[Unit, Any], Any]]:
        return list(self._contents.items())

    def dependencies(self) -> list[Unit]:
        """The units this one depends on, directly or through another, in breadth-first order. Needs resolved
        depends.
        """
        found: list[Unit] = []
        seen = {self.path}
        pending: list[Unit] = [self]
        while pending:
            for dependency in pending.pop(0).depends:
                unit = dependency.get()
                if unit.path not in seen:
                    seen.add(unit.path)
                    found.append(unit)
                    pending.append(unit)
        return found

    def engine_module(self, part: str) -> ModuleType | None:
        """The module bedrock.<the unit's directory>.<part> of the unit's engine (U-033); None when the engine has no
        such module. A module that the engine has but whose own imports fail raises.
        """
        name = f"bedrock.{PurePosixPath(self.root).name}.{part}"
        try:
            return importlib.import_module(name)
        except ModuleNotFoundError as error:
            if error.name is not None and (name == error.name or name.startswith(f"{error.name}.")):
                return None
            raise


def extensions(registry: Registry) -> list[Unit]:
    """The units with an availability bit, in the order they were read."""
    return [entity for entity in registry if isinstance(entity, Unit) and entity.availability is not None]
