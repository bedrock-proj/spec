"""The bytes of one instruction statement (Encoding chapter, assembler/statement-encoding). Expected bytes follow the
declarations by hand: the framing with L = length - 3, the form's encoding with each field letter set, then the
extended descriptors, the EA payloads and the form's payloads little-endian, then the padding.
"""

from __future__ import annotations

import pytest

from bedrock.statement.assemble import Assembler, PayloadField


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
        # XXLONG 110011 (L = 3: 6 bytes) + 111111100000010010 (no scale) z=00 b=0001 p=0001 c=0010 v=00100 x=00011.
        ("VGATHER.B P1, P2, [R1 + V3], V4", [0xCF, 0xF8, 0b0001_0010, 0x04, 0x48, 0x83]),
        # The same with 111111100000010011 (scale).
        ("VGATHER.B P1, P2, [R1 + V3 * 1], V4", [0xCF, 0xF8, 0b0001_0011, 0x04, 0x48, 0x83]),
        # 110001 + 00001 z=10 s=0011 e=0110100 (EXT, 1-byte descriptor, no displacement), then 1 0011 100
        # (BASEPOSTINC, R3).
        ("ADD.L R3, [R3++]", [0b1100_0100, 0b0011_0001, 0b1011_0100, 0b1001_1100]),
    ],
)
def test_the_shortest_encoding_of_a_line(assembler: Assembler, line: str, expected: list[int]) -> None:
    assert assembler.assemble(line).data == bytes(expected)


def test_payloads_of_two_ea_operands_in_declaration_order(assembler: Assembler) -> None:
    # LONG 110100 (L = 4: 7 bytes) + 1111000100 z=11 s=1 0001 00 (GPRDISP, R1, disp8) d=1 0010 01 (GPRDISP, R2,
    # disp16), then the source's disp8s 4 and the destination's disp16s 0x100.
    found = assembler.assemble("MOV.Q [R1 + 4], [R2 + 0x100]")
    assert found.data == bytes([0b1101_0011, 0b1100_0100, 0b1110_0010, 0b0100_1001, 0x04, 0x00, 0x01])


def test_ea_payload_before_the_payload_of_the_form(assembler: Assembler) -> None:
    # MEDIUM 110011 (L = 3: 6 bytes) + 11100 z=11 0010 e=1 0001 00 (GPRDISP, R1, disp8), then the EA's disp8s 4, then
    # the form's imm16s 255.
    found = assembler.assemble("ADD.Q 255, [R1 + 4]")
    assert found.data == bytes([0b1100_1111, 0b1001_1001, 0b0100_0100, 0x04, 0xFF, 0x00])


def test_condition_in_the_mnemonic_and_a_target_from_the_address(assembler: Assembler) -> None:
    # SHORT 10 + Jcc form 0 11 c=0010 (EQ) i=0001 0000 (0x3010 - 0x3000).
    assert assembler.assemble("jeq 0x3010", address=0x3000).data == bytes([0b1011_0010, 0b0001_0000])


def test_statement_in_parentheses_follows(assembler: Assembler) -> None:
    # MEDIUM 110000 (L = 0) + 1110111110 c=0000 (T, the REP alias) r=0001; then ADD.L [R2++], R0: 110001 + 01001
    # z=10 d=0000 e=0110100 (EXT), then 1 0010 100 (BASEPOSTINC, R2).
    found = assembler.assemble("REP R1, (ADD.L [R2++], R0)")
    assert found.data == bytes([0xC3, 0xBE, 0x01, 0b1100_0101, 0b0011_0000, 0b0011_0100, 0b1001_0100])


def test_symbol_takes_the_width_it_is_given(assembler: Assembler) -> None:
    # 111000 (L = 8: 11 bytes), 111001 z=1 (Q) 1010, EA 00101 11 (PCDISP, disp64), then the displacement.
    found = assembler.assemble("JMP.Q [PC + target]", {"target": 64})
    assert found.data == bytes([0b1110_0011, 0b1001_1101, 0b0001_0111]) + bytes(8)
    assert found.payloads == (PayloadField("disp64", 3, 64),)


