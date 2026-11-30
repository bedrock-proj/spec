"""The Sail model of the VECTORFP, WAIT and CFI instructions beyond the representatives of test_sail_vector.py: the
results, events and flags that their descriptions give.
"""

from __future__ import annotations

from typing import Any

import pytest
from sail_scenarios import PAGED

_CFI_STATE = """
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          SS = Mk_SEGMENT_value(0x0000000000003FFE);
          DS = Mk_SEGMENT_value(0x0000000000003FFE);
          CS = Mk_SEGMENT_value(0x0000000000003FFE);
          LANDING_PENDING = 0b0;
          LPC = sail_zeros(64);
          LPA = Mk_LPA_value(sail_zeros(64));
          SP = 0x0000000000008000;
          PC = 0x0000000000003000;
          next_pc = PC;
          instruction_bytes = 3;
          LKH = 0x0123456789ABCDEF;
          LKL = 0x0FEDCBA987654321;
"""


def _caught(call: str) -> str:
    return f"try {{ {call}; SINGLE_STEP }} catch {{ Event(found) => found }}"


def test_cfissave_and_cfisrestore_move_the_key_through_the_record(shared_tree: Any) -> None:
    # CFI supervisor-state record: LKL in the slot at the record address, LKH in the next. CFISRESTORE replaces both.
    tree = shared_tree(["cfissave", "cfisrestore"])
    scenario = f"""
        val scenario : unit -> (bits(64), bits(64), bits(64), bits(64))
        function scenario() = {{
          {_CFI_STATE}
          R1 = 0x0000000000006000;
          CFISSAVE(GENERAL(ref R1));
          LKH = sail_zeros(64);
          LKL = sail_zeros(64);
          CFISRESTORE(GENERAL(ref R1));
          (emulator_read(64, 0x0000000000006000, 8), emulator_read(64, 0x0000000000006008, 8), LKL, LKH)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == (
        "(0x0FEDCBA987654321, 0x0123456789ABCDEF, 0x0FEDCBA987654321, 0x0123456789ABCDEF)"
    )


def test_cfisrestore_accepts_the_all_zero_key(shared_tree: Any) -> None:
    # CFISRESTORE: the all-zero value is valid and disables CFI.
    tree = shared_tree(["cfisrestore"])
    scenario = f"""
        val scenario : unit -> (event, bits(64), bits(64))
        function scenario() = {{
          {_CFI_STATE}
          R1 = 0x0000000000006000;
          let _ = emulator_write(64, 0x0000000000006000, 8, 0x0000000000000000);
          let _ = emulator_write(64, 0x0000000000006008, 8, 0x0000000000000000);
          let raised : event = {_caught("CFISRESTORE(GENERAL(ref R1))")};
          (raised, LKL, LKH)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == "(SINGLE_STEP, 0x0000000000000000, 0x0000000000000000)"


@pytest.mark.parametrize(
    ("setup", "expected"),
    [
        # FPCALL to 0x5000 installs the continuation 0x3003 with SP - 16; PRET authenticates it against SS:SP and
        # returns with SP back at 0x8000.
        ("", "(SINGLE_STEP, 0x0000000000003003, 0x0000000000008000, 0b0)"),
        # A zero key raises the event before the stack: SP and the continuation stay.
        (
            "LKH = sail_zeros(64); LKL = sail_zeros(64);",
            "(INVALID_CONTROL_TRANSITION, 0x0000000000003000, 0x0000000000008000, 0b0)",
        ),
        # An active resident continuation raises the event as FCALL does.
        ("LPA = [LPA with A = 0b1];", "(INVALID_CONTROL_TRANSITION, 0x0000000000003000, 0x0000000000008000, 0b1)"),
    ],
)
def test_fpcall_installs_a_resident_continuation_that_pret_authenticates(
    shared_tree: Any, setup: str, expected: str
) -> None:
    tree = shared_tree(["fpcall", "pret"])
    scenario = f"""
        val scenario : unit -> (event, bits(64), bits(64), bits(1))
        function scenario() = {{
          {_CFI_STATE}
          {setup}
          let raised : event = try {{
            FPCALL(Relative(0x0000000000002000));
            PRET();
            SINGLE_STEP
          }} catch {{ Event(found) => found }};
          (raised, next_pc, SP, LPA[A])
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


def _long(between: str) -> str:
    """A scenario that executes PLCALL with CS 0 and target 0x5000 at 0x3000, then between, then PLRET, and gives the
    event or SINGLE_STEP, next_pc, SP and CS.
    """
    return f"""
        val scenario : unit -> (event, bits(64), bits(64), bits(64))
        function scenario() = {{
          {_CFI_STATE}
          R2 = 0x0000000000000000;
          R3 = 0x0000000000005000;
          let raised : event = try {{
            PLCALL(GENERAL(ref R2), GENERAL(ref R3));
            {between}
            PLRET();
            SINGLE_STEP
          }} catch {{ Event(found) => found }};
          (raised, next_pc, SP, CS.bits)
        }}
    """


@pytest.mark.parametrize(
    ("between", "expected"),
    [
        # The record of PC 0x3003, CS 0x3FFE and the PA authenticates: PLRET restores CS:PC and SP.
        ("", "(SINGLE_STEP, 0x0000000000003003, 0x0000000000008000, 0x0000000000003FFE)"),
        # A changed PA slot, the third slot at SP + 16: PLRET raises the event and changes neither CS nor SP.
        (
            "let _ = emulator_write(64, 0x0000000000007FF8, 8, 0x0000000000000001);",
            "(RETURN_AUTHENTICATION_FAILURE, 0x0000000000005000, 0x0000000000007FE8, 0x0000000000000000)",
        ),
        # A changed CS slot is outside the PA binding of the record: the authentication fails.
        (
            "let _ = emulator_write(64, 0x0000000000007FF0, 8, 0x0000000000000000);",
            "(RETURN_AUTHENTICATION_FAILURE, 0x0000000000005000, 0x0000000000007FE8, 0x0000000000000000)",
        ),
    ],
)
def test_plret_authenticates_the_record_that_plcall_writes(shared_tree: Any, between: str, expected: str) -> None:
    tree = shared_tree(["plcall", "plret"])
    assert tree.evaluate(_long(between), "scenario()") == expected


@pytest.mark.parametrize(
    "call",
    [
        "PLCALL(GENERAL(ref R2), GENERAL(ref R3))",
        "PLRET()",
    ],
)
def test_the_long_protected_transfers_need_a_nonzero_key(shared_tree: Any, call: str) -> None:
    # While the CFI key is zero, the event comes before any access to an operand or the stack.
    tree = shared_tree(["plcall", "plret"])
    scenario = f"""
        val scenario : unit -> (event, bits(64), bits(64))
        function scenario() = {{
          {_CFI_STATE}
          LKH = sail_zeros(64);
          LKL = sail_zeros(64);
          R2 = 0x0000000000000000;
          R3 = 0x0000000000005000;
          let raised : event = {_caught(call)};
          (raised, SP, CS.bits)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == (
        "(INVALID_CONTROL_TRANSITION, 0x0000000000008000, 0x0000000000003FFE)"
    )


def test_plret_with_a_resident_continuation_raises_invalid_control_transition(shared_tree: Any) -> None:
    tree = shared_tree(["plret"])
    scenario = f"""
        val scenario : unit -> (event, bits(64))
        function scenario() = {{
          {_CFI_STATE}
          LPA = [LPA with A = 0b1];
          let raised : event = {_caught("PLRET()")};
          (raised, SP)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == "(INVALID_CONTROL_TRANSITION, 0x0000000000008000)"


@pytest.mark.parametrize(
    ("offset", "expected"),
    [
        # The monitor that WAIT armed at the physical start address 0x812340 has the address of WAKE: it is woken.
        ("0x0000000000812340", "(SINGLE_STEP, None(()))"),
        # Another address leaves the monitor armed.
        ("0x0000000000812348", "(SINGLE_STEP, Some(0x0000000000812340))"),
    ],
)
def test_wake_wakes_the_monitor_with_the_same_physical_start_address(
    shared_tree: Any, offset: str, expected: str
) -> None:
    tree = shared_tree(["wait", "wake"])
    scenario = (
        PAGED
        + f"""
        val scenario : unit -> (event, option(bits(64)))
        function scenario() = {{
          paged(0x000000000080002D);
          wait_monitor = None();
          R1 = 0x0000000005060708;
          WAIT(32, GENERAL(ref R1), struct {{segment = ref DS, offset = 0x0000000000812340}});
          let raised : event = {_caught(f"WAKE(struct {{segment = ref DS, offset = {offset}}})")};
          (raised, wait_monitor)
        }}
    """
    )
    assert tree.evaluate(scenario, "scenario()") == expected


# VLEN 128: MAX_VLEN 128 and VSTATUS.VLEN 1. H has 8 elements, S 4 and D 2; a predicate element of E bytes is bit E*i.
_VECTOR_STATE = """
          max_vlen_log2_quadwords = 1;
          VSTATUS = Mk_VSTATUS_value(0x0001);
          VECTOR_STATE_MODIFIED = 0b0;
          FFLAGS = Mk_FFLAGS_value(0x0000);
          FP_STATE_MODIFIED = 0b0;
"""


def _vector(value: str) -> str:
    return f"sail_zero_extend({value}, sizeof(VECTOR_width))"


def _predicate(value: str) -> str:
    return f"sail_zero_extend({value}, sizeof(PREDICATE_width))"


def _run(tree: Any, call: str, setup: str, fstatus: str = "0x0000") -> str:
    """Makes setup, executes call, and gives the event or SINGLE_STEP, the low 128 bits of V1 and FFLAGS."""
    scenario = f"""
        val scenario : unit -> (event, bits(128), bits(16))
        function scenario() = {{
          {_VECTOR_STATE}
          FSTATUS = Mk_FSTATUS_value({fstatus});
          {setup}
          let raised : event = {_caught(call)};
          (raised, V1[127 .. 0], FFLAGS.bits)
        }}
    """
    return tree.evaluate(scenario, "scenario()")


def test_vfcopysign_takes_the_magnitude_of_the_destination_and_the_sign_of_the_source(shared_tree: Any) -> None:
    tree = shared_tree(["vfcopysign"])
    setup = f"""
          V1 = {_vector("0xC000000000000000_3FF0000000000000")};
          V2 = {_vector("0x0000000000000001_8000000000000000")};
          P0 = {_predicate("0x0101")};
    """
    assert _run(tree, "VFCOPYSIGN(64, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1))", setup) == (
        "(SINGLE_STEP, 0x4000000000000000BFF0000000000000, 0x0000)"
    )


def test_vfdup_writes_every_element_and_clears_the_bits_at_vlen_and_above(shared_tree: Any) -> None:
    tree = shared_tree(["vfdup"])
    scenario = f"""
        val scenario : unit -> bits(256)
        function scenario() = {{
          {_VECTOR_STATE}
          F1 = 0xFFFFFFFFFFFF3C00;
          V1 = {_vector("0x00000001_00000000_00000000_00000000_00000000_00000000_00000000_00000000")};
          VFDUP(16, FLOAT(ref F1), VECTOR(ref V1));
          V1[255 .. 0]
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == "0x" + "0" * 32 + "3C00" * 8


@pytest.mark.parametrize(
    ("index", "expected"),
    [
        # The S element at index 2.
        ("0x0000000000000002", "(SINGLE_STEP, 0x0000000040400000)"),
        # An index not less than the element count, 4: the event, and F1 keeps its value.
        ("0x0000000000000004", "(VECTOR_ELEMENT_INDEX_OUT_OF_RANGE, 0xFFFFFFFFFFFFFFFF)"),
        # The index is an unsigned Q value: all ones is out of range.
        ("0xFFFFFFFFFFFFFFFF", "(VECTOR_ELEMENT_INDEX_OUT_OF_RANGE, 0xFFFFFFFFFFFFFFFF)"),
    ],
)
def test_vfextract_copies_the_indexed_element(shared_tree: Any, index: str, expected: str) -> None:
    tree = shared_tree(["vfextract"])
    scenario = f"""
        val scenario : unit -> (event, bits(64))
        function scenario() = {{
          {_VECTOR_STATE}
          F1 = 0xFFFFFFFFFFFFFFFF;
          R1 = {index};
          V2 = {_vector("0x40800000_40400000_40000000_3F800000")};
          let raised : event = {_caught("VFEXTRACT(32, VECTOR(ref V2), GENERAL(ref R1), FLOAT(ref F1))")};
          (raised, F1)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("index", "expected"),
    [
        # Only the D element at index 1 changes.
        ("0x0000000000000001", "(SINGLE_STEP, 0x40000000000000003FF0000000000000, 0x0000)"),
        # Index 2 is out of range: the event, and V1 keeps its value.
        ("0x0000000000000002", "(VECTOR_ELEMENT_INDEX_OUT_OF_RANGE, 0xBFF00000000000003FF0000000000000, 0x0000)"),
    ],
)
def test_vfinsert_replaces_only_the_indexed_element(shared_tree: Any, index: str, expected: str) -> None:
    tree = shared_tree(["vfinsert"])
    setup = f"""
          F1 = 0x4000000000000000;
          R1 = {index};
          V1 = {_vector("0xBFF0000000000000_3FF0000000000000")};
    """
    assert _run(tree, "VFINSERT(64, FLOAT(ref F1), GENERAL(ref R1), VECTOR(ref V1))", setup) == expected


def test_vfcvtd_converts_the_low_field_of_each_active_container(shared_tree: Any) -> None:
    # 64-bit containers: the S field of container 0 is 1, which becomes the D 1; the signaling NaN of container 1 is
    # quieted with its payload at the top of the D field, and it generates NV. The other source bits are ignored.
    tree = shared_tree(["vfcvtd"])
    setup = f"""
          V1 = {_vector("0xFFFFFFFFFFFFFFFF_FFFFFFFFFFFFFFFF")};
          V2 = {_vector("0xAAAAAAAA7F800001_AAAAAAAA3F800000")};
          P0 = {_predicate("0x0101")};
    """
    assert _run(tree, "VFCVTD(32, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1))", setup) == (
        "(SINGLE_STEP, 0x7FF80000200000003FF0000000000000, 0x0010)"
    )


def test_vfcvtd_from_integer_rounds_a_q_value_that_d_cannot_hold(shared_tree: Any) -> None:
    # -1 is exact. 2^53 + 1 is a tie between 2^53 and 2^53 + 2 and rounds to the even 2^53, with NX.
    tree = shared_tree(["vfcvtd"])
    setup = f"""
          V1 = {_vector("0x0000000000000000_0000000000000000")};
          V2 = {_vector("0x0020000000000001_FFFFFFFFFFFFFFFF")};
          P0 = {_predicate("0x0101")};
    """
    call = "VFCVTD_FROM_INTEGER(64, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1))"
    assert _run(tree, call, setup) == "(SINGLE_STEP, 0x4340000000000000BFF0000000000000, 0x0001)"


def test_vfcvth_replaces_the_low_field_and_keeps_the_rest_of_the_container(shared_tree: Any) -> None:
    # S sources: 32-bit containers, predicate bits 0 and 4. 1 becomes the H 1; 65536 overflows H to +inf with OF and
    # NX. The high halves of the active containers and the inactive containers keep 0xAAAA.
    tree = shared_tree(["vfcvth"])
    setup = f"""
          V1 = {_vector("0xAAAAAAAA_AAAAAAAA_AAAAAAAA_AAAAAAAA")};
          V2 = {_vector("0x40000000_40000000_47800000_3F800000")};
          P0 = {_predicate("0x0011")};
    """
    assert _run(tree, "VFCVTH(32, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1))", setup) == (
        "(SINGLE_STEP, 0xAAAAAAAAAAAAAAAAAAAA7C00AAAA3C00, 0x0005)"
    )


def test_vfcvts_from_h_replaces_the_whole_32_bit_container(shared_tree: Any) -> None:
    # The container of an H source and an S result is 32 bits: the S result fills it, and the source bits above the H
    # field are ignored.
    tree = shared_tree(["vfcvts"])
    setup = f"""
          V1 = {_vector("0x00000000_00000000_00000000_00000000")};
          V2 = {_vector("0x00000000_00000000_55554000_55553C00")};
          P0 = {_predicate("0x0011")};
    """
    assert _run(tree, "VFCVTS(16, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1))", setup) == (
        "(SINGLE_STEP, 0x0000000000000000400000003F800000, 0x0000)"
    )


@pytest.mark.parametrize(
    ("function", "expected"),
    [
        # Unsigned: 2^32 - 1 rounds to 2^32 with NX, and 3 is exact.
        ("VFCVTUS", "(SINGLE_STEP, 0x0000000000000000404000004F800000, 0x0001)"),
        # Signed: the same bits are -1, which is exact.
        ("VFCVTS_FROM_INTEGER", "(SINGLE_STEP, 0x000000000000000040400000BF800000, 0x0000)"),
    ],
)
def test_the_integer_conversions_read_the_source_with_their_signedness(
    shared_tree: Any, function: str, expected: str
) -> None:
    tree = shared_tree(["vfcvts", "vfcvtus"])
    setup = f"""
          V1 = {_vector("0x00000000_00000000_00000000_00000000")};
          V2 = {_vector("0x00000000_00000000_00000003_FFFFFFFF")};
          P0 = {_predicate("0x0011")};
    """
    call = f"{function}(32, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1))"
    assert _run(tree, call, setup) == expected


def test_vfcvtud_converts_an_unsigned_q_value(shared_tree: Any) -> None:
    # 2^64 - 1 rounds to 2^64 with NX.
    tree = shared_tree(["vfcvtud"])
    setup = f"""
          V1 = {_vector("0x0000000000000000_0000000000000000")};
          V2 = {_vector("0x0000000000000800_FFFFFFFFFFFFFFFF")};
          P0 = {_predicate("0x0101")};
    """
    assert _run(tree, "VFCVTUD(64, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1))", setup) == (
        "(SINGLE_STEP, 0x40A000000000000043F0000000000000, 0x0001)"
    )


def test_vfcvtuh_converts_an_unsigned_l_value_into_a_32_bit_container(shared_tree: Any) -> None:
    # 2048 is exact in H: 0x6800 in the low half of the container, whose high half keeps 0xAAAA.
    tree = shared_tree(["vfcvtuh"])
    setup = f"""
          V1 = {_vector("0xAAAAAAAA_AAAAAAAA_AAAAAAAA_AAAAAAAA")};
          V2 = {_vector("0x00000000_00000000_00000000_00000800")};
          P0 = {_predicate("0x0001")};
    """
    assert _run(tree, "VFCVTUH(32, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1))", setup) == (
        "(SINGLE_STEP, 0xAAAAAAAAAAAAAAAAAAAAAAAAAAAA6800, 0x0000)"
    )


def test_vfmin_and_vfmax_select_by_the_rules_of_fmin_and_fmax(shared_tree: Any) -> None:
    # D elements of dst and src: (2.0, 1.0) and (quiet NaN, 3.0). FMIN and FMAX give the numeric operand when exactly
    # one operand is a NaN, and a quiet NaN generates no cause.
    tree = shared_tree(["vfmin", "vfmax"])
    setup = f"""
          V1 = {_vector("0x7FF8000000000000_4000000000000000")};
          V2 = {_vector("0x4008000000000000_3FF0000000000000")};
          P0 = {_predicate("0x0101")};
    """
    assert _run(tree, "VFMIN(64, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1))", setup) == (
        "(SINGLE_STEP, 0x40080000000000003FF0000000000000, 0x0000)"
    )
    assert _run(tree, "VFMAX(64, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1))", setup) == (
        "(SINGLE_STEP, 0x40080000000000004000000000000000, 0x0000)"
    )


def test_vfmin_keeps_an_inactive_destination_element(shared_tree: Any) -> None:
    tree = shared_tree(["vfmin"])
    setup = f"""
          V1 = {_vector("0x7FF8000000000000_4000000000000000")};
          V2 = {_vector("0x4008000000000000_3FF0000000000000")};
          P0 = {_predicate("0x0001")};
    """
    assert _run(tree, "VFMIN(64, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1))", setup) == (
        "(SINGLE_STEP, 0x7FF80000000000003FF0000000000000, 0x0000)"
    )


@pytest.mark.parametrize(
    ("fstatus", "expected"),
    [
        # S: 6 / 2 = 3, and 1 / 0 = +infinity with DZ.
        ("0x0000", "(SINGLE_STEP, 0x00000000000000007F80000040400000, 0x0008)"),
        # With DZ_EN 1 the joined causes raise FLOATING_POINT_EXCEPTION, and no element or flag changes.
        ("0x0008", "(FLOATING_POINT_EXCEPTION, 0x00000000000000003F80000040C00000, 0x0000)"),
    ],
)
def test_vfdiv_tests_the_causes_of_all_active_elements_together(shared_tree: Any, fstatus: str, expected: str) -> None:
    tree = shared_tree(["vfdiv"])
    setup = f"""
          V1 = {_vector("0x00000000_00000000_3F800000_40C00000")};
          V2 = {_vector("0x00000000_00000000_00000000_40000000")};
          P0 = {_predicate("0x0011")};
    """
    call = "VFDIV(32, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1))"
    assert _run(tree, call, setup, fstatus) == expected


@pytest.mark.parametrize(
    ("function", "predicate", "expected"),
    [
        # The lesser of 5.0 and 2.0, and the greater.
        ("VFREDMIN", "0x0101", "0x4000000000000000"),
        ("VFREDMAX", "0x0101", "0x4014000000000000"),
        # No active element: +infinity for VFREDMIN and -infinity for VFREDMAX.
        ("VFREDMIN", "0x0000", "0x7FF0000000000000"),
        ("VFREDMAX", "0x0000", "0xFFF0000000000000"),
    ],
)
def test_the_minimum_and_maximum_reductions(shared_tree: Any, function: str, predicate: str, expected: str) -> None:
    tree = shared_tree(["vfredmin", "vfredmax"])
    scenario = f"""
        val scenario : unit -> bits(64)
        function scenario() = {{
          {_VECTOR_STATE}
          FSTATUS = Mk_FSTATUS_value(0x0000);
          V2 = {_vector("0x4000000000000000_4014000000000000")};
          P0 = {_predicate(predicate)};
          F1 = sail_zeros(64);
          {function}(64, PREDICATE(ref P0), VECTOR(ref V2), FLOAT(ref F1));
          F1
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("function", "expected"),
    [
        # S 2.5 and -1.5. VFROUND rounds ties to even, VFTRUNC toward zero, VFFLOOR down and VFCEIL up. A rounding that
        # changes the value generates no NX.
        ("VFROUND_IN_PLACE", "(SINGLE_STEP, 0x0000000000000000C000000040000000, 0x0000)"),
        ("VFTRUNC_IN_PLACE", "(SINGLE_STEP, 0x0000000000000000BF80000040000000, 0x0000)"),
        ("VFFLOOR_IN_PLACE", "(SINGLE_STEP, 0x0000000000000000C000000040000000, 0x0000)"),
        ("VFCEIL_IN_PLACE", "(SINGLE_STEP, 0x0000000000000000BF80000040400000, 0x0000)"),
    ],
)
def test_the_integral_roundings_of_each_active_element(shared_tree: Any, function: str, expected: str) -> None:
    tree = shared_tree(["vfround", "vftrunc", "vffloor", "vfceil"])
    setup = f"""
          V1 = {_vector("0x00000000_00000000_BFC00000_40200000")};
          P0 = {_predicate("0x0011")};
    """
    assert _run(tree, f"{function}(32, PREDICATE(ref P0), VECTOR(ref V1))", setup) == expected


def test_vfclass_writes_the_class_bitmap_of_each_active_element(shared_tree: Any) -> None:
    # H elements: -0 sets NZERO (bit 3), and the signaling NaN 0x7C01 sets SNAN (bit 8) without NV. The inactive element
    # 2 keeps 0x1234.
    tree = shared_tree(["vfclass"])
    setup = f"""
          V1 = {_vector("0x0000_0000_0000_0000_0000_1234_7C01_8000")};
          P0 = {_predicate("0x0005")};
    """
    assert _run(tree, "VFCLASS_IN_PLACE(16, PREDICATE(ref P0), VECTOR(ref V1))", setup) == (
        "(SINGLE_STEP, 0x00000000000000000000123401000008, 0x0000)"
    )


@pytest.mark.parametrize(
    ("function", "expected"),
    [
        # S: 2 * 3 + 1, 2 * 3 - 1, -(2 * 3) - 1 and 1 - 2 * 3, each exact.
        ("VFMADD", "0x40E00000"),
        ("VFMSUB", "0x40A00000"),
        ("VFNMADD", "0xC0E00000"),
        ("VFNMSUB", "0xC0A00000"),
    ],
)
def test_the_fused_operations_of_each_active_element(shared_tree: Any, function: str, expected: str) -> None:
    tree = shared_tree(["vfmadd", "vfmsub", "vfnmadd", "vfnmsub"])
    setup = f"""
          V1 = {_vector("0x3F800000")};
          V2 = {_vector("0x40000000")};
          V3 = {_vector("0x40400000")};
          P0 = {_predicate("0x0001")};
    """
    call = f"{function}(32, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V3), VECTOR(ref V1))"
    assert _run(tree, call, setup) == f"(SINGLE_STEP, 0x000000000000000000000000{expected[2:]}, 0x0000)"


@pytest.mark.parametrize(
    ("function", "source", "expected"),
    [
        # S to a signed L: -3.75 truncates to -3 with NX, and 2^31 is above the range: 0x7FFFFFFF with NV.
        (
            "VFCVTL",
            "0x00000000_00000000_4F000000_C0700000",
            "(SINGLE_STEP, 0x00000000000000007FFFFFFFFFFFFFFD, 0x0011)",
        ),
        # S to an unsigned L: -0.75 truncates to 0 and is valid with NX, and 2^31 is exact.
        (
            "VFCVTUL",
            "0x00000000_00000000_4F000000_BF400000",
            "(SINGLE_STEP, 0x00000000000000008000000000000000, 0x0001)",
        ),
    ],
)
def test_the_conversions_to_an_l_integer(shared_tree: Any, function: str, source: str, expected: str) -> None:
    tree = shared_tree(["vfcvtl", "vfcvtul"])
    setup = f"""
          V1 = {_vector("0x00000000_00000000_00000000_00000000")};
          V2 = {_vector(source)};
          P0 = {_predicate("0x0011")};
    """
    assert _run(tree, f"{function}(32, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1))", setup) == expected


@pytest.mark.parametrize(
    ("function", "expected"),
    [
        # H 6.0 in a 64-bit container converts to the Q integer 6, which fills the container; the inactive container 1
        # keeps its bits.
        ("VFCVTQ", "(SINGLE_STEP, 0xAAAAAAAAAAAAAAAA0000000000000006, 0x0000)"),
        ("VFCVTUQ", "(SINGLE_STEP, 0xAAAAAAAAAAAAAAAA0000000000000006, 0x0000)"),
    ],
)
def test_the_conversions_from_h_to_a_q_integer(shared_tree: Any, function: str, expected: str) -> None:
    tree = shared_tree(["vfcvtq", "vfcvtuq"])
    setup = f"""
          V1 = {_vector("0xAAAAAAAAAAAAAAAA_AAAAAAAAAAAAAAAA")};
          V2 = {_vector("0x0000000000000000_0000000000004600")};
          P0 = {_predicate("0x0001")};
    """
    assert _run(tree, f"{function}(16, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1))", setup) == expected
