"""PC-relative branch or call target payload operand."""

from __future__ import annotations

from typing import Literal

from bedrock.instruction.operand import Operand


class RelativeTargetOperand(Operand):
    """Signed PC-relative offset operand carried in an appended payload."""

    kind: Literal["relative_target"] = "relative_target"
