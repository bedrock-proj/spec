"""The Sail bodies of the base integer instructions: the results, events and FLAGS that their descriptions give.

FLAGS.bits holds V in bit 0, C in bit 1, N in bit 2 and Z in bit 3.
"""

from __future__ import annotations

from typing import Any

import pytest
from sail_scenarios import PAGED, stepped, store

from bedrock.statement.assemble import Assembler

# The state of a scenario that reads or writes memory: data at physical address 0x2000 through DS, without paging.
_MEMORY = """
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          DS = Mk_SEGMENT_value(0x0000000000003FFE);"""

_DATA = "Memory(implicit_location(ref DS, 0x0000000000002000))"


def _run(shared_tree: Any, instruction: str, setup: str, call: str, result: str, result_type: str) -> str:
    """The value of result after setup and call in a tree with instruction, or the event that call raises."""
    tree = shared_tree([instruction])
    scenario = f"""
        val scenario : unit -> (event, {result_type})
        function scenario() = {{
          {setup}
          let raised : event = try {{ {call}; SINGLE_STEP }} catch {{ Event(found, _) => found }};
          (raised, {result})
        }}
    """
    return tree.evaluate(scenario, "scenario()")


def _registers(**values: str) -> str:
    return " ".join(f"{name} = {value};" for name, value in values.items())


@pytest.mark.parametrize(
    ("size", "dst", "expected"),
    [
        # B -5 gives 5; a register destination receives the result sign-extended.
        (8, "0x00000000000000FB", "0x0000000000000005"),
        # The most negative value wraps to itself and does not trap.
        (8, "0x0000000000000080", "0xFFFFFFFFFFFFFF80"),
        (32, "0xFFFFFFFF80000000", "0xFFFFFFFF80000000"),
    ],
)
def test_abs_writes_the_sign_extended_absolute_value(shared_tree: Any, size: int, dst: str, expected: str) -> None:
    result = _run(shared_tree, "abs", _registers(R1=dst), f"ABS({size}, GENERAL(ref R1))", "R1", "bits(64)")
    assert result == f"(SINGLE_STEP, {expected})"


def test_neg_writes_the_zero_extended_negation(shared_tree: Any) -> None:
    # Data in Registers: NEG does not state that it sign-extends, so B -1 is 0xFF zero-extended.
    result = _run(shared_tree, "neg", _registers(R1="0xFFFFFFFFFFFFFF01"), "NEG(8, GENERAL(ref R1))", "R1", "bits(64)")
    assert result == "(SINGLE_STEP, 0x00000000000000FF)"


def test_sub_writes_the_modular_difference(shared_tree: Any) -> None:
    setup = _registers(R1="0x0000000000000002", R2="0xFFFFFFFF00000001")
    result = _run(shared_tree, "sub", setup, "SUB(32, GENERAL(ref R1), GENERAL(ref R2))", "R2", "bits(64)")
    assert result == "(SINGLE_STEP, 0x00000000FFFFFFFF)"


@pytest.mark.parametrize(
    ("dst", "src", "flags", "expected"),
    [
        # 0x01 - 0x01 - borrow 1 = -1: the result 0xFF, N and the borrow C.
        ("0x0000000000000001", "0x0000000000000001", "0x0002", "0x00000000000000FF, 0x0006"),
        # Without an incoming borrow, 0x80 - 0x01 = 0x7F leaves the signed B range: V.
        ("0x0000000000000080", "0x0000000000000001", "0x000C", "0x000000000000007F, 0x0001"),
    ],
)
def test_sbb_subtracts_the_incoming_borrow_and_writes_the_flags_of_the_difference(
    shared_tree: Any, dst: str, src: str, flags: str, expected: str
) -> None:
    setup = f"FLAGS = Mk_FLAGS_value({flags}); " + _registers(R1=src, R2=dst)
    result = _run(
        shared_tree,
        "sbb",
        setup,
        "SBB(8, GENERAL(ref R1), GENERAL(ref R2))",
        "(R2, FLAGS.bits)",
        "(bits(64), bits(16))",
    )
    assert result == f"(SINGLE_STEP, ({expected}))"


@pytest.mark.parametrize(
    ("instruction", "dst", "expected"),
    [
        ("inc", "0xFFFFFFFFFFFFFFFF", "0x0000000000000000"),
        ("dec", "0x0000000000000000", "0x00000000000000FF"),
    ],
)
def test_inc_and_dec_add_or_subtract_one_modulo_the_width(
    shared_tree: Any, instruction: str, dst: str, expected: str
) -> None:
    result = _run(
        shared_tree, instruction, _registers(R1=dst), f"{instruction.upper()}(8, GENERAL(ref R1))", "R1", "bits(64)"
    )
    assert result == f"(SINGLE_STEP, {expected})"


