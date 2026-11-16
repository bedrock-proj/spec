from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class WidthRule:
    """A register width the implementation chooses. bits maps the implementation's VLEN to the width."""

    name: str
    bits: Callable[[int], int]
