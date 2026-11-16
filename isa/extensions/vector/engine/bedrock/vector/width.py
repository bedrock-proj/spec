from __future__ import annotations

from bedrock.register.width import WidthRule


class VlenWidth(WidthRule):
    """A width that follows the implementation's VLEN: VLEN / divisor bits."""

    def __init__(self, name: str, divisor: int) -> None:
        super().__init__(name)
        self.divisor = divisor

    def bits(self, value: int) -> int:
        return value // self.divisor
