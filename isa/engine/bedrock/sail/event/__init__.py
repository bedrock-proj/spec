"""The events of fixed-selector classes: a constructor of `exception_kind` each, with the event's selector, code,
frame type, saved PC and whether it has an error code. The base unit opens the enum and the functions, and each unit
adds the clauses of the events it declares.
"""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.event import SELECTOR_BITS, SavedPc
from bedrock.event.classes import EventClass, SelectorPolicy
from bedrock.event.frame.field.code import EventCodeField
from bedrock.sail.declaration.entity import identifier
from bedrock.sail.event.frame.type import constructor
from bedrock.specification import Isa
from bedrock.unit import Unit


@dataclass(frozen=True)
class EventFunctions:
    """The enum of the events and the functions over them, each event adding a clause: opened by the base unit."""

    saved_pc_kinds: tuple[str, ...]
    selector_width: int
    code_width: int


@dataclass(frozen=True)
class EventSail:
    name: str
    selector: int
    selector_width: int
    code: int
    code_width: int
    frame_type: str
    saved_pc: str
    error_code: bool


def _saved_pc_kind(saved_pc: SavedPc) -> str:
    return f"Saved_pc_{saved_pc.value}"


def _code_width(isa: Isa) -> int:
    (field,) = isa.all(EventCodeField)
    return field.bits.width


def functions(isa: Isa, unit: Unit) -> tuple[EventFunctions, ...]:
    """The enum of the events and the functions over them, when `unit` is the base unit."""
    if not unit.is_base:
        return ()
    return (EventFunctions(tuple(_saved_pc_kind(kind) for kind in SavedPc), SELECTOR_BITS, _code_width(isa)),)


def events(isa: Isa, unit: Unit) -> tuple[EventSail, ...]:
    """The clauses of each event of a fixed-selector class that `unit` declares."""
    code_width = _code_width(isa)
    return tuple(
        EventSail(
            name=identifier(event.identity),
            selector=event.selector,
            selector_width=SELECTOR_BITS,
            code=event.code,
            code_width=code_width,
            frame_type=constructor(event.frame_type.target),
            saved_pc=_saved_pc_kind(event.saved_pc),
            error_code=event.error_layout is not None,
        )
        for declared in isa.all(EventClass)
        if declared.selector_policy is SelectorPolicy.FIXED
        for event in declared.events
        if isa.unit_of(event) is unit
    )
