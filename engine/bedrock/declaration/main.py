"""The base of every model that reads a part of a declaration file."""

from pathlib import Path
from typing import cast

from pydantic import BaseModel, ConfigDict
from ruamel.yaml import YAML

from bedrock.declaration.reference_text import SpecificationReferenceText


def read_yaml(path: Path) -> object:
    """The YAML file at `path` as plain data, with `!ref` values as `SpecificationReferenceText`."""
    yaml = YAML(typ="safe", pure=True)
    yaml.register_class(SpecificationReferenceText)  # pyright: ignore[reportUnknownMemberType]
    # ruamel.yaml leaves `load` unannotated; this is the one place the engine calls it.
    return cast(object, yaml.load(path))  # pyright: ignore[reportUnknownMemberType]


class Declaration(BaseModel):
    """A part of a declaration file. It is frozen, takes no coercion, and rejects a key it does not name."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


# A function rather than a method: a model then has no name of its own besides pydantic's `model_*`, so a YAML key
# (C ABI `memory_order` has `load`) can be a field. The exception is a name of the model's metaclass: pydantic looks a
# field's default up on the class, finds the metaclass attribute, and takes it as the default. A field for the key
# `register` (ABCMeta.register) is therefore `register_` with the alias `register`.
def load[DeclarationT: Declaration](declaration: type[DeclarationT], path: Path) -> DeclarationT:
    """Read the YAML file at `path` as `declaration`."""
    return validate(declaration, read_yaml(path))


def validate[DeclarationT: Declaration](declaration: type[DeclarationT], data: object) -> DeclarationT:
    """Validate `data` as `declaration`, with a context of its own that the checks of one file share."""
    return declaration.model_validate(data, context={})
