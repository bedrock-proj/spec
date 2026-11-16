"""Instruction operands. An operand states its kind and the parameters of that kind."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from bedrock.instruction.syntax import SyntaxPlace
from bedrock.local_name import LocalName
from bedrock.ref import Ref
from bedrock.size import Size


class Access(StrEnum):
    READ = "read"
    WRITE = "write"
    READ_WRITE = "read_write"


class Operand(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True, arbitrary_types_allowed=True)

    name: str

    @property
    def syntax_place(self) -> SyntaxPlace:
        return SyntaxPlace.LIST


# The width an operand's value is read or written at: a size operand of the same form (checked by the form),
# or a fixed size.
Width = Ref[Size] | LocalName[Operand]
