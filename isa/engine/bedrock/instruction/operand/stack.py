from __future__ import annotations

from collections.abc import Callable
from typing import Literal

from bedrock.instruction.operand.record_memory import RecordMemoryOperand


class StackOperand(RecordMemoryOperand):
    """Stack memory at SS:SP: written below SP or read from SP upward. The address reads SS and SP; a change of SP is a
    separate operand.
    """

    kind: Literal["stack"]

    def location(self, code: Callable[[str], str]) -> str:
        return f"Stack memory at {code('SS')}:{code('SP')}"
