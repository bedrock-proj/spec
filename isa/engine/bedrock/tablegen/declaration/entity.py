"""The TableGen spelling of a declaration's name."""

from __future__ import annotations


def identifier(name: str) -> str:
    """`name` with each character that a TableGen identifier cannot hold written as `_`."""
    spelled = "".join(ch if ch.isalnum() or ch == "_" else "_" for ch in name)
    return "_" + spelled if spelled[:1].isdigit() else spelled
