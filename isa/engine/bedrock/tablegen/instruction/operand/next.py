"""The next instruction operand: the instruction that a repeat prefix runs."""

from __future__ import annotations

from dataclasses import dataclass

from bedrock.instruction.operand.next import NextInstructionOperand
from bedrock.tablegen.instruction.operand import Context, OperandKind

# What the target requires of the instruction after a repeat prefix: one that may follow REP, or one that may follow
# REPcc.
_REP = 1
_REPCC = 2


@dataclass(frozen=True)
class NextInstructionOperandRecord:
    name: str


class NextInstructionOperandKind(OperandKind[NextInstructionOperand]):
    operand_type = NextInstructionOperand

    def record(self, operand: NextInstructionOperand, context: Context) -> str:
        return context.records.add(NextInstructionOperandRecord("Body"))

    def body_requires(self, operand: NextInstructionOperand, context: Context) -> int:
        """REP when the record's condition is the one that an alias of the prefix spells, else REPcc."""
        line = context.form.syntax_line(context.instruction.name, context.instruction.aliases)
        if not line.mnemonic_tables:
            return _REPCC
        condition = line.mnemonic_tables[0]
        values = condition.table.target.values
        spelled = {values[alias.value] for alias in context.instruction.aliases}
        return _REP if context.values[condition.name] in spelled else _REPCC
