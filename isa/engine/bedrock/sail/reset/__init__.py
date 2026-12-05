"""The warm and cold reset of the registers that a unit declares. Each register takes its declared reset value,
and a register that copies another register's value takes it after the registers that do not copy.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from bedrock.declaration.error import LoadError
from bedrock.reset import CopiedReset, IntegerReset, ResetMixin, ResetValue
from bedrock.sail.declaration.entity import lowercase
from bedrock.sail.register import RegisterSail
from bedrock.unit import Unit


@dataclass(frozen=True)
class Assignment:
    register: RegisterSail
    value: ResetValue


@dataclass(frozen=True)
class ResetFunctions:
    unit: str
    warm: tuple[Assignment, ...]
    cold: tuple[Assignment, ...]


def _assignments(state: Iterable[tuple[RegisterSail, ResetValue]]) -> tuple[Assignment, ...]:
    assignments: list[Assignment] = []
    for register, value in state:
        if isinstance(value, IntegerReset) and value.value != 0 and register.width is None:
            raise LoadError(f"{register.name}: a reset value other than 0 needs a register width in bits")
        assignments.append(Assignment(register, value))
    return tuple(sorted(assignments, key=lambda found: isinstance(found.value, CopiedReset)))


def reset_functions(unit: Unit, state: Iterable[tuple[RegisterSail, ResetMixin]]) -> tuple[ResetFunctions, ...]:
    """The reset functions of `unit` over `state`, each register with the declaration that gives its reset; none
    when `unit` declares no state.
    """
    found = tuple(state)
    if not found:
        return ()
    return (
        ResetFunctions(
            unit=lowercase(unit.identity),
            warm=_assignments((register, declared.reset.warm) for register, declared in found),
            cold=_assignments((register, declared.reset.cold) for register, declared in found),
        ),
    )
