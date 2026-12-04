from __future__ import annotations

from collections.abc import Callable, Hashable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, TypeVar

from pydantic import BaseModel, GetCoreSchemaHandler, ValidationError, ValidationInfo, create_model
from pydantic_core import core_schema
from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

from bedrock.errors import LoadError
from bedrock.key.scope import CollectionScope, KeyScope, KeySpace
from bedrock.loader.family import Family
from bedrock.loader.registry import Registry
from bedrock.schema_extension import SchemaExtension

M = TypeVar("M", bound=BaseModel)


def read_yaml(root: Path, relative: str) -> Any:
    """The data of the YAML file relative to root."""
    try:
        return YAML(typ="safe").load(root / relative)
    except (OSError, YAMLError) as error:
        raise LoadError(f"{relative}: {error}") from None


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
    _extended: dict[Any, Any] = field(default_factory=dict)

    def exists(self, relative: str) -> bool:
        return (self.root / relative).is_file()

    def read(self, relative: str) -> Any:
        return read_yaml(self.root, relative)

    def validate(self, model: type[M], data: Any, relative: str, origin: str) -> M:
        """Validation sees origin's visible families; the model takes the fields its visible owners add."""
        try:
            return self.extended(model, origin).model_validate(data, context=Validation(self, origin))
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

    def extended(self, model: type[M], origin: str) -> type[M]:
        """model with the fields the owners visible to origin add to it or to a type it derives from."""
        extensions = {
            id(extension): extension
            for extension in self.visible_members(SchemaExtension, origin).values()
            if issubclass(model, extension.target)
        }
        if not extensions:
            return model
        key = (model, frozenset(extensions))
        if key not in self._extended:
            fields: dict[str, Any] = {
                name: (annotation, ...)
                for extension in extensions.values()
                for name, annotation in extension.fields.items()
            }
            self._extended[key] = create_model(model.__name__, __base__=model, __module__=model.__module__, **fields)
        extended: type[M] = self._extended[key]
        return extended

    def family(self, root: type) -> Family[Any]:
        if root not in self.families:
            self.families[root] = Family(root.__name__)
        return self.families[root]

    def visible_members(self, root: type, origin: str) -> dict[Any, Any]:
        return self.family(root).visible(self.visible(origin))

    def member(self, root: type, key: Hashable, origin: str, what: str) -> Any:
        """The member of root's family under key that origin sees. what starts the error and says what key names (an
        EA form kind), after the file or path that writes key when the caller has one.
        """
        members = self.visible_members(root, origin)
        if key not in members:
            seen = ", ".join(sorted(_key_text(found) for found in members))
            raise LoadError(f"{what} {_key_text(key)!r} is not one of {seen}")
        return members[key]


def _key_text(key: Hashable) -> str:
    """A family key as an error writes it; a key of several parts (an operand's place and kind) joins them."""
    return " ".join(map(str, key)) if isinstance(key, tuple) else str(key)


@dataclass(frozen=True)
class Validation:
    """The context a load validates a declaration with: the load and the path of the owner that declares it."""

    load: LoadContext
    origin: str

    def extended[N: BaseModel](self, model: type[N]) -> type[N]:
        return self.load.extended(model, self.origin)


def validation(info: ValidationInfo) -> Validation | None:
    """The load's validation context, or None when the model is validated outside a load."""
    return info.context if isinstance(info.context, Validation) else None


@dataclass(frozen=True)
class FamilyMember:
    """The type of a declaration field that names a member of root's family by its key: validation makes the name
    the member that the declaring owner sees, and rejects a name it does not see. what says what the name names.
    """

    root: type
    what: str

    def __get_pydantic_core_schema__(self, source: Any, handler: GetCoreSchemaHandler) -> core_schema.CoreSchema:
        def resolve(name: str, info: ValidationInfo) -> Any:
            context = validation(info)
            if context is None:
                raise ValueError(f"{self.what} {name!r} is found among the members a load sees")
            try:
                return context.load.member(self.root, name, context.origin, self.what)
            except LoadError as error:
                raise ValueError(str(error)) from None

        return core_schema.with_info_after_validator_function(resolve, core_schema.str_schema())
