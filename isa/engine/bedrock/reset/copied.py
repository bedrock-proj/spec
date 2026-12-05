"""Copied reset value sourced from another ResetMixin entity."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import ConfigDict, Field

from bedrock.declaration.reference import Ref
from bedrock.reset import ResetValue

if TYPE_CHECKING:
    from bedrock.reset import ResetMixin


class CopiedReset(ResetValue):
    """State copies the reset value of another `ResetMixin` declaration."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    source: Ref[ResetMixin] = Field(alias="from")
