from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any, ClassVar, Self

from pydantic import BaseModel, ConfigDict, Field, PrivateAttr, model_validator

from bedrock.attachment import AttachedFile
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.key.name import NamesMixin

IDENTIFIER = re.compile(r"[A-Za-z0-9_]+")


class Entity(BaseModel, NamesMixin):
    """Something other declarations point at by path. It declares its own name.

    name is what documents show. identifier is what paths and references use; a name that is itself an identifier
    serves as both, so identifier is written only when the name is not one (a term, a format a document names in
    words). Its path is the path of the collection it is in, then /identity (or #identity inside a file). A
    declaration with a file of its own names its long prose in prose: each <name>.tex beside that file, in order
    (U-020). tbd marks something kept in the declarations but not yet part of the specification.
    """

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    identifier: str | None = Field(default=None, pattern=r"^[A-Za-z0-9_]+$")
    prose: list[AttachedFile] = []
    tbd: bool = False

    # The fields whose members are in member directories beside the declaration's file, not in the file.
    children: ClassVar[dict[str, DirectoryLayout]] = {}
    # The fields that name prose files: prose, and the prose that a kind shows in another place.
    prose_fields: ClassVar[tuple[str, ...]] = ("prose",)

    _path: str = PrivateAttr(default="")
    _prose_files: dict[str, tuple[str, ...]] = PrivateAttr(default_factory=dict)
    _file: str = PrivateAttr(default="")

    @property
    def prose_files(self) -> tuple[str, ...]:
        """The prose files prose names, relative to the spec root. The loader sets them."""
        return self.prose_files_of("prose")

    def prose_files_of(self, field: str) -> tuple[str, ...]:
        """The prose files that the prose field field names, relative to the spec root."""
        return self._prose_files.get(field, ())

    @property
    def named_prose_files(self) -> tuple[str, ...]:
        """Every prose file that a prose field of the declaration names."""
        return tuple(file for files in self._prose_files.values() for file in files)

    @property
    def source_file(self) -> str:
        """The declaration's own file, relative to the spec root; empty for an element inside a file. The loader sets
        it. Files beside the declaration, such as its Sail (U-018, U-019), are in the same directory.
        """
        return self._file

    @model_validator(mode="after")
    def _identity(self) -> Self:
        if self.identifier is None and not IDENTIFIER.fullmatch(self.name):
            raise ValueError(f"name {self.name!r} is not an identifier, so the declaration needs an identifier")
        return self

    @property
    def identity(self) -> str:
        """The identifier, or the name when it is itself one: the path fragment and the key."""
        return self.identifier if self.identifier is not None else self.name

    def names(self) -> tuple[str, ...]:
        """An entity goes by its identity."""
        return (self.identity,)

    @classmethod
    def select(cls, data: Any, parent: Any, context: Any, origin: str, relative: str) -> type[Entity]:
        """The type that validates data: this one, or a subtype the data and the parent pick."""
        return cls

    @classmethod
    def keyed(cls, key: str, body: Any) -> Any:
        """The data of an entity written under map key key in a collection that names its members by key: the key is
        its identity.
        """
        if not isinstance(body, dict):
            return body
        return {"identifier": key, **body} if "name" in body else {"name": key, **body}

    @property
    def path(self) -> str:
        if not self._path:
            raise RuntimeError(f"{type(self).__name__} has no path yet")
        return self._path


def spread_tbd(entities: Iterable[Entity]) -> None:
    """Marks every entity inside a tbd entity tbd as well: each one whose path continues the tbd path."""
    found = list(entities)
    marked = [entity.path for entity in found if entity.tbd]
    for entity in found:
        if not entity.tbd and any(entity.path.startswith((path + "/", path + "#", path + ".")) for path in marked):
            entity.tbd = True
