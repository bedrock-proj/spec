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
    return f"try {{ {call}; SINGLE_STEP }} catch {{ Event(found, _) => found }}"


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
          }} catch {{ Event(found, _) => found }};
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
          }} catch {{ Event(found, _) => found }};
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
          paged(0x000000000080000D);
          wait_monitor = None();
          R1 = 0x0000000005060708;
          WAIT(32, GENERAL(ref R1), implicit_location(ref DS, 0x0000000000812340));
          let raised : event = {_caught(f"WAKE(implicit_location(ref DS, {offset}))")};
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


def _run(tree: Any, call: str, setup: str, fstatus: str = "0x0000", modified: bool = False) -> str:
    """Makes setup, executes call, and gives the event or SINGLE_STEP, the low 128 bits of V1 and FFLAGS, then
    FP_STATE_MODIFIED and VECTOR_STATE_MODIFIED when modified holds.
    """
    types, values = ("bits(128), bits(16)", "V1[127 .. 0], FFLAGS.bits")
    if modified:
        types, values = f"{types}, bits(1), bits(1)", f"{values}, FP_STATE_MODIFIED, VECTOR_STATE_MODIFIED"
    scenario = f"""
        val scenario : unit -> (event, {types})
        function scenario() = {{
          {_VECTOR_STATE}
          FSTATUS = Mk_FSTATUS_value({fstatus});
          {setup}
          let raised : event = {_caught(call)};
          (raised, {values})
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


# FSTATUS in the scenarios below: NX_EN 0x1, NV_EN 0x10, RM at bits 6..5 (TOWARD_ZERO 0x20, TOWARD_NEGATIVE 0x40,
# TOWARD_POSITIVE 0x60), DAZ 0x100. FFLAGS: NX 0x1, OF 0x4, NV 0x10. S values: 1 is 0x3F800000, 2 is 0x40000000.


@pytest.mark.parametrize(
    ("fstatus", "expected"),
    [
        # Elements 0 through 2 active: 1 + 2^-24 is 1 with NX, +inf + -inf is the default NaN with NV, and 1 + -1 is
        # +0, or -0 toward negative. Element 3 holds a signaling NaN and is inactive.
        ("0x0000", "(SINGLE_STEP, 0x12345678000000007FC000003F800000, 0x0011, 0b1, 0b1)"),
        ("0x0040", "(SINGLE_STEP, 0x12345678800000007FC000003F800000, 0x0011, 0b1, 0b1)"),
        # NV_EN 1: the event leaves the destination, FFLAGS and both state marks.
        ("0x0010", "(FLOATING_POINT_EXCEPTION, 0x123456783F8000007F8000003F800000, 0x0000, 0b0, 0b0)"),
    ],
)
def test_vfadd_gives_the_results_of_its_prose_example(shared_tree: Any, fstatus: str, expected: str) -> None:
    tree = shared_tree(["vfadd"])
    setup = (
        f"P0 = {_predicate('0x0111')}; V1 = {_vector('0x12345678_3F800000_7F800000_3F800000')};"
        f" V2 = {_vector('0x7F800001_BF800000_FF800000_33800000')};"
    )
    call = "VFADD(32, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1))"
    assert _run(tree, call, setup, fstatus, modified=True) == expected


@pytest.mark.parametrize(
    ("fstatus", "expected"),
    [
        # 1 - 3 is -2, +inf - +inf is the default NaN with NV, and 0 - 0 is +0, or -0 toward negative.
        ("0x0000", "(SINGLE_STEP, 0x12345678000000007FC00000C0000000, 0x0010, 0b1, 0b1)"),
        ("0x0040", "(SINGLE_STEP, 0x12345678800000007FC00000C0000000, 0x0010, 0b1, 0b1)"),
        ("0x0010", "(FLOATING_POINT_EXCEPTION, 0x12345678000000007F8000003F800000, 0x0000, 0b0, 0b0)"),
    ],
)
def test_vfsub_gives_the_results_of_its_prose_example(shared_tree: Any, fstatus: str, expected: str) -> None:
    tree = shared_tree(["vfsub"])
    setup = (
        f"P0 = {_predicate('0x0111')}; V1 = {_vector('0x12345678_00000000_7F800000_3F800000')};"
        f" V2 = {_vector('0x00000000_00000000_7F800000_40400000')};"
    )
    call = "VFSUB(32, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1))"
    assert _run(tree, call, setup, fstatus, modified=True) == expected


@pytest.mark.parametrize(
    ("fstatus", "expected"),
    [
        # -0 * 5 is -0, a product past the largest finite value is +inf with OF and NX, or the largest finite value
        # toward zero, and 0 * +inf is the default NaN with NV.
        ("0x0000", "(SINGLE_STEP, 0x123456787FC000007F80000080000000, 0x0015, 0b1, 0b1)"),
        ("0x0020", "(SINGLE_STEP, 0x123456787FC000007F7FFFFF80000000, 0x0015, 0b1, 0b1)"),
    ],
)
def test_vfmul_gives_the_results_of_its_prose_example(shared_tree: Any, fstatus: str, expected: str) -> None:
    tree = shared_tree(["vfmul"])
    setup = (
        f"P0 = {_predicate('0x0111')}; V1 = {_vector('0x12345678_00000000_71800000_80000000')};"
        f" V2 = {_vector('0x00000000_7F800000_71800000_40A00000')};"
    )
    call = "VFMUL(32, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1))"
    assert _run(tree, call, setup, fstatus, modified=True) == expected


@pytest.mark.parametrize(
    ("name", "size", "dst", "src", "expected"),
    [
        # H: 1 + 1 is 2; D: 1 + 2 is 3, 3 - 1 is 2; H: 3 * 2 is 6. Element 0 only is active.
        ("vfadd", 16, "0x3C00", "0x3C00", "0x00000000000000000000000000004000"),
        ("vfadd", 64, "0x3FF0000000000000", "0x4000000000000000", "0x00000000000000004008000000000000"),
        ("vfsub", 64, "0x4008000000000000", "0x3FF0000000000000", "0x00000000000000004000000000000000"),
        ("vfmul", 16, "0x4200", "0x4000", "0x00000000000000000000000000004600"),
    ],
)
def test_the_binary_floating_point_operations_take_each_element_size(
    shared_tree: Any, name: str, size: int, dst: str, src: str, expected: str
) -> None:
    tree = shared_tree([name])
    setup = f"P0 = {_predicate('0x0001')}; V1 = {_vector(dst)}; V2 = {_vector(src)};"
    call = f"{name.upper()}({size}, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1))"
    assert _run(tree, call, setup, modified=True) == f"(SINGLE_STEP, {expected}, 0x0000, 0b0, 0b1)"


# The 16 bytes at DS:0xFFFFF0: elements 0 and 1 are 1 and 2, elements 2 and 3 are inactive and hold a signaling NaN.
_LOW = "0x400000003F800000"
_HIGH = "0x7F80000112345678"


def _memory_run(tree: Any, call: str, setup: str, fstatus: str = "0x0000") -> str:
    """Makes setup with _LOW and _HIGH at DS:0xFFFFF0 and memory naming them, executes call, and gives the event or
    SINGLE_STEP, the low 128 bits of V1, the two quadwords at 0xFFFFF0 and FFLAGS.
    """
    scenario = (
        PAGED
        + f"""
        val scenario : unit -> (event, bits(128), bits(64), bits(64), bits(16))
        function scenario() = {{
          paged(0x000000000080000D);
          {_VECTOR_STATE}
          FSTATUS = Mk_FSTATUS_value({fstatus});
          let _ = emulator_write(64, 0x0000000000FFFFF0, 8, {_LOW});
          let _ = emulator_write(64, 0x0000000000FFFFF8, 8, {_HIGH});
          {setup}
          let memory : address = implicit_location(ref DS, 0x0000000000FFFFF0);
          let raised : event = {_caught(call)};
          (raised, V1[127 .. 0], emulator_read(64, 0x0000000000FFFFF0, 8), emulator_read(64, 0x0000000000FFFFF8, 8),
           FFLAGS.bits)
        }}
    """
    )
    return tree.evaluate(scenario, "scenario()")


@pytest.mark.parametrize(
    ("name", "low"),
    [
        # Each active memory element with 2: 1 + 2 and 2 + 2, 1 - 2 and 2 - 2, 1 * 2 and 2 * 2.
        ("vfadd", "0x4080000040400000"),
        ("vfsub", "0x00000000BF800000"),
        ("vfmul", "0x4080000040000000"),
    ],
)
def test_a_binary_floating_point_operation_to_memory_rewrites_only_the_active_elements(
    shared_tree: Any, name: str, low: str
) -> None:
    tree = shared_tree([name])
    setup = (
        f"P0 = {_predicate('0x0011')}; V1 = {_vector('0x0')}; V2 = {_vector('0x40000000_40000000_40000000_40000000')};"
    )
    result = _memory_run(tree, f"{name.upper()}(32, PREDICATE(ref P0), VECTOR(ref V2), Memory(memory))", setup)
    assert result == f"(SINGLE_STEP, 0x00000000000000000000000000000000, {low}, {_HIGH}, 0x0000)"


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        # 2 with each active memory element: 2 + 1 and 2 + 2, 2 - 1 and 2 - 2, 2 * 1 and 2 * 2.
        ("vfadd", "0x55555555555555554080000040400000"),
        ("vfsub", "0x5555555555555555000000003F800000"),
        ("vfmul", "0x55555555555555554080000040000000"),
    ],
)
def test_a_binary_floating_point_operation_reads_the_active_elements_of_a_memory_source(
    shared_tree: Any, name: str, expected: str
) -> None:
    tree = shared_tree([name])
    setup = f"P0 = {_predicate('0x0011')}; V1 = {_vector('0x55555555_55555555_40000000_40000000')};"
    result = _memory_run(tree, f"{name.upper()}(32, PREDICATE(ref P0), Memory(memory), VECTOR(ref V1))", setup)
    assert result == f"(SINGLE_STEP, {expected}, {_LOW}, {_HIGH}, 0x0000)"


@pytest.mark.parametrize(
    ("name", "src", "expected"),
    [
        # Elements 0 through 2 active. VFNEG: +0, the default NaN and -1; VFABS: -2.5, -0 and 1.
        ("vfneg", "0x11111111_BF800000_7FC00000_00000000", "0x123456783F800000FFC0000080000000"),
        ("vfabs", "0x11111111_3F800000_80000000_C0200000", "0x123456783F8000000000000040200000"),
    ],
)
def test_vfneg_and_vfabs_give_the_results_of_their_prose_examples(
    shared_tree: Any, name: str, src: str, expected: str
) -> None:
    tree = shared_tree([name])
    setup = (
        f"P0 = {_predicate('0x0111')}; V1 = {_vector('0x12345678_12345678_12345678_12345678')}; V2 = {_vector(src)};"
    )
    call = f"{name.upper()}(32, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1))"
    assert _run(tree, call, setup, modified=True) == f"(SINGLE_STEP, {expected}, 0x0000, 0b0, 0b1)"


@pytest.mark.parametrize(
    ("call", "dst", "expected"),
    [
        # DAZ 1: the subnormal keeps its bits, and the signaling NaN stays signaling and generates no NV.
        ("VFNEG_IN_PLACE", "0x99999999_99999999_7F800001_00000001", "0x9999999999999999FF80000180000001"),
        ("VFABS_IN_PLACE", "0x99999999_99999999_FF800001_80000001", "0x99999999999999997F80000100000001"),
    ],
)
def test_vfneg_and_vfabs_change_only_the_sign_bit(shared_tree: Any, call: str, dst: str, expected: str) -> None:
    tree = shared_tree([call.removesuffix("_IN_PLACE").lower()])
    setup = f"P0 = {_predicate('0x0011')}; V1 = {_vector(dst)};"
    result = _run(tree, f"{call}(32, PREDICATE(ref P0), VECTOR(ref V1))", setup, "0x0100", modified=True)
    assert result == f"(SINGLE_STEP, {expected}, 0x0000, 0b0, 0b1)"


@pytest.mark.parametrize(
    ("call", "size", "predicate", "dst", "expected"),
    [
        # H elements 0 and 1: 1 and -inf; D element 0: -2.
        ("VFNEG_IN_PLACE", 16, "0x0005", "0xFC00_3C00", "0x0000000000000000000000007C00BC00"),
        ("VFABS_IN_PLACE", 64, "0x0001", "0xC000000000000000", "0x00000000000000004000000000000000"),
    ],
)
def test_vfneg_and_vfabs_take_each_element_size(
    shared_tree: Any, call: str, size: int, predicate: str, dst: str, expected: str
) -> None:
    tree = shared_tree([call.removesuffix("_IN_PLACE").lower()])
    setup = f"P0 = {_predicate(predicate)}; V1 = {_vector(dst)};"
    result = _run(tree, f"{call}({size}, PREDICATE(ref P0), VECTOR(ref V1))", setup, modified=True)
    assert result == f"(SINGLE_STEP, {expected}, 0x0000, 0b0, 0b1)"


@pytest.mark.parametrize(
    ("name", "src", "low"),
    [
        # The source elements 0 and 1 are 1 and 2, or 1 and -2; the memory destination is written without a read.
        ("vfneg", "0x00000000_00000000_40000000_3F800000", "0xC0000000BF800000"),
        ("vfabs", "0x00000000_00000000_C0000000_3F800000", "0x400000003F800000"),
    ],
)
def test_vfneg_and_vfabs_to_memory_store_only_the_active_elements(
    shared_tree: Any, name: str, src: str, low: str
) -> None:
    tree = shared_tree([name])
    setup = f"P0 = {_predicate('0x0011')}; V1 = {_vector('0x0')}; V2 = {_vector(src)};"
    result = _memory_run(tree, f"{name.upper()}(32, PREDICATE(ref P0), VECTOR(ref V2), Memory(memory))", setup)
    assert result == f"(SINGLE_STEP, 0x00000000000000000000000000000000, {low}, {_HIGH}, 0x0000)"


@pytest.mark.parametrize(
    ("name", "expected"),
    [("vfneg", "0x5555555555555555C0000000BF800000"), ("vfabs", "0x5555555555555555400000003F800000")],
)
def test_vfneg_and_vfabs_read_the_active_elements_of_a_memory_source(
    shared_tree: Any, name: str, expected: str
) -> None:
    tree = shared_tree([name])
    setup = f"P0 = {_predicate('0x0011')}; V1 = {_vector('0x55555555_55555555_55555555_55555555')};"
    result = _memory_run(tree, f"{name.upper()}(32, PREDICATE(ref P0), Memory(memory), VECTOR(ref V1))", setup)
    assert result == f"(SINGLE_STEP, {expected}, {_LOW}, {_HIGH}, 0x0000)"


def _comparison(tree: Any, setup: str, call: str, fstatus: str = "0x0000") -> str:
    """Makes setup with every bit of P3 set, executes call, and gives the event or SINGLE_STEP, the low 32 bits of P3
    zero-extended, FFLAGS, FP_STATE_MODIFIED and VECTOR_STATE_MODIFIED.
    """
    scenario = f"""
        val scenario : unit -> (event, bits(64), bits(16), bits(1), bits(1))
        function scenario() = {{
          {_VECTOR_STATE}
          FSTATUS = Mk_FSTATUS_value({fstatus});
          P3 = {_predicate("0xFFFFFF")};
          {setup}
          let raised : event = {_caught(call)};
          (raised, sail_zero_extend(P3[31 .. 0], 64), FFLAGS.bits, FP_STATE_MODIFIED, VECTOR_STATE_MODIFIED)
        }}
    """
    return tree.evaluate(scenario, "scenario()")


# The VFCMPcc example: element 0 is less (1 and 2), element 1 unordered (a quiet NaN), element 2 equal (-0 and +0),
# and element 3 inactive with a signaling NaN. The conditions in the order of their values: bit 0 greater, bit 1
# equal, bit 2 less, bit 3 unordered.
_LHS = "0x7F800001_80000000_7FC00000_3F800000"
_RHS = "0x3F800000_00000000_3F800000_40000000"
_CONDITIONS = ["F", "GT", "EQ", "GE", "LT", "LG", "LE", "OR", "UN", "UGT", "UEQ", "UGE", "ULT", "NE", "ULE", "T"]


@pytest.mark.parametrize("value", range(16))
def test_vfcmpcc_sets_the_active_elements_whose_relation_its_condition_holds(shared_tree: Any, value: int) -> None:
    tree = shared_tree(["vfcmpcc"])
    equal, less, unordered = (value >> 1 & 1, value >> 2 & 1, value >> 3 & 1)
    bits = less | unordered << 4 | equal << 8
    # A condition that holds for less but not for greater orders the operands: the quiet NaN generates NV.
    invalid = (value >> 2 & 1) != (value & 1)
    setup = f"P0 = {_predicate('0x0111')}; V1 = {_vector(_LHS)}; V2 = {_vector(_RHS)};"
    call = (
        f"VFCMPcc(32, FLOAT_CONDITION_{_CONDITIONS[value]}, PREDICATE(ref P0), VECTOR(ref V1), VECTOR(ref V2),"
        " PREDICATE(ref P3))"
    )
    expected = f"(SINGLE_STEP, 0x{bits:016X}, 0x00{'10' if invalid else '00'}, 0b{int(invalid)}, 0b1)"
    assert _comparison(tree, setup, call) == expected


def test_vfcmpcc_raises_an_enabled_invalid_operation_before_it_writes_the_predicate(shared_tree: Any) -> None:
    tree = shared_tree(["vfcmpcc"])
    setup = f"P0 = {_predicate('0x0111')}; V1 = {_vector(_LHS)}; V2 = {_vector(_RHS)};"
    call = "VFCMPcc(32, FLOAT_CONDITION_LT, PREDICATE(ref P0), VECTOR(ref V1), VECTOR(ref V2), PREDICATE(ref P3))"
    expected = "(FLOATING_POINT_EXCEPTION, 0x0000000000FFFFFF, 0x0000, 0b0, 0b0)"
    assert _comparison(tree, setup, call, "0x0010") == expected


@pytest.mark.parametrize(("fstatus", "expected"), [("0x0000", "0x0000000000000000"), ("0x0100", "0x0000000000000001")])
def test_vfcmpcc_compares_a_subnormal_as_zero_when_daz_is_set(shared_tree: Any, fstatus: str, expected: str) -> None:
    # The subnormal 0x00000001 against -0: greater, or equal when DAZ is 1.
    tree = shared_tree(["vfcmpcc"])
    setup = f"P0 = {_predicate('0x0001')}; V1 = {_vector('0x00000001')}; V2 = {_vector('0x80000000')};"
    call = "VFCMPcc(32, FLOAT_CONDITION_EQ, PREDICATE(ref P0), VECTOR(ref V1), VECTOR(ref V2), PREDICATE(ref P3))"
    assert _comparison(tree, setup, call, fstatus) == f"(SINGLE_STEP, {expected}, 0x0000, 0b0, 0b1)"


def test_vfcmpcc_writes_the_predicate_element_of_each_h_element(shared_tree: Any) -> None:
    # H elements 0 (1 < 2) and 1 (2 < 1 is false); the predicate element of H element i is bit 2i.
    tree = shared_tree(["vfcmpcc"])
    setup = f"P0 = {_predicate('0x0005')}; V1 = {_vector('0x4000_3C00')}; V2 = {_vector('0x3C00_4000')};"
    call = "VFCMPcc(16, FLOAT_CONDITION_LT, PREDICATE(ref P0), VECTOR(ref V1), VECTOR(ref V2), PREDICATE(ref P3))"
    assert _comparison(tree, setup, call) == "(SINGLE_STEP, 0x0000000000000001, 0x0000, 0b0, 0b1)"


def test_vfcmpcc_reads_the_active_rhs_elements_from_memory(shared_tree: Any) -> None:
    # GE with lhs elements 2 and 2 against the memory elements 1 and 2; elements 2 and 3 are inactive.
    tree = shared_tree(["vfcmpcc"])
    call = "VFCMPcc(32, FLOAT_CONDITION_GE, PREDICATE(ref P0), VECTOR(ref V1), Memory(memory), PREDICATE(ref P3))"
    scenario = (
        PAGED
        + f"""
        val scenario : unit -> (event, bits(64), bits(16))
        function scenario() = {{
          paged(0x000000000080000D);
          {_VECTOR_STATE}
          FSTATUS = Mk_FSTATUS_value(0x0000);
          let _ = emulator_write(64, 0x0000000000FFFFF0, 8, {_LOW});
          let _ = emulator_write(64, 0x0000000000FFFFF8, 8, {_HIGH});
          P0 = {_predicate("0x0011")};
          P3 = {_predicate("0xFFFFFF")};
          V1 = {_vector("0x7FC00000_7FC00000_40000000_40000000")};
          let memory : address = implicit_location(ref DS, 0x0000000000FFFFF0);
          let raised : event = {_caught(call)};
          (raised, sail_zero_extend(P3[31 .. 0], 64), FFLAGS.bits)
        }}
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "(SINGLE_STEP, 0x0000000000000011, 0x0000)"


