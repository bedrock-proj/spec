"""Control registers: privileged 64-bit state that RDCR and WRCR select by a 16-bit selector."""

from __future__ import annotations

from pydantic import Field

from bedrock.entity import Entity
from bedrock.format import FormattedLayoutMixin
from bedrock.reset import ResetMixin

WIDTH = 64
SELECTOR_BITS = 16


class ControlRegister(Entity, FormattedLayoutMixin, ResetMixin):
    description: str
    selector: int = Field(ge=0, lt=1 << SELECTOR_BITS)