@pytest.mark.parametrize(
    ("instruction", "dst", "expected"),
    [
        # 0x7F + 1 = 0x80: N and V.
        ("incf", "0x000000000000007F", "0x0000000000000080, 0x0005"),
        # 0xFF + 1 = 2^8: the result 0, Z and C.
        ("incf", "0x00000000000000FF", "0x0000000000000000, 0x000A"),
        # 0x00 - 1 = -1: the result 0xFF, N and the borrow C.
        ("decf", "0x0000000000000000", "0x00000000000000FF, 0x0006"),
        # 0x80 - 1 = 0x7F leaves the signed B range: V.
        ("decf", "0x0000000000000080", "0x000000000000007F, 0x0001"),
    ],
)
def test_incf_and_decf_write_the_flags_of_the_result(
    shared_tree: Any, instruction: str, dst: str, expected: str
) -> None:
    setup = "FLAGS = Mk_FLAGS_value(0x0000); " + _registers(R1=dst)
    call = f"{instruction.upper()}(8, GENERAL(ref R1))"
    result = _run(shared_tree, instruction, setup, call, "(R1, FLAGS.bits)", "(bits(64), bits(16))")
    assert result == f"(SINGLE_STEP, ({expected}))"


@pytest.mark.parametrize(
    ("lhs", "rhs", "expected"),
    [
        # Flags of an Integer Result: the two CMP examples, B lhs - rhs.
        ("0x0000000000000001", "0x0000000000000002", "0x0006, 0x00000000000000FF"),
        ("0x0000000000000080", "0x0000000000000001", "0x0001, 0x000000000000007F"),
    ],
)
def test_cmp_writes_the_flags_of_the_difference_and_observes_it(
    shared_tree: Any, lhs: str, rhs: str, expected: str
) -> None:
    # The difference is the REPcc observed value; neither operand changes.
    setup = "FLAGS = Mk_FLAGS_value(0x0000); " + _registers(R1=rhs, R2=lhs)
    result = _run(
        shared_tree,
        "cmp",
        setup,
        "CMP(8, GENERAL(ref R1), GENERAL(ref R2))",
        "(FLAGS.bits, repeat_observed, R1, R2)",
        "(bits(16), bits(64), bits(64), bits(64))",
    )
    assert result == f"(SINGLE_STEP, ({expected}, {rhs}, {lhs}))"


@pytest.mark.parametrize(
    ("size", "dst", "src", "expected"),
    [
        # B 0x10 * 0x10 = 0x100: the low half is 0.
        (8, "0x0000000000000010", "0x0000000000000010", "0x0000000000000000"),
        # W 0xFFFF * 0xFFFF = 0xFFFE0001.
        (16, "0x000000000000FFFF", "0x000000000000FFFF", "0x0000000000000001"),
    ],
)
def test_mul_writes_the_low_half_of_the_product(shared_tree: Any, size: int, dst: str, src: str, expected: str) -> None:
    setup = _registers(R1=src, R2=dst)
    result = _run(shared_tree, "mul", setup, f"MUL({size}, GENERAL(ref R1), GENERAL(ref R2))", "R2", "bits(64)")
    assert result == f"(SINGLE_STEP, {expected})"


@pytest.mark.parametrize(
    ("instruction", "dst", "src", "expected"),
    [
        # -2 * 3 = -6: the high half of the signed product is all ones.
        ("mulhs", "0xFFFFFFFFFFFFFFFE", "0x0000000000000003", "0xFFFFFFFFFFFFFFFF"),
        # 2^62 * 4 = 2^64.
        ("mulhs", "0x4000000000000000", "0x0000000000000004", "0x0000000000000001"),
        # A signed destination -1 by an unsigned source 2 is -2.
        ("mulhsu", "0xFFFFFFFFFFFFFFFF", "0x0000000000000002", "0xFFFFFFFFFFFFFFFF"),
        # An unsigned source 2^64 - 1 by a signed destination 1.
        ("mulhsu", "0x0000000000000001", "0xFFFFFFFFFFFFFFFF", "0x0000000000000000"),
        # (2^64 - 1) * 2 = 2^65 - 2 unsigned.
        ("mulhu", "0xFFFFFFFFFFFFFFFF", "0x0000000000000002", "0x0000000000000001"),
    ],
)
def test_a_multiply_high_writes_the_high_half_of_the_product(
    shared_tree: Any, instruction: str, dst: str, src: str, expected: str
) -> None:
    setup = _registers(R1=src, R2=dst)
    call = f"{instruction.upper()}(GENERAL(ref R1), GENERAL(ref R2))"
    result = _run(shared_tree, instruction, setup, call, "R2", "bits(64)")
    assert result == f"(SINGLE_STEP, {expected})"


