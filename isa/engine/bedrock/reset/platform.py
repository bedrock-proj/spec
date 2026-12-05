"""Platform-supplied cold reset value."""

from __future__ import annotations

from bedrock.reset import ResetValue


class PlatformReset(ResetValue):
    """State receives a platform-supplied value on cold reset."""
