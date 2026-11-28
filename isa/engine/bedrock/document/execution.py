"""Fragments of the Instruction Execution chapter: stack accesses and instructions with two EA operands."""

from __future__ import annotations

from typing import Any

from bedrock.collection import Collection
from bedrock.document.instruction import every_instruction
from bedrock.generator.document import Render
from bedrock.instruction import Instruction
from bedrock.instruction.operand.access import Access
from bedrock.instruction.operand.ea import EaOperand
from bedrock.instruction.operand.stack import StackOperand
from bedrock.isa import IsaSpec
from bedrock.stack_record import StackRecord


def stack_accesses(render: Render, instructions: Collection[Any, Instruction], spec: IsaSpec) -> str:
    """Each instruction, the range of its stack access from the SP before it, and the slots of the record."""
    rows = []
    for instruction in sorted(every_instruction(spec), key=lambda found: found.name):
        # A mnemonic's implicit operand is the same object in every form; list it once.
        operands = {
            id(operand): operand
            for form in instruction.forms
            for operand in instruction.implicit_operands(form)
            if isinstance(operand, StackOperand) and isinstance(operand.record.get(), StackRecord)
        }
        for operand in operands.values():
            record = operand.record.get()
            placed, size = record.layout()
            low = -size if operand.access is Access.WRITE else 0
            rows.append(
                {
                    "instruction": instruction,
                    "access": operand.access.words,
                    "range": _range(low, low + size),
                    "slots": [(slot.name, _offset(low + slot.offset)) for slot in placed],
                }
            )
    return render.template("stack_accesses.tex.j2", rows=rows)


def _offset(value: int) -> str:
    """An address relative to the SP before the instruction, as TeX math."""
    return r"\mathrm{SP}" if value == 0 else rf"\mathrm{{SP}} {'+' if value > 0 else '-'} {abs(value)}"


def _range(low: int, high: int) -> str:
    return f"[{_offset(low)}, {_offset(high)})"


def memory_pairs(render: Render, instructions: Collection[Any, Instruction], spec: IsaSpec) -> str:
    """Every instruction of every unit with a form that has two EA operands, by name."""
    found = [
        instruction
        for instruction in every_instruction(spec)
        if any(sum(isinstance(operand, EaOperand) for operand in form.operands()) > 1 for form in instruction.forms)
    ]
    return render.template("instruction_list.tex.j2", instructions=sorted(found, key=lambda found: found.name))


def stack_records(render: Render, records: Collection[Any, StackRecord], spec: IsaSpec) -> str:
    """Each stack record of every unit: its name and each slot with its description."""
    found = [entity for entity in spec.registry if isinstance(entity, StackRecord)]
    return render.template("stack_records.tex.j2", records=found)
