"""Leaf byte-offset field at bit 0 of a linear address layout (D5)."""

from __future__ import annotations

from typing import Literal

from bedrock.page_table.field import AddressField


class OffsetField(AddressField):
    """Linear-address byte offset within an L1 leaf page."""

    kind: Literal["offset"]
