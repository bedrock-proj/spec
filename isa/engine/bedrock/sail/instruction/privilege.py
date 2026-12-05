"""The constructor of the privilege level that an instruction requires (U-118)."""

from __future__ import annotations

from bedrock.instruction.privilege import Privilege


def constructor(privilege: Privilege) -> str:
    """The enum constructor of `privilege`."""
    return privilege.value.capitalize()
