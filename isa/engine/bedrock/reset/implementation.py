"""Implementation-defined reset value."""

from __future__ import annotations

from bedrock.reset import ResetValue


class ImplementationReset(ResetValue):
    """State takes a fixed implementation-defined value at reset."""
