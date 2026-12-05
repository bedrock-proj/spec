"""VEA base register autoupdate rule (`vlen_bytes`, D5, U-083)."""

from __future__ import annotations

from bedrock.ea.update import UpdateRule


class LengthUpdate(UpdateRule):
    """Postincrement/predecrement base address by `VLEN // 8` bytes."""

    name = "vlen_bytes"
