"""The Sail model of the VECTOR, VECTORFP, WAIT and CFI instructions: elements, predicates and the rules of their
chapters.
"""

from __future__ import annotations

from typing import Any

import pytest
from sail_scenarios import PAGED

# VLEN 128: MAX_VLEN 128 and VSTATUS.VLEN 1.
VLEN_128 = """
          max_vlen_log2_quadwords = 1;
          VSTATUS = Mk_VSTATUS_value(0x0001);
          VECTOR_STATE_MODIFIED = 0b0;
"""


def _vector(value: str) -> str:
    return f"sail_zero_extend({value}, sizeof(VECTOR_width))"


def _predicate(value: str) -> str:
    return f"sail_zero_extend({value}, sizeof(PREDICATE_width))"


def test_vand_ands_the_active_elements_and_keeps_the_inactive_ones(make_tree: Any) -> None:
    # Predicates: for the size L, bits 0, 4 and 12 make elements 0, 1 and 3 active. Element 2 keeps its value, and the
    # bits at VLEN and above become 0 (Vector Elements).
    tree = make_tree(["vand"])
    scenario = f"""
        val scenario : unit -> bits(256)
        function scenario() = {{
          {VLEN_128}
          V1 = {_vector("0x00000001_00000000_00000000_00000000_FFFFFFFF_12345678_0F0F0F0F_FFFF0000")};
          V2 = {_vector("0x00000000_0000FFFF_FFFFFFFF_00FF00FF")};
          P0 = {_predicate("0x1011")};
          VAND(32, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1));
          V1[255 .. 0]
        }}
    """
    expected = "0x000000000000000000000000000000000000000012345678" + "0F0F0F0F00FF0000"
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("predicate", "expected"),
    [
        # Elements 0 and 1 are in the mapped page, which ends at 0xFFFFFF. Element 3 is not, but it is inactive and
        # is not accessed.
        ("0x0011", "(SINGLE_STEP, 0x2222222211111111, 0xAAAAAAAAAAAAAAAA)"),
        # Element 2 is active and its page is not present: no element is written.
        ("0x0101", "(PAGE_NOT_PRESENT, 0xAAAAAAAAAAAAAAAA, 0xAAAAAAAAAAAAAAAA)"),
    ],
)
def test_vmov_stores_only_the_active_elements_after_checking_each_one(
    make_tree: Any, predicate: str, expected: str
) -> None:
    tree = make_tree(["vmov"])
    scenario = (
        PAGED
        + f"""
        val scenario : unit -> (event, bits(64), bits(64))
        function scenario() = {{
          paged(0x000000000080002D);
          {VLEN_128}
          let _ = emulator_write(64, 0x0000000000FFFFF8, 8, 0xAAAAAAAAAAAAAAAA);
          let _ = emulator_write(64, 0x0000000001000000, 8, 0xAAAAAAAAAAAAAAAA);
          V1 = {_vector("0x44444444_33333333_22222222_11111111")};
          P0 = {_predicate(predicate)};
          let memory : address = struct {{segment = ref DS, offset = 0x0000000000FFFFF8}};
          let raised : event = try {{
            VMOV(32, PREDICATE(ref P0), VECTOR(ref V1), Memory(memory));
            SINGLE_STEP
          }} catch {{ Event(found) => found }};
          (raised, emulator_read(64, 0x0000000000FFFFF8, 8), emulator_read(64, 0x0000000001000000, 8))
        }}
    """
    )
    assert tree.evaluate(scenario, "scenario()") == expected