@pytest.mark.parametrize(
    ("instruction", "expected"),
    [
        # 0x05 + 0x03 * 0x04 = 0x11.
        ("madd", "0x0000000000000011"),
        # 0x05 - 0x03 * 0x04 = -7: the low B bits 0xF9, zero-extended.
        ("msub", "0x00000000000000F9"),
    ],
)
def test_madd_and_msub_add_or_subtract_the_product_to_the_destination(
    shared_tree: Any, instruction: str, expected: str
) -> None:
    setup = _registers(R1="0x0000000000000003", R2="0x0000000000000004", R3="0xFFFFFFFFFFFFFF05")
    call = f"{instruction.upper()}(8, GENERAL(ref R1), GENERAL(ref R2), GENERAL(ref R3))"
    result = _run(shared_tree, instruction, setup, call, "R3", "bits(64)")
    assert result == f"(SINGLE_STEP, {expected})"


@pytest.mark.parametrize(
    ("instruction", "dividend", "divisor", "expected"),
    [
        # B -7 / 2: the quotient -3 truncates toward zero and is sign-extended.
        ("divs", "0x00000000000000F9", "0x0000000000000002", "SINGLE_STEP, 0xFFFFFFFFFFFFFFFD"),
        ("divs", "0x00000000000000F9", "0x0000000000000000", "DIVIDE_BY_ZERO, 0x00000000000000F9"),
        ("divs", "0x0000000000000080", "0x00000000000000FF", "SIGNED_DIVIDE_OVERFLOW, 0x0000000000000080"),
        # B -7 rem 2: the remainder -1 has the sign of the dividend and is sign-extended.
        ("mods", "0x00000000000000F9", "0x0000000000000002", "SINGLE_STEP, 0xFFFFFFFFFFFFFFFF"),
        ("mods", "0x00000000000000F9", "0x0000000000000000", "DIVIDE_BY_ZERO, 0x00000000000000F9"),
        ("mods", "0x0000000000000080", "0x00000000000000FF", "SIGNED_DIVIDE_OVERFLOW, 0x0000000000000080"),
        # B 249 / 2 = 124 and 249 mod 2 = 1, unsigned.
        ("divu", "0x00000000000000F9", "0x0000000000000002", "SINGLE_STEP, 0x000000000000007C"),
        ("divu", "0x00000000000000F9", "0x0000000000000000", "DIVIDE_BY_ZERO, 0x00000000000000F9"),
        ("modu", "0x00000000000000F9", "0x0000000000000002", "SINGLE_STEP, 0x0000000000000001"),
        ("modu", "0x00000000000000F9", "0x0000000000000000", "DIVIDE_BY_ZERO, 0x00000000000000F9"),
    ],
)
def test_a_division_writes_its_quotient_or_remainder_or_raises_its_event(
    shared_tree: Any, instruction: str, dividend: str, divisor: str, expected: str
) -> None:
    setup = _registers(R1=divisor, R2=dividend)
    call = f"{instruction.upper()}(8, GENERAL(ref R1), GENERAL(ref R2))"
    assert _run(shared_tree, instruction, setup, call, "R2", "bits(64)") == f"({expected})"


@pytest.mark.parametrize(
    ("divisor", "expected"),
    [
        # B 249 / 2: the quotient 124 and the remainder 1.
        ("0x0000000000000002", "(SINGLE_STEP, (0x000000000000007C, 0x0000000000000001))"),
        ("0x0000000000000000", "(DIVIDE_BY_ZERO, (0x00000000000000F9, 0x1111111111111111))"),
    ],
)
def test_divmodu_writes_the_quotient_and_the_remainder(shared_tree: Any, divisor: str, expected: str) -> None:
    setup = _registers(R1=divisor, R2="0x00000000000000F9", R3="0x1111111111111111")
    call = "DIVMODU(8, GENERAL(ref R1), GENERAL(ref R2), GENERAL(ref R3))"
    assert _run(shared_tree, "divmodu", setup, call, "(R2, R3)", "(bits(64), bits(64))") == expected


@pytest.mark.parametrize(
    ("instruction", "src", "dst", "expected"),
    [
        # Signed: -1 and 1 give 1 for MAXS and -1, sign-extended, for MINS.
        ("maxs", "0x0000000000000001", "0x00000000000000FF", "0x0000000000000001"),
        ("mins", "0x0000000000000001", "0x00000000000000FF", "0xFFFFFFFFFFFFFFFF"),
        # Unsigned: 255 and 1 give 255, zero-extended, for MAXU and 1 for MINU.
        ("maxu", "0x0000000000000001", "0xFFFFFFFFFFFFFFFF", "0x00000000000000FF"),
        ("minu", "0x0000000000000001", "0x00000000000000FF", "0x0000000000000001"),
    ],
)
def test_a_maximum_or_minimum_writes_the_greater_or_lesser_operand(
    shared_tree: Any, instruction: str, src: str, dst: str, expected: str
) -> None:
    setup = _registers(R1=src, R2=dst)
    call = f"{instruction.upper()}(8, GENERAL(ref R1), GENERAL(ref R2))"
    assert _run(shared_tree, instruction, setup, call, "R2", "bits(64)") == f"(SINGLE_STEP, {expected})"


