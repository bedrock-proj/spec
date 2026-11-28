from __future__ import annotations

from collections.abc import Callable
from typing import ClassVar

from pydantic import field_validator

from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.access import Access
from bedrock.instruction.operand.place import Place
from bedrock.ref import Ref
from bedrock.slot_record import SlotRecord


class RecordMemoryOperand(Operand):
    """Implicit memory laid out as a record, read or written whole. A subtype says where the memory is."""

    places: ClassVar = frozenset({Place.IMPLICIT})

    access: Access
    record: Ref[SlotRecord]

    @field_validator("access")
    @classmethod
    def _read_or_write(cls, access: Access) -> Access:
        if access is Access.READ_WRITE:
            raise ValueError("record memory is read or written, not both")
        return access

    def location(self, code: Callable[[str], str]) -> str:
        """Where the memory is, in words; code writes an architecture name."""
        raise NotImplementedError
