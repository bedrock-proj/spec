"""Record slot expanding a `RegisterSet` across consecutive slot units (D5)."""

from __future__ import annotations

from pydantic import ConfigDict

from bedrock.record.slot import RecordSlot
from bedrock.register.set import RegisterSet


class RegisterRangeSlot(RecordSlot):
    """Slot entry expanding an inclusive `RegisterSet` in order."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    registers: RegisterSet
