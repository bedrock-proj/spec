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


def _gather(setup: str, address: str, govern: str, completion: str, times: int) -> str:
    """A scenario that makes setup and executes VGATHER.Q with the address times, as the step repeats it while PC
    stays at it, and gives the last event or SINGLE_STEP, the low 128 bits of V1, the low 16 bits of P1 and next_pc.
    """
    calls = "\n".join(
        "            next_pc = 0x0000000000003008;\n"
        f"            VGATHER(64, PREDICATE(ref P0), PREDICATE(ref P1), {address}, VECTOR(ref V1));"
        for _ in range(times)
    )
    return (
        PAGED
        + f"""
        val scenario : unit -> (event, bits(128), bits(16), bits(64))
        function scenario() = {{
          paged(0x000000000080002D);
          {VLEN_128}
          {setup}
          PC = 0x0000000000003000;
          V1 = {_vector("0x00000000_00000000_00000000_00000000")};
          P0 = {_predicate(govern)};
          P1 = {_predicate(completion)};
          let raised : event = try {{
{calls}
            SINGLE_STEP
          }} catch {{ Event(found) => found }};
          (raised, V1[127 .. 0], P1[15 .. 0], next_pc)
        }}
    """
    )


_STRIDE = "struct {base = Some(GENERAL(ref R1)), stride = Some(GENERAL(ref R2)), index = None(), scaled = false,"
_STRIDE += " displacement = sail_zeros(64)} : element_address"
_TWO_VALUES = """
          let _ = emulator_write(64, 0x0000000000FFFFF0, 8, 0x1111111111111111);
          let _ = emulator_write(64, 0x0000000000FFFFF8, 8, 0x2222222222222222);
          R2 = 0x0000000000000008;
"""


@pytest.mark.parametrize(
    ("times", "expected"),
    [
        # One execution completes the pending element with the least index; another is pending, so PC stays.
        (1, "(SINGLE_STEP, 0x00000000000000001111111111111111, 0x0001, 0x0000000000003000)"),
        # The next execution completes the last pending element, and the instruction completes.
        (2, "(SINGLE_STEP, 0x22222222222222221111111111111111, 0x0101, 0x0000000000003008)"),
        # With every governed element complete, an execution accesses no memory and completes.
        (3, "(SINGLE_STEP, 0x22222222222222221111111111111111, 0x0101, 0x0000000000003008)"),
    ],
)
def test_vgather_completes_one_pending_element_per_execution(make_tree: Any, times: int, expected: str) -> None:
    # Gather and Scatter Addresses: element i of [base + stride] is at base + i * stride.
    tree = make_tree(["vgather"])
    scenario = _gather(f"{_TWO_VALUES} R1 = 0x0000000000FFFFF0;", _STRIDE, "0x0101", "0x0000", times)
    assert tree.evaluate(scenario, "scenario()") == expected


def test_vgather_keeps_its_completed_elements_after_a_fault(make_tree: Any) -> None:
    # A fault commits no destination value and no completion bit for its element, but the normalized completion
    # predicate and element 0, completed before, stay; a retry attempts only element 1.
    tree = make_tree(["vgather"])
    scenario = _gather(f"{_TWO_VALUES} R1 = 0x0000000000FFFFF8;", _STRIDE, "0x0101", "0x0000", 2)
    expected = "(PAGE_NOT_PRESENT, 0x00000000000000002222222222222222, 0x0001, 0x0000000000003008)"
    assert tree.evaluate(scenario, "scenario()") == expected


def test_vgather_clears_the_completion_bits_that_the_governing_predicate_does_not_select(make_tree: Any) -> None:
    # Ps AND G: the completion bit of element 1 and the bits between significant positions clear, and element 0
    # still counts as complete, so no element is pending.
    tree = make_tree(["vgather"])
    scenario = _gather(f"{_TWO_VALUES} R1 = 0x0000000000FFFFF0;", _STRIDE, "0x0001", "0xFFFF", 1)
    assert tree.evaluate(scenario, "scenario()") == (
        "(SINGLE_STEP, 0x00000000000000000000000000000000, 0x0001, 0x0000000000003008)"
    )


