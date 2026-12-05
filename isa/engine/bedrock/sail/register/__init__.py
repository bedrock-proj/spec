"""The Sail register that holds one piece of architectural state: a register of a group or a control register."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.register.width import WidthRule


@dataclass(frozen=True)
class RegisterSail:
    """A register `name` of `width` bits, or of the width that the implementation rule `rule` gives."""

    name: str
    width: int | None
    rule: WidthRule | None
