"""An instruction form: its constructor of `instruction`, its parameters in syntax order and then the other encoded
operands, the privilege it requires, the decode clause of its opcode space, and the checks that decode makes (the
CPUID predicates it requires, the values its operands allow, and its restrictions).
"""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.declaration.key import Pattern
from bedrock.instruction import Instruction
from bedrock.instruction.form import InstructionForm
from bedrock.sail.cpuid.field.predicate import function
from bedrock.sail.declaration.entity import identifier, lowercase
from bedrock.sail.instruction.operand import Parameter, kind
from bedrock.sail.instruction.privilege import constructor
from bedrock.sail.instruction.restriction import Overlap, Sum, overlaps, sums
from bedrock.specification import Isa
from bedrock.unit import Unit


@dataclass(frozen=True)
class Allowed:
    """The values that the `width`-bit operand `operand` allows."""

    operand: str
    width: int
    values: tuple[int, ...]


@dataclass(frozen=True)
class FormSail:
    constructor: str
    function: str
    decoder: str
    privilege: str
    parameters: tuple[Parameter, ...]
    pattern_width: int
    mask: int
    value: int
    features: tuple[str, ...]
    allowed: tuple[Allowed, ...]
    overlaps: tuple[Overlap, ...]
    sums: tuple[Sum, ...]


def _allowed(instruction: Instruction, form: InstructionForm, widths: dict[str, int]) -> tuple[Allowed, ...]:
    found: list[Allowed] = []
    for operand in (*form.fields.values(), *form.payload.values()):
        width = widths[operand.name]
        values = operand.allowed_encodings(width, str(instruction.path))
        if values is not None:
            found.append(Allowed(lowercase(operand.name), width, tuple(sorted(values))))
    return tuple(found)


def form_sail(isa: Isa, unit: Unit, instruction: Instruction, index: int, form: InstructionForm) -> FormSail:
    """The form `form`, the `index`-th of `instruction`, which `unit` declares."""
    variant = form.variants[0]
    widths = form.widths(variant)
    operands = form.operands_by_name
    names = (
        *form.syntax_order,
        *(
            operand.name
            for operand in (*form.fields.values(), *form.payload.values())
            if operand.name not in form.syntax_order
        ),
    )
    record = form.record(variant)
    pattern = Pattern(record.space.framing.bits + record.encoding.bits)
    mask, value = pattern.fixed_mask_and_value()
    name = identifier(instruction.identity)
    return FormSail(
        constructor=f"{name}_form_{index}",
        function=form.sail_function_name(instruction.identity, index),
        decoder=f"decode_{lowercase(record.space.identity)}",
        privilege=constructor(instruction.privilege),
        parameters=tuple(
            kind(operands[found]).parameter(isa, operands[found], lowercase(found), widths.get(found))
            for found in names
        ),
        pattern_width=pattern.width,
        mask=mask,
        value=value,
        features=tuple(function(isa, field) for field in form.all_required_cpuid(unit, instruction.required_cpuid)),
        allowed=_allowed(instruction, form, widths),
        overlaps=overlaps(form),
        sums=sums(form),
    )