def test_symbol_in_a_payload_operand_of_the_form(assembler: Assembler) -> None:
    # 110100 (L = 4: 7 bytes), 111011110000000011 (CALL with the relative target imm32s), then the target.
    found = assembler.assemble("CALL function", {"function": 32})
    assert found.data == bytes([0b1101_0011, 0b1011_1100, 0b0000_0011]) + bytes(4)
    assert found.payloads == (PayloadField("imm32s", 3, 32),)


def test_symbol_without_a_width(assembler: Assembler) -> None:
    with pytest.raises(ValueError, match="no payload width for target"):
        assembler.assemble("JMP.Q [PC + target]")


def test_symbol_width_that_no_variant_has(assembler: Assembler) -> None:
    with pytest.raises(ValueError, match="no encoding takes it"):
        assembler.assemble("CALL function", {"function": 64})


def test_length_request_pads_with_zero_bytes(assembler: Assembler) -> None:
    plain = assembler.assemble("MOV.Q value, R0", {"value": 32})
    padded = assembler.assemble("LEN 11, MOV.Q value, R0", {"value": 32})
    assert len(plain.data) == 7
    assert padded.data[0] >> 2 == 0b11_1000
    assert padded.data[1:7] == plain.data[1:7]
    assert padded.data[7:] == bytes(4)
    assert padded.payloads == plain.payloads


@pytest.mark.parametrize("length", [18, 99])
def test_length_request_that_the_length_field_cannot_give(assembler: Assembler, length: int) -> None:
    with pytest.raises(ValueError, match=rf"\b{length}\b"):
        assembler.assemble(f"LEN {length}, MOV.Q 5, R0")


def test_size_that_no_form_takes(assembler: Assembler) -> None:
    with pytest.raises(ValueError, match="no encoding takes it"):
        assembler.assemble("JMP.B [PC + target]", {"target": 64})


def test_scale_of_an_implementation_width_is_the_group_identifier(assembler: Assembler) -> None:
    # XXLONG 110110 (L = 6: 9 bytes) + PMOV form 0 1111111000000011000000000000000 p=0011 (P3) e=0111000 (EXT, 2-byte
    # descriptor, disp8), then SEGIDX 1 000 (DS) 0010 b=0001 (R1) i=0010 (R2), then disp8s 16 (U-285).
    found = assembler.assemble("PMOV [DS:R1 + R2 * PREDICATE + 16], P3")
    assert found.data == bytes([0xDB, 0xF8, 0x0C, 0x00, 0x01, 0xB8, 0x82, 0x12, 0x10])


@pytest.mark.parametrize(
    "line",
    [
        # PMOV's scale is the identifier of the predicate registers, not an integer.
        "PMOV [DS:R1 + R2 * 7 + 16], P3",
        # The scale of the L operand is 4; 2 + 2 is an expression, not an integer literal with the value 4.
        "ADD.L 5, [DS:R1 + R2 * 2 + 2]",
    ],
)
def test_scale_takes_only_the_scale_of_the_operand(assembler: Assembler, line: str) -> None:
    with pytest.raises(ValueError, match="no encoding takes it"):
        assembler.assemble(line)


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        # LONG 110101 (L = 5: 8 bytes) + FADD form 1 1111100100 z=1 (D) 0010 d=0001 (F1) e=00111 10 (IMM, S), then the
        # S encoding 0x7FFFFFFF (U-284).
        ("FADD.D !S0x7FFFFFFF, F1", [0xD7, 0xE4, 0x90, 0x9E, 0xFF, 0xFF, 0xFF, 0x7F]),
        # 111001 (L = 9: 12 bytes) + 1111100100 z=0 (S) 0010 0001 e=00111 11 (IMM, D), then the D encoding.
        (
            "FADD.S !D0x0123456789ABCDEF, F1",
            [0xE7, 0xE4, 0x10, 0x9F, 0xEF, 0xCD, 0xAB, 0x89, 0x67, 0x45, 0x23, 0x01],
        ),
        # A NaN does not convert exactly to another format, so it keeps the D payload with its encoding.
        (
            "FADD.D !0x7FF8000000000001, F1",
            [0xE7, 0xE4, 0x90, 0x9F, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0xF8, 0x7F],
        ),
    ],
)
def test_floating_point_payload_in_the_format_the_line_gives(
    assembler: Assembler, line: str, expected: list[int]
) -> None:
    assert assembler.assemble(line).data == bytes(expected)
