"""The base of every model that reads a part of a declaration file."""

import warnings
from pathlib import Path
from typing import cast

from pydantic import BaseModel, ConfigDict
from ruamel.yaml import YAML

# YAML has a `register` key (a slot that saves a register). Pydantic warns that the field hides `register`, which the
# model's metaclass (ABCMeta) gives every class; an instance still reads the field, so this one warning is noise.
warnings.filterwarnings(
    "ignore",
    message=r'Field name "register" in "\w+" shadows an attribute in parent "\w+"',
    category=UserWarning,
)


def _read_yaml(path: Path) -> object:
    # ruamel.yaml leaves `load` unannotated; this is the one place the engine calls it.
    return cast(object, YAML(typ="safe", pure=True).load(path))  # pyright: ignore[reportUnknownMemberType]


class Declaration(BaseModel):
    """A part of a declaration file. It is frozen, takes no coercion, and rejects a key it does not name."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


# A function rather than a method: a model then has no name of its own besides pydantic's `model_*`, so any YAML key
# (C ABI `memory_order` has `load`) can be a field.
def load[DeclarationT: Declaration](declaration: type[DeclarationT], path: Path) -> DeclarationT:
    """Read the YAML file at `path` as `declaration`."""
    return declaration.model_validate(_read_yaml(path))
