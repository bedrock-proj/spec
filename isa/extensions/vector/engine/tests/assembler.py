"""Unit tests for VECTOR's part of the assembler: the per-element address of VGATHER and its displacement, and the
scale that names a register group (Instruction Statements section, U-280, U-281, U-285).

VGATHER is XXLONG: 11 LLLL (length 6 + payload bytes, L = length - 3) and the 42 bits of its form. The payload
follows, least significant byte first.
"""

from __future__ import annotations

import shutil
from pathlib import Path as FsPath

import pytest

from bedrock.assembler import Assembler
from bedrock.specification import load_isa, read_isa

SPEC_ROOT = FsPath(__file__).resolve().parents[5]

# VGATHER.B P1, P2, [R1 + V3 ...], V4 with form bits 1111111000000100 11 (scaled) or 10 (not scaled), z 00, R1, P1,
# P2, V4, V3.
SCALED_B = bytes([0b1100_1111, 0b1111_1000, 0b0001_0011, 0b0000_0100, 0b0100_1000, 0b1000_0011])
UNSCALED_B = bytes([0b1100_1111, 0b1111_1000, 0b0001_0010, 0b0000_0100, 0b0100_1000, 0b1000_0011])
# VGATHER.Q P1, P2, [R1 + V3 * 8 + disp8], V4: L 0100, form bits ...010100, z 11.
DISP8_Q = bytes([0b1101_0011, 0b1111_1000, 0b0001_0100, 0b1100_0100, 0b0100_1000, 0b1000_0011])
# VGATHER.Q P1, P2, [R1 + V3 * 8 + disp64], V4: L 1011, form bits ...010111, z 11.
DISP64_Q = bytes([0b1110_1111, 0b1111_1000, 0b0001_0111, 0b1100_0100, 0b0100_1000, 0b1000_0011])


@pytest.fixture(scope="module")
def assembler() -> Assembler:
    return Assembler(load_isa(SPEC_ROOT, include_extensions=True))


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        # The spelling picks the form: with `* 1` the scaled form, without it the form that has no scale (U-281).
        ("VGATHER.B P1, P2, [R1 + V3 * 1], V4", SCALED_B),
        ("VGATHER.B P1, P2, [R1 + V3], V4", UNSCALED_B),
        # [base + stride]: form bits ...010000, z 11, 0, R1, P1, P2, R2, V4.
        (
            "VGATHER.Q P1, P2, [R1 + R2], V4",
            bytes([0b1100_1111, 0b1111_1000, 0b0001_0000, 0b1100_0010, 0b0010_0100, 0b0100_0100]),
        ),
        # [index] at L: form bits ...010001000000, P1, P2, V4, V3.
        (
            "VGATHER.L P1, P2, [V3], V4",
            bytes([0b1100_1111, 0b1111_1000, 0b0001_0001, 0b0000_0000, 0b0100_1000, 0b1000_0011]),
        ),
    ],
)
def test_address_writes_each_part_as_its_operand(assembler: Assembler, line: str, expected: bytes) -> None:
    assert assembler.assemble(line).data == expected


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("VGATHER.Q P1, P2, [R1 + V3 * 8 + 16], V4", DISP8_Q + bytes([16])),
        # A displacement has the width 64, where 0xFFFFFFFFFFFFFFFF and -1 are the same value.
        ("VGATHER.Q P1, P2, [R1 + V3 * 8 + -1], V4", DISP8_Q + bytes([0xFF])),
        ("VGATHER.Q P1, P2, [R1 + V3 * 8 + 0xFFFFFFFFFFFFFFFF], V4", DISP8_Q + bytes([0xFF])),
        ("VGATHER.Q P1, P2, [R1 + V3 * 8 + 0x123456789], V4", DISP64_Q + (0x123456789).to_bytes(8, "little")),
    ],
)
def test_displacement_takes_the_shortest_payload_at_the_address_width(
    assembler: Assembler, line: str, expected: bytes
) -> None:
    assert assembler.assemble(line).data == expected


@pytest.mark.parametrize(
    "line",
    [
        # The scale of a Q element is 8.
        "VGATHER.Q P1, P2, [R1 + V3 * 1], V4",
        # The address and the destination may not name the same register.
        "VGATHER.B P1, P2, [R1 + V3], V3",
        # The scale of the PMOV EA operand is the width of a predicate register, which the implementation gives.
        "PMOV [DS:R1 + R2 * 4 + 16], P3",
    ],
)
def test_line_that_breaks_the_operands_is_an_error(assembler: Assembler, line: str) -> None:
    with pytest.raises(ValueError, match="no encoding takes it"):
        assembler.assemble(line)


def test_scale_of_an_implementation_width_is_the_register_group(assembler: Assembler) -> None:
    # XXLONG L 0110, PMOV form 0 with P3; EA 0111000 (EXT, 2-byte descriptor, disp8); SEGIDX 1 000 (DS) 0010 R1 R2;
    # disp8 16.
    found = assembler.assemble("PMOV [DS:R1 + R2 * PREDICATE + 16], P3")
    assert found.data == bytes(
        [0b1101_1011, 0b1111_1000, 0b0000_1100, 0b0000_0000, 0b0000_0001, 0b1011_1000, 0b1000_0010, 0b0001_0010, 16]
    )


def test_restriction_on_a_part_of_the_address_holds_for_the_address(tmp_path: FsPath) -> None:
    shutil.copytree(SPEC_ROOT / "isa", tmp_path / "isa", ignore=shutil.ignore_patterns("__pycache__"))
    declaration = tmp_path / "isa/extensions/vector/instructions/vgather/instruction.yaml"
    text = declaration.read_text(encoding="utf-8")
    declaration.write_text(text.replace("operands: [address, dst]", "operands: [index, dst]"), encoding="utf-8")
    assembler = Assembler(load_isa(tmp_path, include_extensions=True))
    assert assembler.assemble("VGATHER.B P1, P2, [R1 + V3], V4").data == UNSCALED_B
    with pytest.raises(ValueError, match="no encoding takes it"):
        assembler.assemble("VGATHER.B P1, P2, [R1 + V3], V3")


def test_address_names_its_parts_without_the_whole_spec_checks() -> None:
    # The assembler command reads the spec without running the checks of the whole ISA.
    assembler = Assembler(read_isa(SPEC_ROOT, include_extensions=True))
    assert assembler.assemble("VGATHER.B P1, P2, [R1 + V3], V4").data == UNSCALED_B
