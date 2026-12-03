"""Register operands: one that a field selects from a group, and one that the form fixes."""

from __future__ import annotations

from bedrock.errors import LoadError
from bedrock.instruction.operand.fixed_register import FixedRegisterOperand
from bedrock.instruction.operand.group.register import RegisterOperand
from bedrock.instruction.operand.group.register_pair import RegisterPairOperand
from bedrock.tablegen.operand import Context, OperandRenderer
from bedrock.tablegen.register import Registers, register_name


class RegisterRenderer(OperandRenderer[RegisterOperand]):
    operand_type = RegisterOperand

    def operand(self, operand: RegisterOperand, context: Context) -> str:
        if operand.allowed is not None or operand.excluded is not None:
            raise LoadError(f"{context.where}: the TableGen generator does not take a register field with a constraint")
        group = operand.group.get()
        name = "Reg" + Registers.group_class(group)
        return context.definitions.define(name, f"BedrockRegOperand<{Registers.group_class(group)}>")


class RegisterPairRenderer(OperandRenderer[RegisterPairOperand]):
    """A field that selects a register pair of a group by its pair index."""

    operand_type = RegisterPairOperand

    def operand(self, operand: RegisterPairOperand, context: Context) -> str:
        if operand.allowed is not None or operand.excluded is not None:
            raise LoadError(f"{context.where}: the TableGen generator does not take a pair field with a constraint")
        pairs = Registers.pair_class(operand.group.get())
        return context.definitions.define("Reg" + pairs, f"BedrockRegOperand<{pairs}>")


class FixedRegisterRenderer(OperandRenderer[FixedRegisterOperand]):
    operand_type = FixedRegisterOperand

    def operand(self, operand: FixedRegisterOperand, context: Context) -> str:
        register = operand.target.get()
        rc = context.definitions.registers.fixed_class(register)
        return context.definitions.define("Reg" + rc, f"BedrockFixedRegOperand<{rc}, {register_name(register)}>")
