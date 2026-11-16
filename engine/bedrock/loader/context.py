from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError
from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

from bedrock.errors import LoadError
from bedrock.key.scope import CollectionScope, KeyScope, KeySpace
from bedrock.loader.family import Family
from bedrock.loader.registry import Registry

M = TypeVar("M", bound=BaseModel)


@dataclass
class LoadContext:
    """What one load shares: the spec root, the path registry, the key spaces and the families owners extend.

    visible maps an owner path to the owner paths its declarations may point into and whose family members it sees.
    """

    root: Path
    registry: Registry = field(default_factory=Registry)
    spaces: dict[tuple[type[KeyScope], str | None, str], KeySpace] = field(default_factory=dict)
    families: dict[type, Family[Any]] = field(default_factory=dict)
    visible: Callable[[str], set[str]] = lambda origin: {origin}
    additions: list[Any] = field(default_factory=list)
    # Members another owner added to a collection that are not entities: id(member) -> the adding owner.
    added: dict[int, str] = field(default_factory=dict)

    def exists(self, relative: str) -> bool:
        return (self.root / relative).is_file()

    def read(self, relative: str) -> Any:
        try:
            return YAML(typ="safe", pure=True).load(self.root / relative)
        except (OSError, YAMLError) as error:
            raise LoadError(f"{relative}: {error}") from None

    def validate(self, model: type[M], data: Any, relative: str, origin: str) -> M:
        """Validation sees the families visible to origin."""
        try:
            return model.model_validate(data, context={"load": self, "origin": origin})
        except ValidationError as error:
            raise LoadError(f"{relative}: {error}") from None

    def space(self, scope: type[KeyScope], owner: str | None, noun: str) -> KeySpace:
        key = (scope, owner, noun)
        if key not in self.spaces:
            if scope is CollectionScope:
                name = f"{owner} {noun}"
            else:
                name = scope.__name__ if owner is None else f"{scope.__name__}[{owner}]"
            self.spaces[key] = KeySpace(name)
        return self.spaces[key]

    def family(self, root: type) -> Family[Any]:
        if root not in self.families:
            self.families[root] = Family(root.__name__)
        return self.families[root]

    def visible_members(self, root: type, origin: str) -> dict[Any, Any]:
        return self.family(root).visible(self.visible(origin))
