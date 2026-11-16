from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class ExtensionBit(BaseModel):
    """An extension's availability bit: bit `bit` of extension-directory index `index`."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    index: int = Field(ge=1, le=1023)
    bit: int = Field(ge=0, le=63)

    @property
    def leaf(self) -> int:
        """The extension's discovery leaf in the extension class. One-to-one with the bit."""
        return 64 * (self.index - 1) + self.bit + 1
