"""The meaning of e_entry in each type of ELF file (U-159). The long meaning of each kind is the prose beside the
declaration.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from bedrock.declaration.entity import Entity
from bedrock.declaration.kind import Kind


class EntryKind(StrEnum):
    """What e_entry holds: 0, an absolute pre-segment virtual address, or one relative to the load base."""

    ZERO = "zero"
    ABSOLUTE = "absolute"
    LOAD_BIAS_RELATIVE = "load_bias_relative"


class EntryImage(StrEnum):
    """The image a rule applies to: any image of its file type, or an executable or a shared object of ET_DYN."""

    ANY = "any"
    EXECUTABLE = "executable"
    SHARED_OBJECT = "shared_object"


class EntryRule(BaseModel):
    """The kind of e_entry of a file type; image tells an executable ET_DYN from a shared object."""

    model_config = ConfigDict(extra="forbid")

    type: Literal["ET_REL", "ET_EXEC", "ET_DYN"]
    image: EntryImage = EntryImage.ANY
    kind: EntryKind

    @model_validator(mode="after")
    def _image(self) -> Self:
        if (self.image is not EntryImage.ANY) != (self.type == "ET_DYN"):
            raise ValueError("an ET_DYN rule names its image, and only an ET_DYN rule does")
        return self


class EntryPointRules(Entity):
    """The kind of e_entry of each file type."""

    rules: tuple[EntryRule, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _once(self) -> Self:
        keys = [(rule.type, rule.image) for rule in self.rules]
        if len(set(keys)) != len(keys):
            raise ValueError("a file type and image has one rule")
        return self


ENTRY_POINT: Kind[EntryPointRules] = Kind(model=EntryPointRules, file="entry_point.yaml", required=True)
