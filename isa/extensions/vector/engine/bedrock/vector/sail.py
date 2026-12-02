"""VECTOR's part of the Sail model: the argument of the per-element address operand of VGATHER and VSCATTER, a value
of the element_address struct of the VECTOR Sail.
"""

from __future__ import annotations

from bedrock.instruction.operand import Operand
from bedrock.isa import IsaSpec
from bedrock.vector.operand.address import AddressOperand


def operand_argument(spec: IsaSpec, operand: Operand, ops: str, memory_operand: int | None) -> str | None:
    """The element_address of an address operand from the operands it names, in the struct ops, with its
    memory-operand number.
    """
    if not isinstance(operand, AddressOperand):
        return None
    assert memory_operand is not None

    def register(part: object) -> str:
        if part is None:
            return "None()"
        named = part.get()  # type: ignore[attr-defined]
        return f"Some({named.group.get().identity}({ops}.{named.name}))"

    displacement = "sail_zeros(64)" if operand.displacement is None else f"{ops}.{operand.displacement.name}"
    return (
        f"struct {{base = {register(operand.base)}, stride = {register(operand.stride)},"
        f" index = {register(operand.index)}, scaled = {'true' if operand.scaled else 'false'},"
        f" displacement = {displacement}, memory_operand = {memory_operand}}} : element_address"
    )
