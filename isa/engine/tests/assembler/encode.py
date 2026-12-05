"""Unit tests for base ISA instruction encoding to bytes and relocation payloads (Encoding chapter)."""

from __future__ import annotations

from pathlib import Path as FsPath

import pytest

from bedrock.assembler import Assembler, PayloadField
from bedrock.assembler.statement import SymbolToken
from bedrock.specification import load_isa

SPEC_ROOT = FsPath(__file__).resolve().parents[4]


@pytest.fixture(scope="module")
def assembler() -> Assembler:
    return Assembler(load_isa(SPEC_ROOT, include_extensions=False))


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        # EXTRASHORT 0 + ADD form 0 0001110.
        ("ADD.Q 8, SP", [0b0000_1110]),
        # MEDIUM 110001 (L = 1: 4 bytes) + 00001 z=10 (L) s=0001 (R1) e=1 0010 00 (GPRDISP, R2, disp8), then 16.
        ("ADD.L R1, [R2 + 16]", [0b1100_0100, 0b0011_0000, 0b1100_1000, 16]),
        # 110010 (L = 2: 5 bytes) + 11100 z=11 (Q) 0010 e=000 0001 (GPR, R1), then imm16s 255.
        ("ADD.Q 255, [R1]", [0b1100_1011, 0b1001_1001, 0b0000_0001, 0xFF, 0x00]),
        # 110010 + 00001 z=11 s=0001 e=1 0010 01 (GPRDISP, R2, disp16), then disp16s 255.
        ("ADD.Q R1, [R2 + 255]", [0b1100_1000, 0b0011_1000, 0b1100_1001, 0xFF, 0x00]),
        # 110001 + 00001 z=10 s=0011 e=0110100 (EXT, 1-byte descriptor, no disp), then 1 0011 100 (BASEPOSTINC, R3).
        ("ADD.L R3, [R3++]", [0b1100_0100, 0b0011_0001, 0b1011_0100, 0b1001_1100]),
    ],
)
def test_shortest_encoding_bytes(assembler: Assembler, line: str, expected: list[int]) -> None:
    assert assembler.assemble(line).data == bytes(expected)


def test_payload_ordering_ea_and_form(assembler: Assembler) -> None:
    found = assembler.assemble("MOV.Q [R1 + 4], [R2 + 0x100]")
    assert found.data == bytes([0b1101_0011, 0b1100_0100, 0b1110_0010, 0b0100_1001, 0x04, 0x00, 0x01])

    imm_ea = assembler.assemble("ADD.Q 255, [R1 + 4]")
    assert imm_ea.data == bytes([0b1100_1111, 0b1001_1001, 0b0100_0100, 0x04, 0xFF, 0x00])


def test_mnemonic_condition_and_nested_statement(assembler: Assembler) -> None:
    assert assembler.assemble("jeq 0x3010", address=0x3000).data == bytes([0b1011_0010, 0b0001_0000])

    rep = assembler.assemble("REP R1, (ADD.L [R2++], R0)")
    assert rep.data == bytes([0xC3, 0xBE, 0x01, 0b1100_0101, 0b0011_0000, 0b0011_0100, 0b1001_0100])


def test_symbol_payloads_padding_and_error_cases(assembler: Assembler) -> None:
    jmp = assembler.assemble("JMP.Q [PC + target]", {"target": 64})
    assert jmp.data == bytes([0b1110_0011, 0b1001_1101, 0b0001_0111]) + bytes(8)
    assert jmp.payloads == (PayloadField("disp64", 3, 64),)

    call = assembler.assemble("CALL function", {"function": 32})
    assert call.data == bytes([0b1101_0011, 0b1011_1100, 0b0000_0011]) + bytes(4)
    assert call.payloads == (PayloadField("imm32s", 3, 32),)

    assert assembler.symbols("CALL `R1`@plt32") == frozenset({"`R1`@plt32"})
    assert assembler.symbol_refs("CALL `R1`@plt32") == frozenset({SymbolToken("R1", "plt32", True, "`R1`@plt32")})

    with pytest.raises(ValueError, match="no payload width for target"):
        assembler.assemble("JMP.Q [PC + target]")
    with pytest.raises(ValueError, match="no encoding takes it"):
        assembler.assemble("CALL function", {"function": 64})

    plain = assembler.assemble("MOV.Q value, R0", {"value": 32})
    padded = assembler.assemble("LEN 11, MOV.Q value, R0", {"value": 32})
    assert len(plain.data) == 7
    assert padded.data[0] >> 2 == 0b11_1000
    assert padded.data[1:7] == plain.data[1:7]
    assert padded.data[7:] == bytes(4)
    assert padded.payloads == plain.payloads

    for length in (18, 99):
        with pytest.raises(ValueError, match=rf"\b{length}\b"):
            assembler.assemble(f"LEN {length}, MOV.Q 5, R0")

    with pytest.raises(ValueError, match="no encoding takes it"):
        assembler.assemble("JMP.B [PC + target]", {"target": 64})
    with pytest.raises(ValueError, match="no encoding takes it"):
        assembler.assemble("ADD.L 5, [DS:R1 + R2 * 2 + 2]")