@pytest.mark.parametrize(
    ("instruction", "expected"),
    [
        ("and", "0x000000000000F000"),
        ("or", "0x000000000000FFF0"),
        ("xor", "0x0000000000000FF0"),
        ("bic", "0x00000000000000F0"),
    ],
)
def test_a_logical_instruction_writes_the_bitwise_result(shared_tree: Any, instruction: str, expected: str) -> None:
    # W destination 0xF0F0 and source 0xFF00; the register write zero-extends the result.
    setup = _registers(R1="0x000000000000FF00", R2="0xFFFFFFFFFFFFF0F0")
    call = f"{instruction.upper()}(16, GENERAL(ref R1), GENERAL(ref R2))"
    assert _run(shared_tree, instruction, setup, call, "R2", "bits(64)") == f"(SINGLE_STEP, {expected})"


def test_not_writes_the_complement(shared_tree: Any) -> None:
    result = _run(shared_tree, "not", _registers(R1="0xFFFFFFFFFFFFF0F0"), "NOT(16, GENERAL(ref R1))", "R1", "bits(64)")
    assert result == "(SINGLE_STEP, 0x0000000000000F0F)"


@pytest.mark.parametrize(
    ("instruction", "count", "expected"),
    [
        # B 0x81 with the count 9: the effective count is 9 mod 8 = 1.
        ("shl", "0x0000000000000009", "0x0000000000000002"),
        ("shr", "0x0000000000000009", "0x0000000000000040"),
        ("sar", "0x0000000000000009", "0xFFFFFFFFFFFFFFC0"),
        ("rol", "0x0000000000000009", "0x0000000000000003"),
        ("ror", "0x0000000000000009", "0x00000000000000C0"),
        # The effective count 0 leaves the B value and still writes the destination.
        ("shl", "0x0000000000000008", "0x0000000000000081"),
        ("sar", "0x0000000000000008", "0xFFFFFFFFFFFFFF81"),
        ("rol", "0x0000000000000008", "0x0000000000000081"),
    ],
)
def test_a_shift_or_rotate_moves_the_bits_by_the_count_modulo_the_width(
    shared_tree: Any, instruction: str, count: str, expected: str
) -> None:
    setup = _registers(R1=count, R2="0xFFFFFFFFFFFFFF81")
    call = f"{instruction.upper()}(8, GENERAL(ref R1), GENERAL(ref R2))"
    assert _run(shared_tree, instruction, setup, call, "R2", "bits(64)") == f"(SINGLE_STEP, {expected})"


@pytest.mark.parametrize(
    ("dst", "expected"),
    [
        # Bits: the bit index 77 selects bit 13. The clear bit gives Z and the observed value 0, its old value.
        ("0x0000000000000000", "0x0000000000002000, 0x0008, 0x0000000000000000"),
        # A set bit stays set and gives Z 0 and the observed value 1.
        ("0x0000000000002000", "0x0000000000002000, 0x0000, 0x0000000000000001"),
    ],
)
def test_bset_sets_the_selected_bit_and_writes_z_from_its_old_value(shared_tree: Any, dst: str, expected: str) -> None:
    setup = "FLAGS = Mk_FLAGS_value(0x0007); " + _registers(R1="0x000000000000004D", R2=dst)
    result = _run(
        shared_tree,
        "bset",
        setup,
        "BSET(GENERAL(ref R1), GENERAL(ref R2))",
        "(R2, FLAGS.bits, repeat_observed)",
        "(bits(64), bits(16), bits(64))",
    )
    assert result == f"(SINGLE_STEP, ({expected}))"


def test_clr_writes_zero(shared_tree: Any) -> None:
    result = _run(shared_tree, "clr", _registers(R1="0xFFFFFFFFFFFFFFFF"), "CLR(32, GENERAL(ref R1))", "R1", "bits(64)")
    assert result == "(SINGLE_STEP, 0x0000000000000000)"


@pytest.mark.parametrize(
    ("instruction", "src", "dst", "expected"),
    [
        # Bit Fields: position 4 and width 8 in the W value 0xABCD; the register write zero-extends 0xFFBC.
        ("bfexts", "0x000000000000ABCD", "0xFFFFFFFFFFFFFFFF", "0x000000000000FFBC"),
        # The insertion of 0x12 into the W value 0xABCD.
        ("bfins", "0x0000000000000012", "0x000000000000ABCD", "0x000000000000A12D"),
    ],
)
def test_a_bit_field_instruction_gives_the_value_of_the_bit_fields_section(
    shared_tree: Any, instruction: str, src: str, dst: str, expected: str
) -> None:
    setup = _registers(R1=src, R2=dst)
    call = f"{instruction.upper()}(16, Immediate(0x0004), Immediate(0x0007), GENERAL(ref R1), GENERAL(ref R2))"
    assert _run(shared_tree, instruction, setup, call, "R2", "bits(64)") == f"(SINGLE_STEP, {expected})"


