"""Packed slot bit field holding a register's saved architectural value (D5)."""

from __future__ import annotations

from typing import Literal

from bedrock.declaration.reference import Ref
from bedrock.record.field import RecordField
from bedrock.register import Register


class ValueField(RecordField):
    """Bit field storing the value of `state` (`Register`)."""

    kind: Literal["value"]
    state: Ref[Register]
