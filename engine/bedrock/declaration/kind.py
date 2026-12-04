"""Declaration kind descriptor tying a collection directory or fixed file to its Entity model."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from bedrock.declaration.entity import Entity
from bedrock.declaration.key import Key
from bedrock.declaration.key.name import Name


def default_key(entity: Entity) -> Name:
    """Default element key derived from the entity's identifier."""
    return Name(entity.identity)


@dataclass(frozen=True)
class Kind[E: Entity]:
    """Declaration kind descriptor (`<plural>/<noun>.yaml` collection or fixed `<file>`)."""

    model: type[E]
    plural: str | None = None
    noun: str | None = None
    file: str | None = None
    path_segment: str | None = None
    required: bool = False
    key_of: Callable[[E], Key[Any]] = default_key

    def __post_init__(self) -> None:
        has_collection = self.plural is not None or self.noun is not None
        if has_collection == (self.file is not None):
            raise ValueError("Kind must specify either (plural and noun) or file, not both")
        if has_collection and (not self.plural or not self.noun):
            raise ValueError("collection Kind requires both plural and noun")

    @property
    def is_collection(self) -> bool:
        return self.file is None

    def collection_segment(self) -> str:
        """Return the path segment under owner_path holding this collection."""
        if self.path_segment is not None:
            return self.path_segment
        assert self.plural is not None
        return self.plural

    def listing_file(self, directory: str) -> str:
        """Return the listing file path (`<dir>/<plural>/<noun>.yaml`) relative to spec root."""
        assert self.plural is not None and self.noun is not None
        return f"{directory}/{self.plural}/{self.noun}.yaml"

    def member_file(self, directory: str, member: str) -> tuple[str, str]:
        """Return `(member_dir, member_file)` relative to spec root for one listed member."""
        assert self.plural is not None and self.noun is not None
        member_dir = f"{directory}/{self.plural}/{member}"
        return member_dir, f"{member_dir}/{self.noun}.yaml"

    def fixed_file(self, directory: str) -> str:
        """Return `<dir>/<file>` relative to spec root for a single fixed declaration."""
        assert self.file is not None
        return f"{directory}/{self.file}"
