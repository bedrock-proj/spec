"""The stack pointer at the entry and the alignment of the stack (U-164)."""

from __future__ import annotations

from pydantic import Field

from bedrock.elf.entry.state.property.register import RegisterProperty


class EntryStack(RegisterProperty):
    """The stack pointer and the byte alignment of the stack at the entry."""

    align: int = Field(gt=0)
