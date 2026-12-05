"""`Unit` declarations for base ISA and extension modules (`base.yaml`, `extension.yaml`, D5, Q9)."""

from __future__ import annotations

from collections import deque
from pathlib import PurePosixPath
from typing import Self

from pydantic import model_validator

from bedrock.cpuid.field.predicate import PredicateField
from bedrock.declaration.entity import Entity
from bedrock.declaration.reference import Ref
from bedrock.size import Size


class Unit(Entity):
    """Base ISA (`isa/base.yaml`) or extension (`isa/extensions/<ext>/extension.yaml`)."""

    depends: tuple[Ref[Unit], ...] = ()
    availability: Ref[PredicateField] | None = None
    word: Ref[Size] | None = None

    @model_validator(mode="after")
    def _validate_role_fields(self) -> Self:
        if self.availability is None:
            if self.depends:
                raise ValueError(f"base unit {self.name!r} cannot declare depends")
            if self.word is None:
                raise ValueError(f"base unit {self.name!r} must declare architectural word size")
        elif self.word is not None:
            raise ValueError(f"extension unit {self.name!r} cannot override base word size")
        return self

    @property
    def is_architectural_name(self) -> bool:
        return True

    @property
    def is_base(self) -> bool:
        return self.availability is None

    @property
    def root_dir(self) -> str:
        """POSIX directory relative to spec root owning this unit."""
        return PurePosixPath(self.source_file).parent.as_posix()

    @property
    def package_name(self) -> str:
        """Python extension directory stem (e.g., `'fp'`, `'vector'`)."""
        return PurePosixPath(self.source_file).parent.name

    def dependencies(self) -> tuple[Unit, ...]:
        """Return transitive `depends` units in breadth-first dependency order."""
        found: list[Unit] = []
        seen = {self.path}
        queue: deque[Unit] = deque([self])
        while queue:
            current = queue.popleft()
            for dep in current.depends:
                target = dep.target
                if target.path not in seen:
                    seen.add(target.path)
                    found.append(target)
                    queue.append(target)
        return tuple(found)