def _scatter(base: int, govern: str, completion: str, times: int) -> str:
    """A scenario that executes VSCATTER.Q [R1 + R2] of the elements 0x1111111111111111 and 0x2222222222222222 times,
    as the step repeats it while PC stays at it, and gives the last event or SINGLE_STEP, the quadwords at base and at
    base + 8, the low 16 bits of P1 and next_pc.
    """
    first, second = f"0x{base:016X}", f"0x{base + 8:016X}"
    calls = "\n".join(
        "            next_pc = 0x0000000000003008;\n"
        f"            VSCATTER(64, PREDICATE(ref P0), PREDICATE(ref P1), VECTOR(ref V1), {_STRIDE});"
        for _ in range(times)
    )
    return (
        PAGED
        + f"""
        val scenario : unit -> (event, bits(64), bits(64), bits(16), bits(64))
        function scenario() = {{
          paged(0x000000000080002D);
          {VLEN_128}
          let _ = emulator_write(64, {first}, 8, 0xAAAAAAAAAAAAAAAA);
          let _ = emulator_write(64, {second}, 8, 0xAAAAAAAAAAAAAAAA);
          R1 = {first};
          R2 = 0x0000000000000008;
          PC = 0x0000000000003000;
          V1 = {_vector("0x22222222_22222222_11111111_11111111")};
          P0 = {_predicate(govern)};
          P1 = {_predicate(completion)};
          let raised : event = try {{
{calls}
            SINGLE_STEP
          }} catch {{ Event(found) => found }};
          (raised, emulator_read(64, {first}, 8), emulator_read(64, {second}, 8), P1[15 .. 0], next_pc)
        }}
    """
    )


@pytest.mark.parametrize(
    ("times", "expected"),
    [
        # One execution stores the pending element with the least index; another is pending, so PC stays.
        (1, "(SINGLE_STEP, 0x1111111111111111, 0xAAAAAAAAAAAAAAAA, 0x0001, 0x0000000000003000)"),
        # The next execution stores the last pending element, and the instruction completes.
        (2, "(SINGLE_STEP, 0x1111111111111111, 0x2222222222222222, 0x0101, 0x0000000000003008)"),
    ],
)
def test_vscatter_stores_one_pending_element_per_execution(make_tree: Any, times: int, expected: str) -> None:
    tree = make_tree(["vscatter"])
    assert tree.evaluate(_scatter(0xFFFFE8, "0x0101", "0x0000", times), "scenario()") == expected


def test_vscatter_leaves_the_completion_bit_of_a_faulting_element_clear(make_tree: Any) -> None:
    # Element 0 at 0xFFFFF8 is stored and complete. Element 1 at 0x1000000 is not mapped: the fault stores nothing
    # there and leaves its completion bit clear, so a retry attempts it again.
    tree = make_tree(["vscatter"])
    expected = "(PAGE_NOT_PRESENT, 0x1111111111111111, 0xAAAAAAAAAAAAAAAA, 0x0001, 0x0000000000003008)"
    assert tree.evaluate(_scatter(0xFFFFF8, "0x0101", "0x0000", 2), "scenario()") == expected


def test_vscatter_attempts_no_element_whose_completion_bit_is_set(make_tree: Any) -> None:
    # Completion bit of element 0 already set: the execution stores only element 1 and completes.
    tree = make_tree(["vscatter"])
    expected = "(SINGLE_STEP, 0xAAAAAAAAAAAAAAAA, 0x2222222222222222, 0x0101, 0x0000000000003008)"
    assert tree.evaluate(_scatter(0xFFFFE8, "0x0101", "0x0001", 1), "scenario()") == expected


@pytest.mark.parametrize(
    ("index", "scaled", "expected"),
    [
        # With the size W, [base + index] sign-extends the index element 0xFFF8: 0x2000 + (-8).
        ("Some(VECTOR(ref V2))", "false", "0x0000000000001FF8"),
        # [base + index * scale] zero-extends it and multiplies it by E = 2: 0x2000 + 0x1FFF0.
        ("Some(VECTOR(ref V2))", "true", "0x0000000000021FF0"),
    ],
)
def test_the_index_forms_extend_the_index_element_as_their_table_row_gives(
    make_tree: Any, index: str, scaled: str, expected: str
) -> None:
    tree = make_tree(["vgather"])
    scenario = f"""
        val scenario : unit -> bits(64)
        function scenario() = {{
          {VLEN_128}
          R1 = 0x0000000000002000;
          V2 = {_vector("0x00000000_00000000_00000000_0000FFF8")};
          let address : element_address =
            struct {{base = Some(GENERAL(ref R1)), stride = None(), index = {index}, scaled = {scaled},
                     displacement = sail_zeros(64)}};
          element_address_of(address, 16, 0).offset
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


_FP_STATE = """
          FFLAGS = Mk_FFLAGS_value(0x0000);
          FP_STATE_MODIFIED = 0b0;