@pytest.mark.parametrize(
    ("instruction", "src", "expected"),
    [
        ("clz", "0x0000000000000010", "0x0000000000000003"),
        ("clz", "0x0000000000000000", "0x0000000000000008"),
        ("cls", "0x00000000000000F0", "0x0000000000000004"),
        ("cls", "0x0000000000000000", "0x0000000000000000"),
        ("cls", "0x00000000000000FF", "0x0000000000000008"),
        ("ctz", "0x0000000000000010", "0x0000000000000004"),
        ("ctz", "0x0000000000000000", "0x0000000000000008"),
        ("cts", "0x000000000000000F", "0x0000000000000004"),
        ("cts", "0x0000000000000000", "0x0000000000000000"),
        ("cts", "0x00000000000000FF", "0x0000000000000008"),
        ("popcnt", "0xFFFFFFFFFFFFF0F1", "0x0000000000000005"),
    ],
)
def test_a_bit_count_counts_within_the_operand_size(
    shared_tree: Any, instruction: str, src: str, expected: str
) -> None:
    setup = _registers(R1=src, R2="0xFFFFFFFFFFFFFFFF")
    call = f"{instruction.upper()}(8, GENERAL(ref R1), GENERAL(ref R2))"
    assert _run(shared_tree, instruction, setup, call, "R2", "bits(64)") == f"(SINGLE_STEP, {expected})"


def test_revbyte_reverses_the_bytes_of_the_size(shared_tree: Any) -> None:
    result = _run(
        shared_tree, "revbyte", _registers(R1="0xFFFFFFFF11223344"), "REVBYTE(32, GENERAL(ref R1))", "R1", "bits(64)"
    )
    assert result == "(SINGLE_STEP, 0x0000000044332211)"


@pytest.mark.parametrize(
    ("count", "expected"),
    [
        # T = 0xABCD shifted right by 4 is 0x0ABC; the low register receives 0xBC.
        ("0x04", "0x00000000000000BC"),
        # A count of 2n or more gives 0.
        ("0x10", "0x0000000000000000"),
    ],
)
def test_extract_writes_the_low_half_of_the_shifted_pair(shared_tree: Any, count: str, expected: str) -> None:
    setup = _registers(R1="0xFFFFFFFFFFFFFFAB", R2="0xFFFFFFFFFFFFFFCD")
    call = f"EXTRACT(8, Immediate({count}), GENERAL(ref R1), GENERAL(ref R2))"
    result = _run(shared_tree, "extract", setup, call, "(R2, R1)", "(bits(64), bits(64))")
    assert result == f"(SINGLE_STEP, ({expected}, 0xFFFFFFFFFFFFFFAB))"


@pytest.mark.parametrize(
    ("instruction", "size", "src", "expected"),
    [
        # The B value 0x80 extended to W, L and Q in memory: sign bits or zeros above the source bytes.
        ("extsw", 8, "0x0000000000000080", "0x111111111111FF80"),
        ("extzw", 8, "0x0000000000000080", "0x1111111111110080"),
        ("extsl", 16, "0x0000000000008000", "0x11111111FFFF8000"),
        ("extzl", 16, "0x0000000000008000", "0x1111111100008000"),
        ("extsq", 32, "0x0000000080000000", "0xFFFFFFFF80000000"),
        ("extzq", 32, "0x0000000080000000", "0x0000000080000000"),
    ],
)
def test_an_extension_writes_the_extended_source_to_the_destination_width(
    shared_tree: Any, instruction: str, size: int, src: str, expected: str
) -> None:
    setup = _MEMORY + f" let _ = emulator_write(64, 0x0000000000002000, 8, 0x1111111111111111); R1 = {src};"
    call = f"{instruction.upper()}({size}, GENERAL(ref R1), {_DATA})"
    result = _run(shared_tree, instruction, setup, call, "emulator_read(64, 0x0000000000002000, 8)", "bits(64)")
    assert result == f"(SINGLE_STEP, {expected})"


