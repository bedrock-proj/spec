"""Registers: architectural state with a name, a reset value and, by its group, a width."""

from __future__ import annotations

from pydantic import Field

from bedrock.entity import Entity
from bedrock.format import FormattedLayoutMixin
from bedrock.reset import ResetMixin


class Register(Entity, FormattedLayoutMixin, ResetMixin):
    """encoding is present exactly in an encoded group. Its layout, own or by format, is as long as the group width."""

    description: str
    encoding: int | None = Field(default=None, ge=0)
