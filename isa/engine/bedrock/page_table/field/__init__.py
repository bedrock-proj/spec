"""Abstract linear-address bit field inside `PageTable` (D5)."""

from __future__ import annotations

from abc import ABC

from bedrock.layout.field import Field


class AddressField(Field, ABC):
    """Abstract base for sign, index, and offset fields in `PageTable.layout`."""
