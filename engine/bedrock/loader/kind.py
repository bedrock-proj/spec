"""Declaration kinds: what an owner has of each kind and the checks that need resolved references."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import PurePosixPath
from typing import Any, Protocol

from bedrock.collection import Collection
from bedrock.collection.layout.directory import DirectoryLayout
from bedrock.entity import Entity
from bedrock.loader.context import LoadContext
from bedrock.loader.element import Addition, load_directory, load_element, member_type
from bedrock.path import child_path


class Owner(Protocol):
    """What declarations are loaded under: its path and the directory of its files."""

    @property
    def path(self) -> str: ...

    @property
    def root(self) -> str: ...


class Kind[O: Owner, C](ABC):
    """One declaration kind: what an owner has of it and the checks that need resolved references."""

    name: str

    @abstractmethod
    def load(self, context: LoadContext, owner: O) -> C | None:
        """None when the owner has no declaration of this kind."""

    def check(self, context: LoadContext, owner: O, content: C) -> None:  # noqa: B027
        """Checks that need resolved references."""


class DeclarationKind[O: Owner, E: Entity](Kind[O, E]):
    """One named declaration an owner has at most once, in file. Its path is <owner path>/<declared name>, or
    <owner path>/<concept>/<declared name> when it belongs to a concept of the owner (event/frame.yaml). The file can
    add to another owner's declaration instead (augments: <path>); the owner then has none of its own.
    """

    def __init__(self, name: str, file: str, element: type[E], concept: str | None = None) -> None:
        self.name = name
        self.file = file
        self.element = element
        self.concept = concept

    def load(self, context: LoadContext, owner: O) -> E | None:
        relative = f"{owner.root}/{self.file}"
        if not context.exists(relative):
            return None
        directory = str(PurePosixPath(relative).parent)
        collection = child_path(owner.path, self.concept) if self.concept else owner.path
        element = load_element(
            context, self.element, context.read(relative), relative, directory, collection, owner, owner.path
        )
        if isinstance(element, Addition):
            context.additions.append(element)
            return None
        return element


class CollectionKind[O: Owner, E: Entity](Kind[O, Collection[Any, E]]):
    """A collection of an owner, in member directories. Its path is <owner path>/<name>.

    annotation is the collection type Collection[K, E]; it names the members' keys.
    """

    def __init__(self, name: str, layout: DirectoryLayout, annotation: Any) -> None:
        self.name = name
        self.layout = layout
        self.annotation = annotation

    def load(self, context: LoadContext, owner: O) -> Collection[Any, E] | None:
        if not context.exists(self.layout.listing_file(owner.root)):
            return None
        return load_directory(
            context,
            self.layout,
            owner.root,
            member_type(self.annotation),
            child_path(owner.path, self.name),
            owner,
            owner.path,
        )
