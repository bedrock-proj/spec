"""How assembler syntax writes an operand: where it appears and the name of its integer field or payload."""

from __future__ import annotations

from enum import StrEnum


class SyntaxPlace(StrEnum):
    """Where an operand appears in assembly syntax."""

    MNEMONIC = "mnemonic"
    SUFFIX = "suffix"
    ORDER = "order"
    LIST = "list"


def integer_name(prefix: str, bits: int, signed: bool) -> str:
    """prefix, the width and s when it is signed (imm16s, disp8s, abs64)."""
    return f"{prefix}{bits}{'s' if signed else ''}"