def test_crc32_updates_the_accumulator_with_the_source_bytes(shared_tree: Any) -> None:
    # The CRC-32 of the ASCII string 123456789 is 0xCBF43926: the accumulator starts at 0xFFFFFFFF, CRC32.Q consumes
    # 12345678 and CRC32.B consumes 9, and the CRC is the complement of the accumulator.
    setup = _registers(R1="0x3837363534333231", R2="0x00000000FFFFFFFF", R3="0x0000000000000039")
    call = "CRC32(64, GENERAL(ref R1), GENERAL(ref R2)); CRC32(8, GENERAL(ref R3), GENERAL(ref R2))"
    result = _run(shared_tree, "crc32", setup, call, "(R2[63 .. 32], not(R2[31 .. 0]))", "(bits(32), bits(32))")
    assert result == "(SINGLE_STEP, (0x00000000, 0xCBF43926))"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        # B -2 lies in [-2, 5]: V 0 and the observed value 0.
        ("0x00000000000000FE", "0x0000, 0x0000000000000000"),
        # B 6 lies above the bound 5: V 1 and the observed value 1.
        ("0x0000000000000006", "0x0001, 0x0000000000000001"),
    ],
)
def test_bndsii_writes_v_when_the_value_is_outside_the_inclusive_bounds(
    shared_tree: Any, value: str, expected: str
) -> None:
    setup = "FLAGS = Mk_FLAGS_value(0x000E); " + _registers(R1="0x00000000000000FE", R2=value, R3="0x0000000000000005")
    call = "BNDSII(8, GENERAL(ref R1), GENERAL(ref R2), GENERAL(ref R3))"
    result = _run(shared_tree, "bndsii", setup, call, "(FLAGS.bits, repeat_observed)", "(bits(16), bits(64))")
    assert result == f"(SINGLE_STEP, ({expected}))"


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        # 0xF0 AND 0x8F = 0x80: Z 0, N 1, and C and V 0.
        ("integer_and(0xF0, 0x8F)", "(0x80, 0b0, 0b1, 0b0, 0b0)"),
        # 0xF0 AND 0x0F = 0: Z 1.
        ("integer_and(0xF0, 0x0F)", "(0x00, 0b1, 0b0, 0b0, 0b0)"),
    ],
)
def test_integer_and_gives_the_conjunction_with_z_and_n_and_clears_c_and_v(
    shared_tree: Any, expression: str, expected: str
) -> None:
    tree = shared_tree(["add"])
    scenario = f"""
        val scenario : unit -> (bits(8), bits(1), bits(1), bits(1), bits(1))
        function scenario() = {{
          let result = {expression};
          (result.value, result.Z, result.N, result.C, result.V)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


def test_cmp_reads_rhs_before_lhs(shared_tree: Any) -> None:
    # Exception Order: an instruction accesses its operands in the order in which it declares them, and the form with
    # two EA operands declares rhs first. rhs misses the page table and lhs goes through a disabled segment.
    tree = shared_tree(["cmp"])
    scenario = (
        PAGED
        + """
        val scenario : unit -> event
        function scenario() = {
          paged(0x0000000000000000);
          XS = Mk_SEGMENT_value(0x0000000000000000);
          try {
            CMP(64, Memory(implicit_location(ref DS, 0x0000000000812340)),
                Memory(implicit_location(ref XS, 0x0000000000000000)));
            SINGLE_STEP
          } catch { Event(found, _) => found }
        }
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "PAGE_NOT_PRESENT"


@pytest.mark.parametrize(
    ("lhs", "rhs", "expected"),
    [
        # The AND 0x00 writes Z; the AND 0x80 writes N. C and V are 0 and the AND is the observed value.
        ("0x000000000000000F", "0x00000000000000F0", "0x0008, 0x0000000000000000"),
        ("0x0000000000000081", "0x0000000000000080", "0x0004, 0x0000000000000080"),
    ],
)
def test_test_writes_the_flags_of_the_and_and_observes_it(shared_tree: Any, lhs: str, rhs: str, expected: str) -> None:
    setup = "FLAGS = Mk_FLAGS_value(0x0003); " + _registers(R1=rhs, R2=lhs)
    call = "TEST(8, GENERAL(ref R1), GENERAL(ref R2))"
    result = _run(shared_tree, "test", setup, call, "(FLAGS.bits, repeat_observed)", "(bits(16), bits(64))")
    assert result == f"(SINGLE_STEP, ({expected}))"


@pytest.mark.parametrize(
    ("instruction", "bit", "dst", "expected"),
    [
        # Bit index 77 selects bit 13: a set bit clears, Z is 0 and the observed value is the old 1.
        ("bclr", "0x000000000000004D", "0xFFFFFFFFFFFFFFFF", "0xFFFFFFFFFFFFDFFF, 0x0000, 0x0000000000000001"),
        # BCHG toggles bit 3 of 0x0F and then of 0x07.
        ("bchg", "0x0000000000000003", "0x000000000000000F", "0x0000000000000007, 0x0000, 0x0000000000000001"),
        ("bchg", "0x0000000000000003", "0x0000000000000007", "0x000000000000000F, 0x0008, 0x0000000000000000"),
    ],
)
def test_bclr_and_bchg_write_the_selected_bit_and_z_from_its_old_value(
    shared_tree: Any, instruction: str, bit: str, dst: str, expected: str
) -> None:
    setup = "FLAGS = Mk_FLAGS_value(0x0007); " + _registers(R1=bit, R2=dst)
    call = f"{instruction.upper()}(GENERAL(ref R1), GENERAL(ref R2))"
    result = _run(
        shared_tree, instruction, setup, call, "(R2, FLAGS.bits, repeat_observed)", "(bits(64), bits(16), bits(64))"
    )
    assert result == f"(SINGLE_STEP, ({expected}))"


