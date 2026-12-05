"""The FLAGS effect of an instruction: `write_flags_<INSTR>` passes the hand-written `apply_flags_effect` the effect
of each flag and its value, a constant for a fixed effect or a parameter for an effect the body computes (U-119,
U-244).
"""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.instruction import Instruction
from bedrock.instruction.words import FlagEffect
from bedrock.sail.declaration.entity import identifier, lowercase
from bedrock.unit import Unit

_PASSED = frozenset({FlagEffect.ACCRUED, FlagEffect.COMPUTED, FlagEffect.COPIED})


@dataclass(frozen=True)
class FlagModes:
    """The enum of the flag effects: declared by the base unit."""

    modes: tuple[str, ...]


@dataclass(frozen=True)
class FlagValue:
    """The value of a flag: the parameter `parameter`, or the constant bit `bit` when there is none."""

    bit: int
    parameter: str | None


@dataclass(frozen=True)
class FlagsSail:
    function: str
    modes: tuple[str, ...]
    values: tuple[FlagValue, ...]
    parameters: tuple[str, ...]


def _mode(effect: FlagEffect) -> str:
    return f"Flag_{effect.value}"


def modes(unit: Unit) -> tuple[FlagModes, ...]:
    """The enum of the flag effects, when `unit` is the base unit."""
    return (FlagModes(tuple(_mode(effect) for effect in FlagEffect)),) if unit.is_base else ()


def _value(name: str, effect: FlagEffect) -> FlagValue:
    if effect in _PASSED:
        return FlagValue(0, lowercase(name))
    return FlagValue(int(effect is FlagEffect.ONE), None)


def effect(instruction: Instruction) -> FlagsSail | None:
    """The FLAGS effect of `instruction`, when it writes FLAGS."""
    if not instruction.flags.writes_flags:
        return None
    values = tuple(_value(name, effect) for name, effect in instruction.flags.write.items())
    return FlagsSail(
        function=f"write_flags_{identifier(instruction.identity)}",
        modes=tuple(_mode(effect) for effect in instruction.flags.write.values()),
        values=values,
        parameters=tuple(value.parameter for value in values if value.parameter is not None),
    )
