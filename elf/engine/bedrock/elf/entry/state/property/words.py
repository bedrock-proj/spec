"""A program entry state property that its description gives in words (U-164)."""

from __future__ import annotations

from typing import Self

from pydantic import model_validator

from bedrock.elf.entry.state.property import EntryProperty


class EntryWords(EntryProperty):
    """A property that its description gives in words."""

    @model_validator(mode="after")
    def _words(self) -> Self:
        if self.description is None:
            raise ValueError(f"{self.name}: a property in words has a description")
        return self
