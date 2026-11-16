from __future__ import annotations

from enum import StrEnum


class SyntaxPlace(StrEnum):
    """Where an operand appears in assembly syntax."""

    MNEMONIC = "mnemonic"
    SUFFIX = "suffix"
    ORDER = "order"
    LIST = "list"
