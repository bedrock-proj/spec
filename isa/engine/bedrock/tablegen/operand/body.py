"""The body of a repeat: the instruction that follows, written as an instruction statement in parentheses."""

from __future__ import annotations

from bedrock.instruction.operand.next_instruction import NextInstructionOperand
from bedrock.tablegen.operand import Context, OperandRenderer

# The eligibility that a body needs (BodyRequires in the target's BedrockClasses.td).
REP_BODY = 1
REPCC_BODY = 2


class NextInstructionRenderer(OperandRenderer[NextInstructionOperand]):
    operand_type = NextInstructionOperand

    def operand(self, operand: NextInstructionOperand, context: Context) -> str:
        return context.definitions.define("Body", "BedrockBodyOperand")

    def record_lines(self, operand: NextInstructionOperand, context: Context) -> list[str]:
        """The spelling that an alias of the instruction fixes (REP for REPcc with condition T) takes a REP eligible
        body; each other value of the mnemonic operand takes a REPcc eligible body (Repeated Scalar Execution chapter,
        Repeat Eligibility).
        """
        fixed = context.form.mnemonic_operand(context.where)
        rep = fixed is not None and any(
            alias.value == context.choices[fixed.name].name for alias in context.instruction.aliases
        )
        return [f"let BodyRequires = {REP_BODY if rep else REPCC_BODY};"]
