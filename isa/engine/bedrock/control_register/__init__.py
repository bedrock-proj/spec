"""Control registers: privileged 64-bit state that RDCR and WRCR select by a 16-bit selector."""

from __future__ import annotations

from typing import ClassVar, Literal, get_args

from bedrock.format.formatted import FormattedLayoutMixin
from bedrock.reset import ResetState
from bedrock.value_table.owner import ValueTableOwnerMixin

SelectorWidth = Literal[16]


class ControlRegister(ResetState, FormattedLayoutMixin, ValueTableOwnerMixin):
    layout_bits: ClassVar[int] = 64
    selector_bits: ClassVar[int] = get_args(SelectorWidth)[0]

    description: str
    selector: int

    @property
    def number(self) -> int:
        return self.selector
