"""`<kind>.yaml` beside the item directories: a list file."""

from collections.abc import Sequence
from typing import Self, cast

from pydantic import model_validator

from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.list_collection import repeated_items


class DirectoryCollectionDeclaration(DirectoryDeclaration):
    """The names of the item directories, in order. Each name is the item's definition name."""

    names: Sequence[str]

    @model_validator(mode="before")
    @classmethod
    def _wrap(cls, data: object) -> object:
        # YAML writes the list itself; keyword construction hands over `names`.
        return {"names": cast(object, data)} if isinstance(data, list) else data

    @model_validator(mode="after")
    def _distinct(self) -> Self:
        repeated = repeated_items(self.names)
        if repeated:
            raise ValueError(f"names written twice: {repeated}")
        return self