def test_vmov_without_a_predicate_copies_the_low_vlen_bits(make_tree: Any) -> None:
    # Vector Elements: the write gives 0 to the bits at VLEN and above, also those that the source holds.
    tree = make_tree(["vmov"])
    scenario = f"""
        val scenario : unit -> bits(256)
        function scenario() = {{
          {VLEN_128}
          V2 = {_vector("0x00000001_00000000_00000000_00000000_44444444_33333333_22222222_11111111")};
          VMOV_UNPREDICATED(VECTOR(ref V2), VECTOR(ref V1));
          V1[255 .. 0]
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == "0x" + "0" * 32 + "44444444333333332222222211111111"


@pytest.mark.parametrize(
    ("predicate", "expected"),
    [
        # VREDADD.B adds the active elements modulo 2^8 and zero-extends the sum: 0xF0 + 0x20 = 0x10.
        ("0x0003", "0x0000000000000010"),
        # No active element gives zero.
        ("0x0000", "0x0000000000000000"),
    ],
)
def test_vredadd_sums_the_active_elements_modulo_their_width(make_tree: Any, predicate: str, expected: str) -> None:
    tree = make_tree(["vredadd"])
    scenario = f"""
        val scenario : unit -> bits(64)
        function scenario() = {{
          {VLEN_128}
          R1 = 0xFFFFFFFFFFFFFFFF;
          V1 = {_vector("0x00000000_00000000_00000000_000020F0")};
          P0 = {_predicate(predicate)};
          VREDADD(8, PREDICATE(ref P0), VECTOR(ref V1), GENERAL(ref R1));
          R1
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


def test_pand_ands_the_packed_values_and_clears_the_bits_at_vlen_8_and_above(make_tree: Any) -> None:
    # PAND: every bit of the packed value, the positions between the significant ones included.
    tree = make_tree(["pand"])
    scenario = f"""
        val scenario : unit -> bits(32)
        function scenario() = {{
          {VLEN_128}
          P1 = {_predicate("0x0001_F0F0")};
          P2 = {_predicate("0x0001_FF0F")};
          PAND(PREDICATE(ref P1), PREDICATE(ref P2));
          P2[31 .. 0]
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == "0x0000F000"


@pytest.mark.parametrize(
    ("remaining", "offset", "expected"),
    [
        # With the size L, N is 4: 3 remaining from offset 0 set predicate elements 0 through 2 (bits 0, 4 and 8).
        ("3", "0", "(SINGLE_STEP, 0x0111, 0x0000000000000000, 0x0000000000000000, 0x0000000000003000)"),
        # 10 remaining from offset 1 set elements 1 through 3, and 7 remain.
        ("10", "1", "(SINGLE_STEP, 0x1110, 0x0000000000000007, 0x0000000000000000, 0x0000000000003000)"),
        # Zero remaining transfers control to the target and changes neither the predicate nor the registers.
        ("0", "1", "(SINGLE_STEP, 0xFFFF, 0x0000000000000000, 0x0000000000000001, 0x0000000000005000)"),
        # An offset not less than N raises the event and commits no state.
        (
            "2",
            "4",
            "(VECTOR_LOOP_OFFSET_OUT_OF_RANGE, 0xFFFF, 0x0000000000000002, 0x0000000000000004, 0x0000000000003000)",
        ),
    ],
)
def test_ploop_builds_the_next_predicate_chunk(make_tree: Any, remaining: str, offset: str, expected: str) -> None:
    tree = make_tree(["ploop"])
    scenario = f"""
        val scenario : unit -> (event, bits(16), bits(64), bits(64), bits(64))
        function scenario() = {{
          {VLEN_128}
          LKH = sail_zeros(64);
          LKL = sail_zeros(64);
          PC = 0x0000000000003000;
          next_pc = PC;
          R1 = get_slice_int(64, {remaining}, 0);
          R2 = get_slice_int(64, {offset}, 0);
          R3 = 0x0000000000005000;
          P0 = {_predicate("0xFFFF")};
          let raised : event = try {{
            PLOOP(32, GENERAL(ref R1), GENERAL(ref R2), PREDICATE(ref P0), GENERAL(ref R3));
            SINGLE_STEP
          }} catch {{ Event(found) => found }};
          (raised, P0[15 .. 0], R1, R2, next_pc)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected
