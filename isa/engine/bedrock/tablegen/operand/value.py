"""Value operands: an immediate in a field or a payload, and a value that the form fixes."""

from __future__ import annotations

from bedrock.errors import LoadError
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.control_register import ControlRegisterOperand
from bedrock.instruction.operand.cpuid_index import CpuidIndexOperand
from bedrock.instruction.operand.fixed_immediate import FixedImmediateOperand
from bedrock.instruction.operand.immediate import ImmediateOperand
from bedrock.instruction.operand.place import Place
from bedrock.instruction.operand.relative_target import RelativeTargetOperand
from bedrock.tablegen.operand import Context, OperandRenderer
from bedrock.tablegen.td import string


def immediate_operand(operand: Operand, context: Context, signed: bool, width: int) -> str:
    """An operand that a line writes as an expression: its bits, signedness and width, and the set of values that
    decode takes for it (design D3). A width of 0 is the integer that the bits give (U-280).
    """
    bits = context.field_bits(operand)
    payload = context.place(operand) is Place.PAYLOAD
    allowed = context.definitions.allowed_set(context.allowed(operand))
    name = f"Imm{bits}{'s' if signed else 'u'}W{width}{'Payload' if payload else ''}{f'A{allowed}' if allowed else ''}"
    return context.definitions.define(
        name, f"BedrockImmOperand<{string(name)}, {bits}, {int(signed)}, {width}, {int(payload)}, {allowed}>"
    )


class ImmediateRenderer(OperandRenderer[ImmediateOperand]):
    operand_type = ImmediateOperand

    def operand(self, operand: ImmediateOperand, context: Context) -> str:
        return immediate_operand(operand, context, operand.signed, context.width(operand) or 0)


class CpuidIndexRenderer(OperandRenderer[CpuidIndexOperand]):
    """An index of a CPUID leaf (RDPMC's counter ID), written as an expression."""

    operand_type = CpuidIndexOperand

    def operand(self, operand: CpuidIndexOperand, context: Context) -> str:
        return immediate_operand(operand, context, False, 0)


class ControlRegisterRenderer(OperandRenderer[ControlRegisterOperand]):
    """A control register selector (RDCR, WRCR), written as an expression."""

    operand_type = ControlRegisterOperand

    def operand(self, operand: ControlRegisterOperand, context: Context) -> str:
        return immediate_operand(operand, context, False, 0)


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
