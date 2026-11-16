from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError
from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

from bedrock.errors import LoadError
from bedrock.key.space import KeySpaces
from bedrock.loader.registry import Registry

M = TypeVar("M", bound=BaseModel)


@dataclass
class LoadContext:
    """What one load shares: the spec root, the path registry and the named key spaces."""

    root: Path
    registry: Registry = field(default_factory=Registry)
    spaces: KeySpaces = field(default_factory=KeySpaces)

    def exists(self, relative: str) -> bool:
        return (self.root / relative).is_file()

    def files(self, directory: str) -> list[str]:
        """The YAML files directly in a directory, by name."""
        return sorted(f"{directory}/{path.name}" for path in (self.root / directory).glob("*.yaml"))

    def read(self, relative: str) -> Any:
        try:
            return YAML(typ="safe", pure=True).load(self.root / relative)
        except (OSError, YAMLError) as error:
            raise LoadError(f"{relative}: {error}") from None

    def validate(self, model: type[M], data: Any, relative: str) -> M:
        try:
            return model.model_validate(data)
        except ValidationError as error:
            raise LoadError(f"{relative}: {error}") from None
