"""A program entry state property of one register (U-164). Each kind of such property is in its own module below this
one.
"""

from __future__ import annotations

from pydantic import Field

from bedrock.declaration.reference import Ref
from bedrock.elf.entry.state.property import EntryProperty
from bedrock.register import Register


class RegisterProperty(EntryProperty):
    """A property of one register."""

    target: Ref[Register] = Field(alias="register")