def test_btest_writes_z_from_the_selected_bit_and_no_operand(shared_tree: Any) -> None:
    # Bit index 64 selects bit 0, which is 1: Z is 0, the observed value is 1 and the value is unchanged.
    setup = "FLAGS = Mk_FLAGS_value(0x0007); " + _registers(R1="0x0000000000000040", R2="0x0000000000000001")
    result = _run(
        shared_tree,
        "btest",
        setup,
        "BTEST(GENERAL(ref R1), GENERAL(ref R2))",
        "(R2, FLAGS.bits, repeat_observed)",
        "(bits(64), bits(16), bits(64))",
    )
    assert result == "(SINGLE_STEP, (0x0000000000000001, 0x0000, 0x0000000000000001))"


@pytest.mark.parametrize(
    ("instruction", "lo", "hi", "value", "violation"),
    [
        # B bounds -2 and 5, signed: the bound inside an inclusive end and outside an exclusive end.
        ("bndsix", "0xFE", "0x05", "0xFE", "0"),
        ("bndsix", "0xFE", "0x05", "0x05", "1"),
        ("bndsxi", "0xFE", "0x05", "0xFE", "1"),
        ("bndsxi", "0xFE", "0x05", "0x05", "0"),
        ("bndsxx", "0xFE", "0x05", "0x00", "0"),
        ("bndsxx", "0xFE", "0x05", "0x05", "1"),
        # B bounds 2 and 254, unsigned: 0x80 and 0xFE lie inside, 0xFF does not.
        ("bnduii", "0x02", "0xFE", "0xFE", "0"),
        ("bnduii", "0x02", "0xFE", "0xFF", "1"),
        ("bnduix", "0x02", "0xFE", "0xFE", "1"),
        ("bnduxi", "0x02", "0xFE", "0x02", "1"),
        ("bnduxx", "0x02", "0xFE", "0x80", "0"),
        # An empty interval: lo greater than hi.
        ("bnduii", "0x05", "0x02", "0x03", "1"),
    ],
)
def test_a_bounds_check_writes_v_when_the_value_is_outside_its_interval(
    shared_tree: Any, instruction: str, lo: str, hi: str, value: str, violation: str
) -> None:
    setup = "FLAGS = Mk_FLAGS_value(0x000E); " + _registers(
        R1=f"0x00000000000000{lo[2:]}", R2=f"0x00000000000000{value[2:]}", R3=f"0x00000000000000{hi[2:]}"
    )
    call = f"{instruction.upper()}(8, GENERAL(ref R1), GENERAL(ref R2), GENERAL(ref R3))"
    result = _run(shared_tree, instruction, setup, call, "(FLAGS.bits, repeat_observed)", "(bits(16), bits(64))")
    assert result == f"(SINGLE_STEP, (0x000{violation}, 0x000000000000000{violation}))"


def test_crc32c_updates_the_accumulator_with_the_source_bytes(shared_tree: Any) -> None:
    # The CRC-32C of the ASCII string 123456789 is 0xE3069283, as for CRC32.
    setup = _registers(R1="0x3837363534333231", R2="0x00000000FFFFFFFF", R3="0x0000000000000039")
    call = "CRC32C(64, GENERAL(ref R1), GENERAL(ref R2)); CRC32C(8, GENERAL(ref R3), GENERAL(ref R2))"
    result = _run(shared_tree, "crc32c", setup, call, "(R2[63 .. 32], not(R2[31 .. 0]))", "(bits(32), bits(32))")
    assert result == "(SINGLE_STEP, (0x00000000, 0xE3069283))"


@pytest.mark.parametrize(
    ("instruction", "size", "dst", "src", "expected"),
    [
        # (x + 1)(x + 1) = x^2 + 1; 0xFF times 0xFF is 0x5555, of which CLMUL.B writes the low byte.
        ("clmul", "8, ", "0xFFFFFFFFFFFFFF03", "0x0000000000000003", "0x0000000000000005"),
        ("clmul", "8, ", "0x00000000000000FF", "0x00000000000000FF", "0x0000000000000055"),
        # (x^63 + 1)^2 = x^126 + 1: the high half is x^62.
        ("clmulh", "", "0x8000000000000001", "0x8000000000000001", "0x4000000000000000"),
    ],
)
def test_a_carryless_multiply_writes_a_half_of_the_polynomial_product(
    shared_tree: Any, instruction: str, size: str, dst: str, src: str, expected: str
) -> None:
    setup = _registers(R1=src, R2=dst)
    call = f"{instruction.upper()}({size}GENERAL(ref R1), GENERAL(ref R2))"
    assert _run(shared_tree, instruction, setup, call, "R2", "bits(64)") == f"(SINGLE_STEP, {expected})"


