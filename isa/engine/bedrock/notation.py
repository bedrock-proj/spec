"""How assembler syntax names an operand's integer field or payload."""

from __future__ import annotations


def integer_name(prefix: str, bits: int, signed: bool) -> str:
    """prefix, the width and s when it is signed (imm16s, disp8s, abs64)."""
    return f"{prefix}{bits}{'s' if signed else ''}"