@pytest.mark.parametrize(
    ("fstatus", "expected"),
    [
        # 2.5 and 4: toward positive gives 3 and 4 with NX, nearest even gives 2 and 4.
        ("0x0060", "(SINGLE_STEP, 0x99999999999999994080000040400000, 0x0001, 0b1, 0b1)"),
        ("0x0000", "(SINGLE_STEP, 0x99999999999999994080000040000000, 0x0001, 0b1, 0b1)"),
        # NX_EN 1: the joined NX raises the event.
        ("0x0061", "(FLOATING_POINT_EXCEPTION, 0x99999999999999994080000040200000, 0x0000, 0b0, 0b0)"),
    ],
)
def test_vfint_gives_the_results_of_its_prose_example(shared_tree: Any, fstatus: str, expected: str) -> None:
    tree = shared_tree(["vfint"])
    setup = f"P0 = {_predicate('0x0011')}; V1 = {_vector('0x99999999_99999999_40800000_40200000')};"
    call = "VFINT_IN_PLACE(32, PREDICATE(ref P0), VECTOR(ref V1))"
    assert _run(tree, call, setup, fstatus, modified=True) == expected


def test_vfint_rounds_the_special_values_of_each_active_element(shared_tree: Any) -> None:
    # Toward positive: -0.25 is -0 with NX, the signaling NaN is the quiet NaN 0x7FC00001 with NV, +inf is +inf and the
    # exact 4 generates no cause.
    tree = shared_tree(["vfint"])
    setup = (
        f"P0 = {_predicate('0x1111')}; V1 = {_vector('0x0')}; V2 = {_vector('0x40800000_7F800000_7F800001_BE800000')};"
    )
    call = "VFINT(32, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1))"
    expected = "(SINGLE_STEP, 0x408000007F8000007FC0000180000000, 0x0011, 0b1, 0b1)"
    assert _run(tree, call, setup, "0x0060", modified=True) == expected


