"""Control registers: privileged 64-bit state that RDCR and WRCR select by a 16-bit selector."""

from __future__ import annotations

from typing import ClassVar, Literal, get_args

from bedrock.format.formatted import FormattedLayoutMixin
from bedrock.reset import ArchitecturalState
from bedrock.value_table.owner import ValueTableOwnerMixin

SelectorWidth = Literal[16]
# read_only: WRCR has no control register at the selector (U-193, U-264).
Access = Literal["read_write", "read_only"]


class ControlRegister(ArchitecturalState, FormattedLayoutMixin, ValueTableOwnerMixin):
    layout_bits: ClassVar[int] = 64
    selector_bits: ClassVar[int] = get_args(SelectorWidth)[0]

    description: str
    selector: int
    access: Access = "read_write"

    @property
    def number(self) -> int:
        return self.selector
