"""The restrictions of a form that decode checks: operands that may not select the same register, and pairs of
operands whose sum must stay below a third (U-116, U-195).
"""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.instruction.form import InstructionForm
from bedrock.sail.declaration.entity import lowercase


@dataclass(frozen=True)
class Overlap:
    first: str
    second: str


@dataclass(frozen=True)
class Sum:
    first: str
    second: str
    below: str


def overlaps(form: InstructionForm) -> tuple[Overlap, ...]:
    """Each pair of operands of `form` that may not select the same register."""
    return tuple(Overlap(*(lowercase(name) for name in found.operands[:2])) for found in form.overlaps)


def sums(form: InstructionForm) -> tuple[Sum, ...]:
    """Each pair of operands of `form` whose sum must stay below another operand."""
    return tuple(
        Sum(lowercase(found.operands[0]), lowercase(found.operands[1]), lowercase(found.below)) for found in form.sums
    )
