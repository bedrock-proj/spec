"""Implementation-defined `MAX_VLEN` and `MAX_VLEN/8` register `WidthRule`s (D5, U-065)."""

from __future__ import annotations

from bedrock.declaration.error import LoadError
from bedrock.declaration.specification import Spec
from bedrock.register.width import WidthRule
from bedrock.size import BYTE
from bedrock.vector.max_vlen import MaxVlen


class MaxVlenWidth(WidthRule):
    """Register width derived as `MAX_VLEN // divisor` bits from `MaxVlen` declaration."""

    def __init__(self, name: str, divisor: int) -> None:
        super().__init__(name)
        self.divisor = divisor

    def bits(self, value: int) -> int:
        return value // self.divisor

    def values(self, spec: Spec) -> tuple[int, ...]:
        found = [entity for entity in spec.entities.values() if isinstance(entity, MaxVlen)]
        if len(found) != 1:
            raise LoadError(f"expected exactly 1 MaxVlen declaration, found {len(found)}")
        return found[0].values(spec)

    def symbol_value(self, value: int) -> int:
        return value // BYTE

    @property
    def symbol(self) -> tuple[str, str]:
        return ("V", "MAX_VLEN / 8")


WIDTH_RULES: dict[str, WidthRule] = {
    "MAX_VLEN": MaxVlenWidth("MAX_VLEN", 1),
    "MAX_VLEN/8": MaxVlenWidth("MAX_VLEN/8", 8),
}
