"""Integer literal reset value."""

from __future__ import annotations

from bedrock.reset import ResetValue


class IntegerReset(ResetValue):
    """State resets to an explicit integer constant."""

    value: int
