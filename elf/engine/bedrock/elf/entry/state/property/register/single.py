"""A program entry state property of one register that says nothing more than its description (U-164)."""

from __future__ import annotations

from bedrock.elf.entry.state.property.register import RegisterProperty


class EntryRegister(RegisterProperty):
    """A property of one register."""
