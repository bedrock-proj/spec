"""Privileged `ControlRegister` declarations selected by 16-bit selector (D5)."""

from __future__ import annotations

from collections.abc import Iterable
from enum import StrEnum
from typing import Self

from pydantic import Field as PydanticField
from pydantic import model_validator

from bedrock.declaration.entity import Entity
from bedrock.declaration.error import LoadError
from bedrock.declaration.reference import Ref
from bedrock.layout import Layout, LayoutMixin
from bedrock.layout.field import Field
from bedrock.layout.format import Format
from bedrock.reset import ResetMixin

SELECTOR_BITS = 16


class Access(StrEnum):
    """Architectural writeability of a control register via `WRCR`."""

    READ_WRITE = "read_write"
    READ_ONLY = "read_only"


class ControlRegister(Entity, LayoutMixin[Field], ResetMixin):
    """Named control register addressed by `RDCR`/`WRCR` selector."""

    selector: int = PydanticField(ge=0, lt=1 << SELECTOR_BITS)
    access: Access = Access.READ_WRITE
    format: Ref[Format] | None = None

    @model_validator(mode="after")
    def _reject_format_and_layout(self) -> Self:
        if self.format is not None and self.layout is not None:
            raise ValueError(f"control register {self.name!r} cannot declare both format and layout")
        return self

    @property
    def is_architectural_name(self) -> bool:
        return True

    @property
    def number(self) -> int:
        return self.selector

    @property
    def effective_layout(self) -> Layout[Field] | None:
        """Return this register's own layout or the layout of its referenced `Format`."""
        return self.format.target.layout if self.format is not None else self.layout

    def check_layout(self, word_bits: int) -> None:
        """Verify any resolved layout matches `word_bits` and has fitting value tables."""
        layout = self.effective_layout
        if layout is None:
            return
        if layout.width != word_bits:
            raise LoadError(f"{self.path}: layout is {layout.width} bits; expected {word_bits}")
        layout.check_value_tables()


def check_control_registers(registers: Iterable[ControlRegister], word_bits: int) -> None:
    """Verify unique control selectors and validate every control register's layout against `word_bits`."""
    seen: dict[int, ControlRegister] = {}
    for reg in registers:
        if reg.selector in seen:
            other = seen[reg.selector]
            raise LoadError(f"{reg.path}: duplicate selector {reg.selector:#06x} already used by {other.path}")
        seen[reg.selector] = reg
        reg.check_layout(word_bits)
