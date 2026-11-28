from __future__ import annotations

from enum import StrEnum


class Place(StrEnum):
    """Where a form carries an operand: an encoding field, a payload after the opcode space, fixed by the form and
    written in syntax, or implicit: used without a place in syntax or encoding."""

    FIELD = "field"
    PAYLOAD = "payload"
    FIXED = "fixed"
    IMPLICIT = "implicit"
