"""Flags and conditions: the condition-code table, the instructions that write FLAGS and the instructions that select a
condition of a table.
"""

from __future__ import annotations

from typing import Any

from bedrock.collection import Collection
from bedrock.document.instruction import every_instruction
from bedrock.generator.document import Render
from bedrock.instruction import Instruction
from bedrock.instruction.flags import FlagEffect
from bedrock.instruction.operand.table import TableOperand
from bedrock.isa import IsaSpec
from bedrock.operand_table.condition_code import ConditionCodeTable


def conditions(render: Render, table: ConditionCodeTable) -> str:
    """Each condition: its encoding, its name, its other spellings and when it is true."""
    return render.template("condition_codes.tex.j2", table=table, width=table.width)


def flag_writers(render: Render, instructions: Collection[Any, Instruction], spec: IsaSpec) -> str:
    """Every instruction of every unit that writes FLAGS, by name."""
    found = [
        instruction
        for instruction in every_instruction(spec)
        if any(effect != FlagEffect.UNCHANGED for effect in instruction.flags.values())
    ]
    return render.template("instruction_list.tex.j2", instructions=sorted(found, key=lambda found: found.name))


def consumers(render: Render, table: ConditionCodeTable, spec: IsaSpec) -> str:
    """Every instruction of every unit with an operand that selects a condition of the table, by name."""
    found = [
        instruction
        for instruction in every_instruction(spec)
        if any(
            isinstance(operand, TableOperand) and operand.table.get() is table
            for form in instruction.forms
            for operand in form.operands()
        )
    ]
    return render.template("instruction_list.tex.j2", instructions=sorted(found, key=lambda found: found.name))
