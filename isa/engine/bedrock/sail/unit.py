"""The generated Sail of one unit (Contract 1): its directory under the output and, for each of its six files, the
values that the file writes in order, each with the template macro that writes it.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from bedrock.reset import ResetMixin
from bedrock.sail import control_register, event, instruction, size, value_table
from bedrock.sail.cpuid import discovery, index
from bedrock.sail.ea import profile
from bedrock.sail.event import error_code
from bedrock.sail.event import frame as event_frame
from bedrock.sail.event.frame import type as frame_type
from bedrock.sail.instruction import flags
from bedrock.sail.layout import format as layout_format
from bedrock.sail.record import stack, state
from bedrock.sail.register import RegisterSail, group
from bedrock.sail.reset import reset_functions
from bedrock.specification import Isa
from bedrock.unit import Unit

type Section = tuple[str, object]


@dataclass(frozen=True)
class UnitSail:
    directory: str
    files: dict[str, tuple[Section, ...]]


def directory(unit: Unit) -> str:
    """The directory of the files of `unit` under the output: `base`, or `extensions/<extension>`."""
    return "base" if unit.is_base else f"extensions/{unit.package_name}"


def _sections(macro: str, *values: Iterable[object]) -> tuple[Section, ...]:
    return tuple((macro, value) for found in values for value in found)


def unit_sail(isa: Isa, unit: Unit) -> UnitSail:
    """The six files of `unit`."""
    declared_state: tuple[tuple[RegisterSail, ResetMixin], ...] = (
        *group.registers(isa, unit),
        *control_register.registers(isa, unit),
    )
    registers = tuple(register for register, _ in declared_state)
    declared_instructions = instruction.instructions(isa, unit)
    return UnitSail(
        directory=directory(unit),
        files={
            "types": (
                *_sections(
                    "types",
                    size.size_enums(isa, unit),
                    value_table.table_enums(isa, unit),
                    layout_format.bitfields(isa, unit),
                    control_register.bitfields(isa, unit),
                    error_code.bitfields(isa, unit),
                    index.bitfields(isa, unit),
                    state.bitfields(isa, unit),
                ),
                *_sections("opening", frame_type.frame_type_enum(unit)),
                *_sections("types", frame_type.frame_types(isa, unit), event_frame.frames(isa, unit)),
                *_sections("opening", event.functions(isa, unit)),
                *_sections("types", event.events(isa, unit)),
            ),
            "state": (
                *_sections(
                    "state",
                    registers,
                    group.accesses(isa, unit),
                    reset_functions(unit, declared_state),
                    discovery.discoveries(isa, unit),
                ),
                *_sections("opening", index.result_function(isa, unit)),
                *_sections("state", index.indices(isa, unit)),
            ),
            "ea": _sections("ea", profile.profiles(isa, unit)),
            "controls": (
                *_sections("opening", control_register.functions(isa, unit)),
                *_sections(
                    "controls",
                    control_register.control_registers(isa, unit),
                    stack.stack_records(isa, unit),
                    state.state_records(isa, unit),
                ),
            ),
            "inst_helpers": (
                *_sections("opening", flags.modes(unit)),
                *_sections("inst_helpers", declared_instructions),
            ),
            "inst_dispatch": (
                *_sections("opening", instruction.functions(unit)),
                *_sections("inst_dispatch", declared_instructions),
            ),
        },
    )
