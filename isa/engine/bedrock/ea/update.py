"""How far an autoupdate moves a base or index register. Its meaning is in Sail; the engine checks the name."""

from __future__ import annotations

from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, PrivateAttr


@dataclass(frozen=True)
class UpdateAmount:
    """A named update quantity a unit's engine code contributes (scale, one, VLEN/8 bytes, element count).
    notation is how a figure writes the amount; description is a noun phrase that a sentence can hold.
    """

    name: str
    notation: str
    description: str


class ProfileUpdate(BaseModel):
    """The amounts a profile's autoupdate forms add to or subtract from the base and the index register."""

    model_config = ConfigDict(extra="forbid")

    base: str
    index: str
    _amounts: tuple[UpdateAmount, UpdateAmount] | None = PrivateAttr(default=None)

    def use_amounts(self, base: UpdateAmount, index: UpdateAmount) -> None:
        """The amounts that base and index name among those the profile's units contribute."""
        self._amounts = (base, index)

    @property
    def amounts(self) -> tuple[UpdateAmount, UpdateAmount]:
        """The base and the index amount. Needs use_amounts."""
        if self._amounts is None:
            raise RuntimeError("update amounts are not bound")
        return self._amounts
