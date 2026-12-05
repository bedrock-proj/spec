"""The instructions: the `val` of the body function of each form and the FLAGS effect, and the constructor,
privilege, decode clause and `execute` clause of each form (U-012, U-245). The base unit opens the instruction
union and the functions over it, and each unit adds the forms of the instructions it declares.
"""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.instruction.privilege import Privilege
from bedrock.sail.instruction.flags import FlagsSail, effect
from bedrock.sail.instruction.form import FormSail, form_sail
from bedrock.sail.instruction.privilege import constructor
from bedrock.specification import Isa
from bedrock.unit import Unit


@dataclass(frozen=True)
class InstructionFunctions:
    """The instruction union, the privilege levels and the functions over instructions: opened by the base unit."""

    privileges: tuple[str, ...]


@dataclass(frozen=True)
class InstructionSail:
    flags: FlagsSail | None
    forms: tuple[FormSail, ...]


def functions(unit: Unit) -> tuple[InstructionFunctions, ...]:
    """The instruction union and the functions over it, when `unit` is the base unit."""
    return (InstructionFunctions(tuple(constructor(privilege) for privilege in Privilege)),) if unit.is_base else ()


def instructions(isa: Isa, unit: Unit) -> tuple[InstructionSail, ...]:
    """Each instruction that `unit` declares."""
    return tuple(
        InstructionSail(
            effect(instruction),
            tuple(form_sail(isa, unit, instruction, index, form) for index, form in enumerate(instruction.forms)),
        )
        for instruction in isa.instructions()
        if isa.unit_of(instruction) is unit
    )
