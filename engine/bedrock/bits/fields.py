from __future__ import annotations

from typing import Protocol, Self, runtime_checkable

from pydantic import BaseModel, ConfigDict, model_validator

from bedrock.bits import BitPattern
from bedrock.collection import Collection
from bedrock.key.bit_range import BitRange
from bedrock.key.keys import Keys
from bedrock.key.name import Name
from bedrock.key.scope import CollectionScope


@runtime_checkable
class HasName(Protocol):
    """Something with a name: a bit field, an EA field, an operand."""

    name: str


class BitFieldsMixin[F: HasName](BaseModel):
    """Bit patterns whose letters are fields: the map from letter to field has exactly the letters of every pattern."""

    # F is bound by a protocol; a concrete subclass names a model type for it.
    model_config = ConfigDict(arbitrary_types_allowed=True)

    fields: Collection[Keys[Name[CollectionScope], BitRange[int]], F] = Collection((), ())

    def bit_patterns(self) -> list[BitPattern]:
        raise NotImplementedError

    def optional_letters(self) -> set[str]:
        """Field letters that a pattern may leave out; by default none."""
        return set()

    @model_validator(mode="after")
    def _letters_are_fields(self) -> Self:
        letters = {letter for letter, _ in self.fields.labelled()}
        for pattern in self.bit_patterns():
            if not letters - self.optional_letters() <= pattern.letters <= letters:
                raise ValueError(
                    f"{pattern.text} letters {sorted(pattern.letters)} do not match field letters {sorted(letters)}"
                )
        return self

    def field_width(self, letter: str) -> int:
        return self.bit_patterns()[0].run(letter).width
