"""Unit tests for FP's part of the assembler: floating-point values in an FEA immediate (Expressions and Literals
section, U-271, U-284).

FADD form 1 is LONG: 11 LLLL (length 4 + payload bytes, L = length - 3), 1111100100 z 0010 dddd eeeeeee. The FEA
immediate is eeeeeee = 00111 and its payload size (S 10, D 11). The payload follows, least significant byte first.
"""

from __future__ import annotations

from pathlib import Path as FsPath

import pytest

from bedrock.assembler import Assembler
from bedrock.assembler.extension import Hole
from bedrock.assembler.selection import build_templates
from bedrock.fp.assembler import Floats
from bedrock.fp.size import FloatFormat
from bedrock.specification import load_isa

SPEC_ROOT = FsPath(__file__).resolve().parents[5]

# FADD.S ..., F2: L 0101, z 0, F2, S payload.
FADD_S_F2_S = bytes([0b1101_0111, 0b1110_0100, 0b0001_0001, 0b0001_1110])
# FADD.D ..., F1: L 0101, z 1, F1, S payload.
FADD_D_F1_S = bytes([0b1101_0111, 0b1110_0100, 0b1001_0000, 0b1001_1110])
# FADD.D ..., F1: L 1001, z 1, F1, D payload.
FADD_D_F1_D = bytes([0b1110_0111, 0b1110_0100, 0b1001_0000, 0b1001_1111])
# FADD.S ..., F1: L 1001, z 0, F1, D payload.
FADD_S_F1_D = bytes([0b1110_0111, 0b1110_0100, 0b0001_0000, 0b1001_1111])


@pytest.fixture(scope="module")
def assembler() -> Assembler:
    return Assembler(load_isa(SPEC_ROOT, include_extensions=True))


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        # 0.1 rounds to the binary32 encoding 0x3DCCCCCD.
        ("FADD.S 0.1, F2", FADD_S_F2_S + (0x3DCCCCCD).to_bytes(4, "little")),
        # A hexadecimal floating constant: 1.5 * 2^1 = 3.
        ("FADD.S 0x1.8p1, F2", FADD_S_F2_S + (0x40400000).to_bytes(4, "little")),
        # Just above the midpoint of 1 and 1 + 2^-23: the value rounds up, not to the even 1.
        ("FADD.S 1.0000000596046447753906250001, F2", FADD_S_F2_S + (0x3F800001).to_bytes(4, "little")),
        # Above the largest finite binary32 value: an infinity.
        ("FADD.S 1e40, F2", FADD_S_F2_S + (0x7F800000).to_bytes(4, "little")),
    ],
)
def test_floating_constant_rounds_to_nearest_even_in_the_operation_format(
    assembler: Assembler, line: str, expected: bytes
) -> None:
    assert assembler.assemble(line).data == expected


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        # A binary32 quiet NaN in the S payload.
        ("FADD.S !0x7FC00000, F2", FADD_S_F2_S + (0x7FC00000).to_bytes(4, "little")),
        # A binary64 NaN converts exactly only to binary64, so it takes the D payload.
        ("FADD.D !0x7FF8000000000000, F1", FADD_D_F1_D + (0x7FF8000000000000).to_bytes(8, "little")),
    ],
)
def test_bit_pattern_is_an_encoding_in_the_operation_format(assembler: Assembler, line: str, expected: bytes) -> None:
    assert assembler.assemble(line).data == expected


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        # binary32 holds 1.5 exactly, so the shorter S payload takes it.
        ("FADD.D 1.5, F1", FADD_D_F1_S + (0x3FC00000).to_bytes(4, "little")),
        ("FADD.D -0.0, F1", FADD_D_F1_S + (0x80000000).to_bytes(4, "little")),
        # binary32 does not hold the binary64 value of 0.1, so only the D payload takes it.
        ("FADD.D 0.1, F1", FADD_D_F1_D + (0x3FB999999999999A).to_bytes(8, "little")),
    ],
)
def test_payload_of_a_narrower_format_takes_the_values_it_holds_exactly(
    assembler: Assembler, line: str, expected: bytes
) -> None:
    assert assembler.assemble(line).data == expected


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("FADD.D !S0x7FFFFFFF, F1", FADD_D_F1_S + (0x7FFFFFFF).to_bytes(4, "little")),
        ("FADD.S !D0x0123456789ABCDEF, F1", FADD_S_F1_D + (0x0123456789ABCDEF).to_bytes(8, "little")),
        ("FADD.D !s0x7FFFFFFF, F1", FADD_D_F1_S + (0x7FFFFFFF).to_bytes(4, "little")),
    ],
)
def test_named_bit_pattern_is_an_encoding_in_the_payload_format(
    assembler: Assembler, line: str, expected: bytes
) -> None:
    assert assembler.assemble(line).data == expected


@pytest.mark.parametrize(
    "line",
    [
        # A floating-point value is a floating constant; an integer literal is not one.
        "FADD.S 1, F2",
        # An encoding is less than 2^w for a format of w bits.
        "FADD.S !0x100000000, F2",
        "FADD.D !S0x100000000, F1",
        # The FEA immediate has no H payload.
        "FADD.D !H0x3C00, F1",
    ],
)
def test_value_that_no_payload_takes_is_an_error(assembler: Assembler, line: str) -> None:
    with pytest.raises(ValueError, match="no encoding takes it"):
        assembler.assemble(line)


def test_nan_takes_no_payload_of_another_format() -> None:
    wider = Floats(
        classes=frozenset({FloatFormat.BINARY16, FloatFormat.BINARY32}),
        named=frozenset({"D"}),
        operand=FloatFormat.BINARY32,
        payload=FloatFormat.BINARY64,
    )
    assert wider.read("!0x7FC00000") is None
    assert wider.read("1.5") == 0x3FF8000000000000


def test_each_value_set_takes_its_own_sample() -> None:
    isa = load_isa(SPEC_ROOT, include_extensions=True)
    found = [
        part.values
        for template in build_templates(isa)
        if template.instruction.name == "FADD"
        for group in template.groups
        for way in group
        for part in way.parts
        if isinstance(part, Hole) and isinstance(part.values, Floats)
    ]
    assert found
    for values in found:
        assert isinstance(values, Floats)
        assert values.read(values.sample()) is not None
        assert values.single().read(values.single().sample()) is not None
