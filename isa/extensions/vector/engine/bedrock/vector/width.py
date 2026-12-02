from __future__ import annotations

from bedrock.register.width import WidthRule

# MAX_VLEN is 64 * 2^n bits for n from 0 through 5 (CPUID MAX_VLEN_LOG2_QUADWORDS).
MAX_VLEN_VALUES = tuple(64 << n for n in range(6))


class MaxVlenWidth(WidthRule):
    """A width that follows the implementation's MAX_VLEN: MAX_VLEN / divisor bits."""

    def __init__(self, name: str, divisor: int) -> None:
        super().__init__(name)
        self.divisor = divisor

    def bits(self, value: int) -> int:
        return value // self.divisor

    @property
    def values(self) -> tuple[int, ...]:
        return MAX_VLEN_VALUES

    @property
    def symbol(self) -> tuple[str, str]:
        return "B", "MAX_VLEN in bytes"

    def symbol_value(self, value: int) -> int:
        return value // 8

    def sail_bits(self) -> str:
        return "vlen()" if self.divisor == 1 else f"vlen() / {self.divisor}"

    def sail_value(self) -> str:
        return "max_vlen()"
