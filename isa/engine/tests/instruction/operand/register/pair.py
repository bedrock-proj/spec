from __future__ import annotations

from bedrock.declaration.path import Path
from bedrock.instruction import Instruction
from bedrock.instruction.operand.ea import EaOperand
from bedrock.specification import Isa


def test_an_operand_named_by_its_width_reads_both_registers_of_a_pair(isa_spec: Isa) -> None:
    # LDP <ea>, PAIRn reads the 16-byte value at the address into the pair of 64-bit registers (LDP semantics).
    (form,) = isa_spec.require(Path.parse("isa/instructions/LDP"), Instruction).forms
    memory = form.operands_by_name["memory"]
    assert isinstance(memory, EaOperand)
    assert memory.resolve_value_bits(form.operands_by_name, None, "LDP") == 128
