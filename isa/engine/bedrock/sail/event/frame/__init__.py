"""The alignment of the event frame and the bytes of its header."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.specification import Isa
from bedrock.unit import Unit


@dataclass(frozen=True)
class FrameSail:
    align: int
    header_bytes: int


def frames(isa: Isa, unit: Unit) -> tuple[FrameSail, ...]:
    """The event frame, when `unit` declares it."""
    frame = isa.frame()
    return (FrameSail(frame.align, frame.place().size),) if isa.unit_of(frame) is unit else ()
