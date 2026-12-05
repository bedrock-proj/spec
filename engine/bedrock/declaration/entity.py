"""Abstract Entity base model with architectural identity, bound path, and prose files."""

from __future__ import annotations

from abc import ABC
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, PrivateAttr, model_validator

from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path, is_identifier
from bedrock.declaration.prose import ProseRef
from bedrock.declaration.tex_text import TexText


class Entity(BaseModel, ABC):
    """Base type for every addressable YAML declaration addressed by path (U-043, U-044, U-056)."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    identifier: str | None = None
    description: TexText | None = None
    prose: tuple[str, ...] = ()
    tbd: bool = False

    _path: Path | None = PrivateAttr(default=None)
    _source_file: str | None = PrivateAttr(default=None)
    _owner_path: Path | None = PrivateAttr(default=None)
    _prose_refs: tuple[ProseRef, ...] = PrivateAttr(default=())

    @model_validator(mode="after")
    def _validate_identity(self) -> Self:
        if self.identifier is not None:
            if not is_identifier(self.identifier):
                raise ValueError(f"identifier {self.identifier!r} must match [A-Za-z0-9_]+")
        elif not is_identifier(self.name):
            raise ValueError(f"name {self.name!r} is not a valid identifier; declare an identifier field")
        return self

    @property
    def identity(self) -> str:
        """The identifier segment used in declaration paths."""
        return self.identifier if self.identifier is not None else self.name

    @property
    def path(self) -> Path:
        if self._path is None:
            raise LoadError(f"{type(self).__name__} {self.identity!r} has no bound path")
        return self._path

    @property
    def source_file(self) -> str:
        if self._source_file is None:
            raise LoadError(f"{type(self).__name__} {self.identity!r} has no bound source file")
        return self._source_file

    @property
    def owner_path(self) -> Path:
        if self._owner_path is None:
            raise LoadError(f"{type(self).__name__} {self.identity!r} has no bound owner path")
        return self._owner_path

    @property
    def prose_files(self) -> tuple[ProseRef, ...]:
        return self._prose_refs

    @property
    def display_name(self) -> str:
        """Reader-facing name shown in rendered specifications."""
        return self.name

    @property
    def is_architectural_name(self) -> bool:
        """True when readers see `display_name` as an exact architectural identifier (U-043, U-211)."""
        return False

    def bind_location(
        self,
        path: Path,
        source_file: str,
        owner_path: Path,
        prose_refs: tuple[ProseRef, ...] = (),
    ) -> None:
        """Bind declaration address, source file, owning unit/spec path, and resolved prose files."""
        self._path = path
        self._source_file = source_file
        self._owner_path = owner_path
        self._prose_refs = prose_refs
