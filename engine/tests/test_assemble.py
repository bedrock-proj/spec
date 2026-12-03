"""The encoding of one instruction statement. Expected bytes follow the declarations by hand: framing, then the
form's encoding with each field letter set, then the payloads, then the padding.
"""

from __future__ import annotations

from functools import cache
from pathlib import Path

import pytest

from bedrock.instruction.assemble import PayloadField, assemble
from bedrock.isa import IsaSpec, load_isa

SPEC = Path(__file__).resolve().parents[2]


@cache
def spec() -> IsaSpec:
    return load_isa(SPEC)


def test_one_byte_form() -> None:
    assert assemble(spec().registry, "NOP").data == bytes([0b0000_0001])


def test_size_suffix_and_ea_payload() -> None:
    # 111000 (L = 8: 11 bytes), 111001 z=1 (Q) 1010, EA 00101 11 (PCDISP, 64-bit displacement), then the displacement.
    found = assemble(spec().registry, "JMP.Q [PC + disp64]")
    assert found.data == bytes([0b1110_0011, 0b1001_1101, 0b0001_0111]) + bytes(8)
    assert found.payloads == (PayloadField("disp64", 3, 64),)


def test_register_of_an_ea_form() -> None:
    # 110000 (L = 0: 3 bytes), 11101000010, EA 000 0000 (GPR, R0).
    assert assemble(spec().registry, "CALL [R0]").data == bytes([0b1100_0011, 0b1010_0001, 0b0000_0000])


def test_payload_operand_of_the_form() -> None:
    # 110100 (L = 4: 7 bytes), 111011110000000011 (CALL with a 32-bit relative target), then the target.
    found = assemble(spec().registry, "CALL imm32s")
    assert found.data == bytes([0b1101_0011, 0b1011_1100, 0b0000_0011]) + bytes(4)
    assert found.payloads == (PayloadField("imm32s", 3, 32),)


def test_payload_operand_width_that_no_variant_has() -> None:
    with pytest.raises(ValueError, match="no form of CALL"):
        assemble(spec().registry, "CALL imm64s")


def test_length_request_pads_with_zero_bytes() -> None:
    plain = assemble(spec().registry, "MOV.Q imm32s, R0")
    padded = assemble(spec().registry, "LEN 11, MOV.Q imm32s, R0")
    assert len(plain.data) == 7
    assert padded.data[0] >> 2 == 0b11_1000
    assert padded.data[1:7] == plain.data[1:7]
    assert padded.data[7:] == bytes(4)
    assert padded.payloads == plain.payloads


def test_size_that_no_form_takes() -> None:
    with pytest.raises(ValueError, match="no form of JMP"):
        assemble(spec().registry, "JMP.B [PC + disp64]")
