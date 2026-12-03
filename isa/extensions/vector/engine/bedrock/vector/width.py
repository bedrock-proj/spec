from __future__ import annotations

from bedrock.cpuid.field import CpuidField
from bedrock.errors import LoadError
from bedrock.loader.registry import Registry
from bedrock.register.width import WidthRule


class MaxVlenWidth(WidthRule):
    """A width that follows the implementation's MAX_VLEN: MAX_VLEN / divisor bits. parameter is the path of the
    CPUID field that gives MAX_VLEN as the base-2 logarithm of its quadwords; its range gives the values of MAX_VLEN.
    """

    def __init__(self, name: str, divisor: int, parameter: str) -> None:
        super().__init__(name)
        self.divisor = divisor
        self.parameter = parameter

    def bits(self, value: int) -> int:
        return value // self.divisor

    def values(self, registry: Registry) -> tuple[int, ...]:
        field = registry.get(self.parameter)
        if not isinstance(field, CpuidField) or field.range is None:
            raise LoadError(f"{self.name}: {self.parameter} is not a CPUID field with a range of values")
        return tuple(64 << quadwords for quadwords in field.range.values())

    @property
    def symbol(self) -> tuple[str, str]:
        return "B", "MAX_VLEN in bytes"

    def symbol_value(self, value: int) -> int:
        return value // 8
