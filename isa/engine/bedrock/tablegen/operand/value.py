"""Value operands: an immediate in a field or a payload, and a value that the form fixes."""

from __future__ import annotations

from bedrock.errors import LoadError
from bedrock.instruction.operand.fixed_immediate import FixedImmediateOperand
from bedrock.instruction.operand.immediate import ImmediateOperand
from bedrock.instruction.operand.place import Place
from bedrock.instruction.operand.relative_target import RelativeTargetOperand
from bedrock.tablegen.operand import Context, OperandRenderer
from bedrock.tablegen.td import string


class ImmediateRenderer(OperandRenderer[ImmediateOperand]):
    operand_type = ImmediateOperand

    def operand(self, operand: ImmediateOperand, context: Context) -> str:
        if operand.allowed is not None or operand.excluded is not None:
            raise LoadError(f"{context.where}: the TableGen generator does not take an immediate with a constraint")
        bits = context.field_bits(operand)
        signed = 1 if operand.signed else 0
        # Without a width the value is the integer that the bits give (U-280).
        width = context.width(operand) or 0
        payload = 1 if context.place(operand) is Place.PAYLOAD else 0
        name = f"Imm{bits}{'s' if signed else 'u'}W{width}{'Payload' if payload else ''}"
        return context.definitions.define(
            name, f"BedrockImmOperand<{string(name)}, {bits}, {signed}, {width}, {payload}>"
        )


class RelativeTargetRenderer(OperandRenderer[RelativeTargetOperand]):
    """A displacement from the instruction address; the assembly operand is the target address."""

    operand_type = RelativeTargetOperand

    def signed_payload(self, operand: RelativeTargetOperand) -> bool:
        return True

    def operand(self, operand: RelativeTargetOperand, context: Context) -> str:
        if operand.allowed is not None or operand.excluded is not None:
            raise LoadError(f"{context.where}: the TableGen generator does not take a target with a constraint")
        bits = context.field_bits(operand)
        if context.place(operand) is Place.PAYLOAD:
            name = f"Rel{bits}Payload"
            return context.definitions.define(name, f"BedrockRelOperand<{string(name)}, {bits}, 1, 0>")
        # A fixup writes whole little-endian bytes, which a header field holds only as one aligned byte.
        low, width = context.header_run(operand)
        if width != 8 or low % 8:
            raise LoadError(f"{context.where}: the relative field {operand.name} is not one aligned header byte")
        byte = (context.header_bits - low - width) // 8
        name = f"Rel{bits}Byte{byte}"
        return context.definitions.define(name, f"BedrockRelOperand<{string(name)}, {bits}, 0, {byte}>")


class FixedImmediateRenderer(OperandRenderer[FixedImmediateOperand]):
    operand_type = FixedImmediateOperand

    def operand(self, operand: FixedImmediateOperand, context: Context) -> str:
        value = operand.value
        name = f"FixedImm{'M' if value < 0 else ''}{abs(value)}"
        return context.definitions.define(name, f"BedrockFixedImmOperand<{string(name)}, {value}>")
