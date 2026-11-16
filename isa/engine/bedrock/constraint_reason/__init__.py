"""Why an encoding leaves operand values or EA forms out (manual Restrictions, reason)."""

from __future__ import annotations

from bedrock.entity import Entity


class ConstraintReason(Entity):
    named_by_key = True

    description: str
