"""A program entry state property of each of several registers (U-164)."""

from __future__ import annotations

from pydantic import Field

from bedrock.declaration.reference import Ref
from bedrock.elf.entry.state.property import EntryProperty
from bedrock.register import Register


class EntryRegisters(EntryProperty):
    """A property of each of these registers."""

    registers: tuple[Ref[Register], ...] = Field(min_length=1)
