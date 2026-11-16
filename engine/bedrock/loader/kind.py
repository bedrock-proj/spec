from __future__ import annotations

import importlib
from abc import ABC, abstractmethod
from typing import Any, TypeVar

from bedrock.errors import LoadError
from bedrock.loader.context import LoadContext

Owner = TypeVar("Owner")


class Kind[Owner](ABC):
    """One declaration kind. It loads its slot of an owner and checks it after references are resolved."""

    slot: str

    @abstractmethod
    def load(self, context: LoadContext, owner: Owner) -> object | None:
        """None when the owner has no declaration of this kind."""

    def check(self, context: LoadContext, owner: Owner, content: Any) -> None:  # noqa: B027
        """Checks that need resolved references, and key space registration."""


def load_kind(module: str) -> Kind[Any]:
    """A kind module exports KIND."""
    kind = getattr(importlib.import_module(module), "KIND", None)
    if not isinstance(kind, Kind):
        raise LoadError(f"{module}: module does not define KIND")
    return kind
