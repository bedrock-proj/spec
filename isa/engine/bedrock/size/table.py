from __future__ import annotations

from pydantic import Field

from bedrock.collection import Collection
from bedrock.entity import Entity
from bedrock.key.name import Name
from bedrock.size import Size
from bedrock.size.set import SizeSet
from bedrock.unit.scope import SizeName, SizeSetName


class SizeTable(Entity):
    """A unit's size.yaml: its sizes and size sets."""

    sizes: Collection[Name[SizeName], Size] = Field(default_factory=lambda: Collection((), ()))
    sets: Collection[Name[SizeSetName], SizeSet] = Field(default_factory=lambda: Collection((), ()))
