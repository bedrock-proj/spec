from __future__ import annotations

from bedrock.bits import BYTE
from bedrock.loader.registry import Registry
from bedrock.register.width import WidthRule
from bedrock.vector.max_vlen import MaxVlen


class MaxVlenWidth(WidthRule):
    """A width that follows the implementation's MAX_VLEN: MAX_VLEN / divisor bits. The MAX_VLEN declaration gives
    the values of MAX_VLEN.
    """

    def __init__(self, name: str, divisor: int) -> None:
        super().__init__(name)
        self.divisor = divisor

    def bits(self, value: int) -> int:
        return value // self.divisor

    def values(self, registry: Registry) -> tuple[int, ...]:
        return registry.one(MaxVlen).values(registry)

    @property
    def symbol(self) -> tuple[str, str]:
        return "B", "MAX_VLEN in bytes"

    def symbol_value(self, value: int) -> int:
        return value // BYTE
