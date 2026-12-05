"""The kind of event frame that each frame type declaration names."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.event.frame.type import FrameType
from bedrock.sail.declaration.entity import identifier
from bedrock.specification import Isa
from bedrock.unit import Unit


@dataclass(frozen=True)
class FrameTypeEnum:
    """The enum of the frame types, each unit adding its own: opened by the base unit."""


@dataclass(frozen=True)
class FrameTypeSail:
    constructor: str


def constructor(frame_type: FrameType) -> str:
    """The enum constructor of `frame_type`."""
    return f"Frame_type_{identifier(frame_type.identity.lower())}"


def frame_type_enum(unit: Unit) -> tuple[FrameTypeEnum, ...]:
    """The enum of the frame types, when `unit` is the base unit."""
    return (FrameTypeEnum(),) if unit.is_base else ()


def frame_types(isa: Isa, unit: Unit) -> tuple[FrameTypeSail, ...]:
    """The constructor of each frame type that `unit` declares."""
    return tuple(
        FrameTypeSail(constructor(declared)) for declared in isa.all(FrameType) if isa.unit_of(declared) is unit
    )
