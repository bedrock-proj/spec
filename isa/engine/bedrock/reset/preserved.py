"""Preserved reset value across reset transitions."""

from __future__ import annotations

from bedrock.reset import ResetValue


class PreservedReset(ResetValue):
    """State retains its previous value across the reset."""
