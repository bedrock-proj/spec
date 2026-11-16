from __future__ import annotations

from enum import StrEnum


class Place(StrEnum):
    """Where a form carries an operand: an encoding field, a payload after the opcode space, or fixed by the form."""

    FIELD = "field"
    PAYLOAD = "payload"
    IMPLICIT = "implicit"
