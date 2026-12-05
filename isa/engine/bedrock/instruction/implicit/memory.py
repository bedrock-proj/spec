"""Implicit record-addressed memory access."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import Field

from bedrock.declaration.reference import Ref
from bedrock.event.frame import Frame
from bedrock.instruction.implicit import Access, ImplicitAccess
from bedrock.record import Record
from bedrock.record.stack import StackRecord
from bedrock.record.state import StateRecord


class ImplicitMemory(ImplicitAccess):
    """Implicit memory access reading or writing a structured record at an addressed operand."""

    kind: Literal["memory"] = "memory"
    access: Access
    address: str = Field(min_length=1)
    record: Ref[Record[Any] | StateRecord | StackRecord | Frame]
