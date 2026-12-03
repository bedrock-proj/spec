"""How a line writes each operand kind (Instruction Statements section). An extension registers the operand kinds it
adds in bedrock.<extension>.statement.
"""

from __future__ import annotations

from collections.abc import Sequence
from functools import singledispatch

from bedrock.ea.address import ADDRESS_BITS
from bedrock.errors import LoadError
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.control_register import ControlRegisterOperand
from bedrock.instruction.operand.cpuid_index import CpuidIndexOperand
from bedrock.instruction.operand.ea import EaOperand
from bedrock.instruction.operand.fixed_immediate import FixedImmediateOperand
from bedrock.instruction.operand.fixed_register import FixedRegisterOperand
from bedrock.instruction.operand.group import GroupOperand
from bedrock.instruction.operand.immediate import ImmediateOperand
from bedrock.instruction.operand.next_instruction import NextInstructionOperand
from bedrock.instruction.operand.relative_target import RelativeTargetOperand
from bedrock.instruction.operand.table import TableOperand
from bedrock.register.width import WidthRule
from bedrock.statement import ea
from bedrock.statement.line import Hole, ToOperand
from bedrock.statement.spelled import EaWriting, Same, Spelled, Writing, fixed_register_hole, register_hole
from bedrock.statement.value import Integers, Statements, Unknown, field_integers


@singledispatch
def spelled(operand: Operand, writing: Writing) -> Sequence[Spelled]:
    """Each way a line of assembler source writes the operand."""
    raise LoadError(f"{writing.where}: a line of assembler source does not write {operand.name} ({operand.kind})")


@spelled.register
def _immediate(operand: ImmediateOperand, writing: Writing) -> Sequence[Spelled]:
    width = operand.value_bits(writing.size, writing.where)
    if isinstance(width, WidthRule):
        raise LoadError(f"{writing.where}: the implementation sets the width of the immediate {operand.name}")
    values = field_integers(
        writing.bits[operand.name],
        operand.value_signed(),
        width,
        writing.allowed.get(operand.name),
        operand.name in writing.payload,
    )
    return [Spelled((Hole(values, (operand.name,), into=ToOperand(operand.name)),))]


@spelled.register
def _selector(operand: ControlRegisterOperand | CpuidIndexOperand, writing: Writing) -> Sequence[Spelled]:
    values = field_integers(
        writing.bits[operand.name],
        operand.value_signed(),
        None,
        writing.allowed.get(operand.name),
        operand.name in writing.payload,
    )
    return [Spelled((Hole(values, (operand.name,), into=ToOperand(operand.name)),))]


@spelled.register
def _table(operand: TableOperand, writing: Writing) -> Sequence[Spelled]:
    """An expression with the value of a row of the table."""
    values = field_integers(
        writing.bits[operand.name], operand.value_signed(), None, writing.allowed.get(operand.name), False
    )
    return [Spelled((Hole(values, (operand.name,), into=ToOperand(operand.name)),))]


@spelled.register
def _relative_target(operand: RelativeTargetOperand, writing: Writing) -> Sequence[Spelled]:
    """The target address, any value; the place encodes the distance from the instruction address, at width 64. A
    payload takes a target the assembler does not know, as a distance.
    """
    bits = writing.bits[operand.name]
    target = Integers(Integers.known().intervals, frozenset({Unknown(bits, relative=True)}))
    distance = field_integers(
        bits, operand.value_signed(), ADDRESS_BITS, writing.allowed.get(operand.name), unknown=False
    )
    if operand.name not in writing.payload:
        target = Integers.known()
    return [Spelled((Hole(target, (operand.name,), distance=distance, into=ToOperand(operand.name)),))]


@spelled.register
def _fixed_immediate(operand: FixedImmediateOperand, writing: Writing) -> Sequence[Spelled]:
    return [Spelled((Hole(Integers.point(operand.value), (operand.name,)),))]


@spelled.register
def _fixed_register(operand: FixedRegisterOperand, writing: Writing) -> Sequence[Spelled]:
    return [Spelled((fixed_register_hole(operand.target.get().name, (operand.name,)),))]


@spelled.register
def _group(operand: GroupOperand, writing: Writing) -> Sequence[Spelled]:
    hole = register_hole(
        operand.group.get(),
        writing.allowed.get(operand.name),
        (operand.name,),
        operand.per_value,
        into=ToOperand(operand.name),
    )
    return [Spelled((hole,))]


@spelled.register
def _next_instruction(operand: NextInstructionOperand, writing: Writing) -> Sequence[Spelled]:
    """An instruction statement in parentheses, as one place."""
    return [Spelled((Hole(Statements(), (operand.name,)),))]


@spelled.register
def _ea(operand: EaOperand, writing: Writing) -> Sequence[Spelled]:
    """Each EA form of the profile that the operand does not exclude, with each payload width it has."""
    width = operand.value_bits(writing.size, writing.where)
    scale = Integers.point(width // 8) if isinstance(width, int) else Integers.known()
    excluded = frozenset(form.get().path for form in operand.exclude)
    try:
        return ea.ways(Same(operand.profile.get()), excluded, EaWriting(operand.name, width, scale))
    except LoadError as error:
        raise LoadError(f"{writing.where}: {error}") from None