@pytest.mark.parametrize(
    ("instruction", "size", "src", "expected"),
    [
        # 0x0F01 has five 1 bits; its B value 0x01 has one; 0xF0 has four.
        ("parity", 16, "0x0000000000000F01", "0x0000000000000001"),
        ("parity", 8, "0x0000000000000F01", "0x0000000000000001"),
        ("parity", 8, "0x00000000000000F0", "0x0000000000000000"),
    ],
)
def test_parity_writes_whether_the_count_of_1_bits_is_odd(
    shared_tree: Any, instruction: str, size: int, src: str, expected: str
) -> None:
    setup = _registers(R1=src, R2="0xFFFFFFFFFFFFFFFF")
    call = f"PARITY({size}, GENERAL(ref R1), GENERAL(ref R2))"
    assert _run(shared_tree, instruction, setup, call, "R2", "bits(64)") == f"(SINGLE_STEP, {expected})"


@pytest.mark.parametrize(
    ("size", "dst", "expected"),
    [
        (8, "0xFFFFFFFFFFFFFF01", "0x0000000000000080"),
        (16, "0x0000000000001234", "0x0000000000002C48"),
    ],
)
def test_revbit_reverses_the_bits_of_the_size(shared_tree: Any, size: int, dst: str, expected: str) -> None:
    result = _run(shared_tree, "revbit", _registers(R1=dst), f"REVBIT({size}, GENERAL(ref R1))", "R1", "bits(64)")
    assert result == f"(SINGLE_STEP, {expected})"


# Physical addresses 0x2000 up to 0x3000 are device addresses, so an access to _DATA without paging is an MMIO access.
_DEVICE = (
    _MEMORY
    + """
          platform_device_base = 0x0000000000002000;
          platform_device_limit = 0x0000000000003000;
          let _ = emulator_write(64, 0x0000000000002000, 8, 0x00000000000000F0);
          R1 = 0x0000000000000003;"""
)


# The instructions that read a memory operand and write it again, with a call that gives that operand _DATA and R1 the
# other operand.
_READ_MODIFY_WRITE = [
    *((name.lower(), f"{name}(8, {_DATA})") for name in ["ABS", "DEC", "INC", "NEG", "NOT"]),
    ("revbyte", f"REVBYTE(16, {_DATA})"),
    *(
        (name.lower(), f"{name}(8, GENERAL(ref R1), {_DATA})")
        for name in [
            "ADD",
            "ADC",
            "AND",
            "MAXS",
            "MAXU",
            "MINS",
            "MINU",
            "OR",
            "ROL",
            "ROR",
            "SAR",
            "SBB",
            "SHL",
            "SHR",
            "SUB",
            "XOR",
        ]
    ),
    *((name.lower(), f"{name}(GENERAL(ref R1), {_DATA})") for name in ["BCHG", "BCLR", "BSET"]),
    ("xchg", f"XCHG(8, {_DATA}, GENERAL(ref R1))"),
]


@pytest.mark.parametrize(("instruction", "call"), _READ_MODIFY_WRITE)
def test_a_memory_operand_that_is_read_and_written_raises_in_mmio_before_the_read(
    shared_tree: Any, instruction: str, call: str
) -> None:
    # Physical Memory Classes and MMIO: the read and the write of the operand are a read-modify-write access, which
    # raises UNSUPPORTED_MMIO_OPERATION before the read. Neither memory nor R1 changes.
    result = _run(
        shared_tree, instruction, _DEVICE, call, "emulator_read(64, 0x0000000000002000, 8), R1", "bits(64), bits(64)"
    )
    assert result == "(UNSUPPORTED_MMIO_OPERATION, 0x00000000000000F0, 0x0000000000000003)"


def test_a_memory_operand_that_is_only_read_is_one_load_in_mmio(shared_tree: Any) -> None:
    # A memory src of ADD.B is one load of 1 byte, which MMIO allows.
    call = f"ADD(8, {_DATA}, GENERAL(ref R1))"
    result = _run(
        shared_tree, "add", _DEVICE, call, "emulator_read(64, 0x0000000000002000, 8), R1", "bits(64), bits(64)"
    )
    assert result == "(SINGLE_STEP, 0x00000000000000F0, 0x00000000000000F3)"


def test_a_register_operand_before_an_ea_operand_reads_the_value_before_the_autoupdate(
    shared_tree: Any, assembler: Assembler
) -> None:
    # ADD.L R3, [R3++] (the EXT escape with one descriptor byte, BASEPOSTINC of R3): the operands evaluate in syntax
    # order, so src is R3 before the EA operand increments it (Operand Evaluation section of the EA chapter).
    tree = shared_tree(["add"])
    scenario = stepped(
        assembler.assemble("ADD.L R3, [R3++]").data,
        f"R3 = 0x0000000000001000; {store(0x1000, bytes([5, 0, 0, 0]))}",
        "(emulator_read(64, 0x0000000000001000, 4), R3)",
        "(bits(32), bits(64))",
    )
    assert tree.evaluate(scenario, "scenario()") == "(0x00001005, 0x0000000000001004)"