@pytest.mark.parametrize(
    ("size", "src", "fstatus", "expected"),
    [
        # H 2.5 toward positive is 3; D -2.5 toward zero is -2.
        (16, "0x4100", "0x0060", "0x00000000000000000000000000004200"),
        (64, "0xC004000000000000", "0x0020", "0x0000000000000000C000000000000000"),
    ],
)
def test_vfint_takes_each_element_size(shared_tree: Any, size: int, src: str, fstatus: str, expected: str) -> None:
    tree = shared_tree(["vfint"])
    setup = f"P0 = {_predicate('0x0001')}; V1 = {_vector('0x0')}; V2 = {_vector(src)};"
    call = f"VFINT({size}, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1))"
    assert _run(tree, call, setup, fstatus, modified=True) == f"(SINGLE_STEP, {expected}, 0x0001, 0b1, 0b1)"


def test_vfint_reads_the_active_elements_of_a_memory_source(shared_tree: Any) -> None:
    # The memory elements 1 and 2 are integral: no cause.
    tree = shared_tree(["vfint"])
    setup = f"P0 = {_predicate('0x0011')}; V1 = {_vector('0x55555555_55555555_55555555_55555555')};"
    result = _memory_run(tree, "VFINT(32, PREDICATE(ref P0), Memory(memory), VECTOR(ref V1))", setup, "0x0020")
    assert result == f"(SINGLE_STEP, 0x5555555555555555400000003F800000, {_LOW}, {_HIGH}, 0x0000)"


def test_vfint_to_memory_stores_only_the_active_elements(shared_tree: Any) -> None:
    # 2.5 and -2.5 toward zero are 2 and -2 with NX; elements 2 and 3 keep their bytes.
    tree = shared_tree(["vfint"])
    setup = (
        f"P0 = {_predicate('0x0011')}; V1 = {_vector('0x0')}; V2 = {_vector('0x00000000_00000000_C0200000_40200000')};"
    )
    result = _memory_run(tree, "VFINT(32, PREDICATE(ref P0), VECTOR(ref V2), Memory(memory))", setup, "0x0020")
    assert result == f"(SINGLE_STEP, 0x00000000000000000000000000000000, 0xC000000040000000, {_HIGH}, 0x0001)"