"""


@pytest.mark.parametrize(
    ("predicate", "fstatus", "expected"),
    [
        # Elements 0, 1 and 3 are active: 2, sqrt(2) rounded to 0x3FB504F3 with NX, and 3. Element 2 is inactive: it
        # keeps -1 and generates no cause.
        ("0x1011", "0x0000", "(SINGLE_STEP, 0x40400000BF8000003FB504F340000000, 0x0001)"),
        # Element 2 active too: the root of -1 is the default NaN with NV, and the causes of the elements join.
        ("0x1111", "0x0000", "(SINGLE_STEP, 0x404000007FC000003FB504F340000000, 0x0011)"),
        # With NX_EN 1, the joined NX raises FLOATING_POINT_EXCEPTION: no element and no flag is written.
        ("0x1011", "0x0001", "(FLOATING_POINT_EXCEPTION, 0x41100000BF8000004000000040800000, 0x0000)"),
    ],
)
def test_vfsqrt_tests_the_joined_causes_of_its_active_elements(
    make_tree: Any, predicate: str, fstatus: str, expected: str
) -> None:
    tree = make_tree(["vfsqrt"])
    scenario = f"""
        val scenario : unit -> (event, bits(128), bits(16))
        function scenario() = {{
          {VLEN_128}
          {_FP_STATE}
          FSTATUS = Mk_FSTATUS_value({fstatus});
          V1 = {_vector("0x41100000_BF800000_40000000_40800000")};
          P0 = {_predicate(predicate)};
          let raised : event = try {{
            VFSQRT_IN_PLACE(32, PREDICATE(ref P0), VECTOR(ref V1));
            SINGLE_STEP
          }} catch {{ Event(found) => found }};
          (raised, V1[127 .. 0], FFLAGS.bits)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("predicate", "vector", "expected"),
    [
        # In element order from -0: -0 + 1 = 1, then 1 + 2^-24 twice, each a tie that rounds to 1 with NX. The sum of
        # the two small elements first would give 0x3F800001.
        ("0x1111", "0x00000000_33800000_33800000_3F800000", "(0x000000003F800000, 0x0001)"),
        # No active element gives negative zero.
        ("0x0000", "0x00000000_33800000_33800000_3F800000", "(0x0000000080000000, 0x0000)"),
        # +infinity + -infinity is invalid: the default NaN and NV.
        ("0x0011", "0x00000000_00000000_FF800000_7F800000", "(0x000000007FC00000, 0x0010)"),
    ],
)
def test_vfredadd_adds_the_active_elements_in_element_order(
    make_tree: Any, predicate: str, vector: str, expected: str
) -> None:
    tree = make_tree(["vfredadd"])
    scenario = f"""
        val scenario : unit -> (bits(64), bits(16))
        function scenario() = {{
          {VLEN_128}
          {_FP_STATE}
          FSTATUS = Mk_FSTATUS_value(0x0000);
          F1 = 0xFFFFFFFFFFFFFFFF;
          V1 = {_vector(vector)};
          P0 = {_predicate(predicate)};
          VFREDADD(32, PREDICATE(ref P0), VECTOR(ref V1), FLOAT(ref F1));
          (F1, FFLAGS.bits)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("expected", "result"),
    [
        # A value that differs from expected: WAIT returns without arming the monitor.
        ("0x0000000000000007", "(SINGLE_STEP, None(()))"),
        # An equal value: WAIT arms the monitor at the resolved physical start address and returns, a spurious
        # return. The page maps the linear address 0x812340 to the physical address 0x812340.
        ("0x0000000005060708", "(SINGLE_STEP, Some(0x0000000000812340))"),
    ],
)
def test_wait_arms_the_monitor_only_while_the_value_equals_expected(make_tree: Any, expected: str, result: str) -> None:
    tree = make_tree(["wait"])
    scenario = (
        PAGED
        + f"""
        val scenario : unit -> (event, option(bits(64)))
        function scenario() = {{
          paged(0x000000000080002D);
          wait_monitor = None();
          R1 = {expected};
          let raised : event = try {{
            WAIT(32, GENERAL(ref R1), struct {{segment = ref DS, offset = 0x0000000000812340}});
            SINGLE_STEP
          }} catch {{ Event(found) => found }};
          (raised, wait_monitor)
        }}
    """
    )
    assert tree.evaluate(scenario, "scenario()") == result


_CFI_STATE = """
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          SS = Mk_SEGMENT_value(0x0000000000003FFE);
          LANDING_PENDING = 0b0;
          LPC = sail_zeros(64);
          LPA = Mk_LPA_value(sail_zeros(64));
          SP = 0x0000000000008000;
          PC = 0x0000000000003000;
          instruction_bytes = 3;
"""


def _protected(key: str, between: str) -> str:
    """A scenario that executes PCALL to 0x5000 at 0x3000, then between, then PRET, and gives the event or
    SINGLE_STEP, next_pc and SP.
    """
    return f"""
        val scenario : unit -> (event, bits(64), bits(64))
        function scenario() = {{
          {_CFI_STATE}
          LKH = 0x0123456789ABCDEF;
          LKL = {key};
          let raised : event = try {{
            PCALL(Relative(0x0000000000002000));
            {between}
            PRET();
            SINGLE_STEP
          }} catch {{ Event(found) => found }};
          (raised, next_pc, SP)
        }}
    """


@pytest.mark.parametrize(
    ("key", "between", "expected"),
    [
        # PCALL writes the record and PRET authenticates it: PC returns to 0x3003 and SP to its value before PCALL.
        ("0x0FEDCBA987654321", "", "(SINGLE_STEP, 0x0000000000003003, 0x0000000000008000)"),
        # A changed PA in the record fails the authentication: PRET changes neither PC nor SP.
        (
            "0x0FEDCBA987654321",
            "let _ = emulator_write(64, 0x0000000000007FF8, 8, 0x0000000000000001);",
            "(RETURN_AUTHENTICATION_FAILURE, 0x0000000000005000, 0x0000000000007FF0)",
        ),
    ],
)
def test_pret_authenticates_the_record_that_pcall_writes(make_tree: Any, key: str, between: str, expected: str) -> None:
    tree = make_tree(["pcall", "pret"])
    assert tree.evaluate(_protected(key, between), "scenario()") == expected


def test_pcall_with_a_zero_key_raises_invalid_control_transition(make_tree: Any) -> None:
    # LINK_KEY: a zero key raises the event before any access to the stack; SP keeps its value.
    tree = make_tree(["pcall", "pret"])
    scenario = f"""
        val scenario : unit -> (event, bits(64))
        function scenario() = {{
          {_CFI_STATE}
          LKH = sail_zeros(64);
          LKL = sail_zeros(64);
          let raised : event = try {{ PCALL(Relative(0x0000000000002000)); SINGLE_STEP }} catch {{
            Event(found) => found
          }};
          (raised, SP)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == "(INVALID_CONTROL_TRANSITION, 0x0000000000008000)"


@pytest.mark.parametrize(
    ("sp", "expected"),
    [
        # A resident continuation whose PA binds it to the current SS:SP authenticates: SP rises by 16.
        ("0x0000000000007FF0", "(SINGLE_STEP, 0x0000000000004000, 0x0000000000008000)"),
        # SP moved after the PA was made: the authentication fails and nothing changes.
        ("0x0000000000007FE0", "(RETURN_AUTHENTICATION_FAILURE, 0x0000000000000000, 0x0000000000007FE0)"),
    ],
)
def test_pret_authenticates_a_resident_continuation_against_ss_sp(make_tree: Any, sp: str, expected: str) -> None:
    tree = make_tree(["pret"])
    scenario = f"""
        val scenario : unit -> (event, bits(64), bits(64))
        function scenario() = {{
          {_CFI_STATE}
          LKH = 0x0123456789ABCDEF;
          LKL = 0x0FEDCBA987654321;
          next_pc = sail_zeros(64);
          LPC = 0x0000000000004000;
          let pa = pointer_authentication(PA_NEAR, LPC, sail_zeros(64), 0x0000000000007FF0);
          LPA = [Mk_LPA_value(sail_zeros(64)) with A = 0b1, PA = pa];
          SP = {sp};
          let raised : event = try {{ PRET(); SINGLE_STEP }} catch {{ Event(found) => found }};
          (raised, next_pc, SP)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected
