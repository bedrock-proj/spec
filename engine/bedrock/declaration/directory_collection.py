"""`<kind>.yaml` beside the item directories: a list file."""

from collections.abc import Sequence
from typing import Self, cast

from pydantic import model_validator

from bedrock.declaration.main import Declaration


class DirectoryCollectionDeclaration(Declaration):
    """The names of the item directories, in order. Each name is the item's definition name."""

    names: Sequence[str]

    @model_validator(mode="before")
    @classmethod
    def _wrap(cls, data: object) -> object:
        # YAML writes the list itself; keyword construction hands over `names`.
        return {"names": cast(object, data)} if isinstance(data, list) else data

    @model_validator(mode="after")
    def _distinct(self) -> Self:
        repeated = sorted({name for name in self.names if self.names.count(name) > 1})
        if repeated:
            raise ValueError(f"names written twice: {repeated}")
        return self
