"""How far an autoupdate moves a base or index register. Its meaning is in Sail; the engine checks the name."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, PrivateAttr

from bedrock.errors import LoadError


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

    def resolve(self, amounts: Mapping[str, UpdateAmount], where: str) -> None:
        """Binds the names to the amounts the profile's units contribute."""
        for register, name in (("base", self.base), ("index", self.index)):
            if name not in amounts:
                raise LoadError(f"{where}: {register} update {name!r} is not one of {sorted(amounts)}")
        self._amounts = (amounts[self.base], amounts[self.index])

    @property
    def amounts(self) -> tuple[UpdateAmount, UpdateAmount]:
        """The base and the index amount. Needs resolve."""
        if self._amounts is None:
            raise RuntimeError("update amounts are not resolved")
        return self._amounts
