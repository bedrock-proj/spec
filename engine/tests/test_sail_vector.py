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


def test_vand_ands_the_active_elements_and_keeps_the_inactive_ones(shared_tree: Any) -> None:
    # Predicates: for the size L, bits 0, 4 and 12 make elements 0, 1 and 3 active. Element 2 keeps its value, and the
    # bits at VLEN and above become 0 (Vector Elements).
    tree = shared_tree(["vand"])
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
    shared_tree: Any, predicate: str, expected: str
) -> None:
    tree = shared_tree(["vmov"])
    scenario = (
        PAGED
        + f"""
        val scenario : unit -> (event, bits(64), bits(64))
        function scenario() = {{
          paged(0x000000000080000D);
          {VLEN_128}
          let _ = emulator_write(64, 0x0000000000FFFFF8, 8, 0xAAAAAAAAAAAAAAAA);
          let _ = emulator_write(64, 0x0000000001000000, 8, 0xAAAAAAAAAAAAAAAA);
          V1 = {_vector("0x44444444_33333333_22222222_11111111")};
          P0 = {_predicate(predicate)};
          let memory : address = implicit_location(ref DS, 0x0000000000FFFFF8);
          let raised : event = try {{
            VMOV(32, PREDICATE(ref P0), VECTOR(ref V1), Memory(memory));
            SINGLE_STEP
          }} catch {{ Event(found, _) => found }};
          (raised, emulator_read(64, 0x0000000000FFFFF8, 8), emulator_read(64, 0x0000000001000000, 8))
        }}
    """
    )
    assert tree.evaluate(scenario, "scenario()") == expected


def test_vmov_without_a_predicate_copies_the_low_vlen_bits(shared_tree: Any) -> None:
    # Vector Elements: the write gives 0 to the bits at VLEN and above, also those that the source holds.
    tree = shared_tree(["vmov"])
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
def test_vredadd_sums_the_active_elements_modulo_their_width(shared_tree: Any, predicate: str, expected: str) -> None:
    tree = shared_tree(["vredadd"])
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


def test_pand_ands_the_packed_values_and_clears_the_bits_at_vlen_8_and_above(shared_tree: Any) -> None:
    # PAND: every bit of the packed value, the positions between the significant ones included.
    tree = shared_tree(["pand"])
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
def test_ploop_builds_the_next_predicate_chunk(shared_tree: Any, remaining: str, offset: str, expected: str) -> None:
    tree = shared_tree(["ploop"])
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
          }} catch {{ Event(found, _) => found }};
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
          paged(0x000000000080000D);
          {VLEN_128}
          {setup}
          PC = 0x0000000000003000;
          V1 = {_vector("0x00000000_00000000_00000000_00000000")};
          P0 = {_predicate(govern)};
          P1 = {_predicate(completion)};
          let raised : event = try {{
{calls}
            SINGLE_STEP
          }} catch {{ Event(found, _) => found }};
          (raised, V1[127 .. 0], P1[15 .. 0], next_pc)
        }}
    """
    )


_STRIDE = "struct {base = Some(GENERAL(ref R1)), stride = Some(GENERAL(ref R2)), index = None(), scaled = false,"
_STRIDE += " displacement = sail_zeros(64), explicit = struct {operand = 2, memory_operand = 0}} : element_address"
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
def test_vgather_completes_one_pending_element_per_execution(shared_tree: Any, times: int, expected: str) -> None:
    # Gather and Scatter Addresses: element i of [base + stride] is at base + i * stride.
    tree = shared_tree(["vgather"])
    scenario = _gather(f"{_TWO_VALUES} R1 = 0x0000000000FFFFF0;", _STRIDE, "0x0101", "0x0000", times)
    assert tree.evaluate(scenario, "scenario()") == expected


def test_vgather_keeps_its_completed_elements_after_a_fault(shared_tree: Any) -> None:
    # A fault commits no destination value and no completion bit for its element, but the normalized completion
    # predicate and element 0, completed before, stay; a retry attempts only element 1.
    tree = shared_tree(["vgather"])
    scenario = _gather(f"{_TWO_VALUES} R1 = 0x0000000000FFFFF8;", _STRIDE, "0x0101", "0x0000", 2)
    expected = "(PAGE_NOT_PRESENT, 0x00000000000000002222222222222222, 0x0001, 0x0000000000003008)"
    assert tree.evaluate(scenario, "scenario()") == expected


def _gather_after_fault(handler: str) -> str:
    """A scenario where VGATHER.Q completes element 0 and faults on element 1, a handler runs, and VGATHER executes
    again at the saved PC; it gives the event or SINGLE_STEP of that execution, the low 128 bits of V1, the low 16 bits
    of P1 and next_pc.
    """
    call = (
        f"next_pc = 0x0000000000003008; VGATHER(64, PREDICATE(ref P0), PREDICATE(ref P1), {_STRIDE}, VECTOR(ref V1));"
    )
    return (
        PAGED
        + f"""
        val scenario : unit -> (event, bits(128), bits(16), bits(64))
        function scenario() = {{
          paged(0x000000000080000D);
          {VLEN_128}
          {_TWO_VALUES}
          R1 = 0x0000000000FFFFF8;
          PC = 0x0000000000003000;
          V1 = {_vector("0x00000000_00000000_00000000_00000000")};
          P0 = {_predicate("0x0101")};
          P1 = {_predicate("0x0000")};
          let first : event = try {{ {call} {call} SINGLE_STEP }} catch {{ Event(found, _) => found }};
          assert(first == PAGE_NOT_PRESENT, "element 1 faults");
          {handler}
          let raised : event = try {{ {call} SINGLE_STEP }} catch {{ Event(found, _) => found }};
          (raised, V1[127 .. 0], P1[15 .. 0], next_pc)
        }}
    """
    )


def test_a_handler_completes_a_faulting_gather_element_by_its_completion_bit(shared_tree: Any) -> None:
    # Failures of an Element Access: the handler writes element 1 of dst and its completion bit (bit 8); the execution
    # at the saved PC finds no pending element and ends without a load of element 1.
    tree = shared_tree(["vgather"])
    handler = f"V1 = {_vector('0x33333333_33333333_00000000_00000000')} | V1; P1 = {_predicate('0x0101')};"
    expected = "(SINGLE_STEP, 0x33333333333333332222222222222222, 0x0101, 0x0000000000003008)"
    assert tree.evaluate(_gather_after_fault(handler), "scenario()") == expected


def test_a_gather_retried_without_a_change_accesses_the_pending_element_again(shared_tree: Any) -> None:
    # Failures of an Element Access: a return to the saved PC with nothing changed loads the pending element 1 again,
    # which faults again; element 0 stays complete.
    tree = shared_tree(["vgather"])
    expected = "(PAGE_NOT_PRESENT, 0x00000000000000002222222222222222, 0x0001, 0x0000000000003008)"
    assert tree.evaluate(_gather_after_fault(""), "scenario()") == expected


def test_vgather_clears_the_completion_bits_that_the_governing_predicate_does_not_select(shared_tree: Any) -> None:
    # Ps AND G: the completion bit of element 1 and the bits between significant positions clear, and element 0
    # still counts as complete, so no element is pending.
    tree = shared_tree(["vgather"])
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
          paged(0x000000000080000D);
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
          }} catch {{ Event(found, _) => found }};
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
def test_vscatter_stores_one_pending_element_per_execution(shared_tree: Any, times: int, expected: str) -> None:
    tree = shared_tree(["vscatter"])
    assert tree.evaluate(_scatter(0xFFFFE8, "0x0101", "0x0000", times), "scenario()") == expected


def test_vscatter_leaves_the_completion_bit_of_a_faulting_element_clear(shared_tree: Any) -> None:
    # Element 0 at 0xFFFFF8 is stored and complete. Element 1 at 0x1000000 is not mapped: the fault stores nothing
    # there and leaves its completion bit clear, so a retry attempts it again.
    tree = shared_tree(["vscatter"])
    expected = "(PAGE_NOT_PRESENT, 0x1111111111111111, 0xAAAAAAAAAAAAAAAA, 0x0001, 0x0000000000003008)"
    assert tree.evaluate(_scatter(0xFFFFF8, "0x0101", "0x0000", 2), "scenario()") == expected


def test_vscatter_attempts_no_element_whose_completion_bit_is_set(shared_tree: Any) -> None:
    # Completion bit of element 0 already set: the execution stores only element 1 and completes.
    tree = shared_tree(["vscatter"])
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
    shared_tree: Any, index: str, scaled: str, expected: str
) -> None:
    tree = shared_tree(["vgather"])
    scenario = f"""
        val scenario : unit -> bits(64)
        function scenario() = {{
          {VLEN_128}
          R1 = 0x0000000000002000;
          V2 = {_vector("0x00000000_00000000_00000000_0000FFF8")};
          let address : element_address =
            struct {{base = Some(GENERAL(ref R1)), stride = None(), index = {index}, scaled = {scaled},
                     displacement = sail_zeros(64), explicit = struct {{operand = 2, memory_operand = 0}}}};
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
    shared_tree: Any, predicate: str, fstatus: str, expected: str
) -> None:
    tree = shared_tree(["vfsqrt"])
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
          }} catch {{ Event(found, _) => found }};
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
    shared_tree: Any, predicate: str, vector: str, expected: str
) -> None:
    tree = shared_tree(["vfredadd"])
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
def test_wait_arms_the_monitor_only_while_the_value_equals_expected(
    shared_tree: Any, expected: str, result: str
) -> None:
    tree = shared_tree(["wait"])
    scenario = (
        PAGED
        + f"""
        val scenario : unit -> (event, option(bits(64)))
        function scenario() = {{
          paged(0x000000000080000D);
          wait_monitor = None();
          R1 = {expected};
          let raised : event = try {{
            WAIT(32, GENERAL(ref R1), implicit_location(ref DS, 0x0000000000812340));
            SINGLE_STEP
          }} catch {{ Event(found, _) => found }};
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
          }} catch {{ Event(found, _) => found }};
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
def test_pret_authenticates_the_record_that_pcall_writes(
    shared_tree: Any, key: str, between: str, expected: str
) -> None:
    tree = shared_tree(["pcall", "pret"])
    assert tree.evaluate(_protected(key, between), "scenario()") == expected


@pytest.mark.parametrize(
    ("call", "ret", "expected"),
    [
        # Protected Continuations: RET after PCALL reads only the PC slot of the 16-byte record at 0x7FF0, leaves SP at
        # 0x7FF8 and does not authenticate.
        ("PCALL", "RET", "(SINGLE_STEP, 0x0000000000003003, 0x0000000000007FF8)"),
        # RET after FPCALL returns through the resident continuation and adds 16 to SP, without authentication.
        ("FPCALL", "RET", "(SINGLE_STEP, 0x0000000000003003, 0x0000000000008000)"),
        # PRET after CALL reads the 16 bytes at 0x7FF8; the PA slot at 0x8000, which CALL did not write, holds 0, so
        # the authentication fails and PRET changes neither PC nor SP.
        ("CALL", "PRET", "(RETURN_AUTHENTICATION_FAILURE, 0x0000000000005000, 0x0000000000007FF8)"),
    ],
)
def test_a_return_that_does_not_match_its_call_applies_its_own_rules(
    shared_tree: Any, call: str, ret: str, expected: str
) -> None:
    tree = shared_tree([call.lower(), ret.lower()])
    scenario = f"""
        val scenario : unit -> (event, bits(64), bits(64))
        function scenario() = {{
          {_CFI_STATE}
          LKH = 0x0123456789ABCDEF;
          LKL = 0x0FEDCBA987654321;
          let raised : event = try {{
            {call}(Relative(0x0000000000002000));
            {ret}();
            SINGLE_STEP
          }} catch {{ Event(found, _) => found }};
          (raised, next_pc, SP)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


def test_pcall_with_a_zero_key_raises_invalid_control_transition(shared_tree: Any) -> None:
    # LINK_KEY: a zero key raises the event before any access to the stack; SP keeps its value.
    tree = shared_tree(["pcall", "pret"])
    scenario = f"""
        val scenario : unit -> (event, bits(64))
        function scenario() = {{
          {_CFI_STATE}
          LKH = sail_zeros(64);
          LKL = sail_zeros(64);
          let raised : event = try {{ PCALL(Relative(0x0000000000002000)); SINGLE_STEP }} catch {{
            Event(found, _) => found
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
def test_pret_authenticates_a_resident_continuation_against_ss_sp(shared_tree: Any, sp: str, expected: str) -> None:
    tree = shared_tree(["pret"])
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
          let raised : event = try {{ PRET(); SINGLE_STEP }} catch {{ Event(found, _) => found }};
          (raised, next_pc, SP)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


def _predicate_scenario(setup: str, call: str, result: str) -> str:
    """A scenario at VLEN 128 that makes setup, executes call at PC 0x3000 with next_pc 0x3008 and gives the event or
    SINGLE_STEP and result, of 64 bits.
    """
    return f"""
        val scenario : unit -> (event, bits(64))
        function scenario() = {{
          {VLEN_128}
          PC = 0x0000000000003000;
          next_pc = 0x0000000000003008;
          {setup}
          let raised : event = try {{ {call}; SINGLE_STEP }} catch {{ Event(found, _) => found }};
          (raised, {result})
        }}
    """


_TARGET = "Relative(0x0000000000000100)"
_NEXT = "(SINGLE_STEP, 0x0000000000003008)"
_TAKEN = "(SINGLE_STEP, 0x0000000000003100)"


@pytest.mark.parametrize(
    ("name", "call", "predicate", "expected"),
    [
        # For the size L, bits 0, 4, 8 and 12 are the significant positions: all set takes the branch.
        ("bpall", "BPALL(32, PREDICATE(ref P0), {target})", "0x1111", _TAKEN),
        # Bits between the significant positions do not make up for a clear one.
        ("bpall", "BPALL(32, PREDICATE(ref P0), {target})", "0xFFEF", _NEXT),
        ("bpany", "BPANY(PREDICATE(ref P0), {target})", "0x0100", _TAKEN),
        ("bpany", "BPANY(PREDICATE(ref P0), {target})", "0x0000", _NEXT),
        # A bit at VLEN/8 or above takes no part in the decision.
        ("bpany", "BPANY(PREDICATE(ref P0), {target})", "0x10000", _NEXT),
        ("bpnone", "BPNONE(PREDICATE(ref P0), {target})", "0x10000", _TAKEN),
        ("bpnone", "BPNONE(PREDICATE(ref P0), {target})", "0x0002", _NEXT),
    ],
)
def test_the_predicate_branches_test_the_positions_their_prose_gives(
    shared_tree: Any, name: str, call: str, predicate: str, expected: str
) -> None:
    tree = shared_tree([name])
    scenario = _predicate_scenario(f"P0 = {_predicate(predicate)};", call.format(target=_TARGET), "next_pc")
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("name", "call", "predicate", "expected"),
    [
        # For the size W, the significant positions are the even bits; bits 1, 3, 5 and 7 are not counted.
        ("pcount", "PCOUNT(16, PREDICATE(ref P0), GENERAL(ref R1))", "0x03FF", "0x0000000000000005"),
        # For the size L, elements 2 and 3 are set: the first is 2 and the last is 3.
        ("pfirst", "PFIRST(32, PREDICATE(ref P0), GENERAL(ref R1))", "0x1100", "0x0000000000000002"),
        ("plast", "PLAST(32, PREDICATE(ref P0), GENERAL(ref R1))", "0x1100", "0x0000000000000003"),
        # No significant position set: UINT64_MAX.
        ("pfirst", "PFIRST(32, PREDICATE(ref P0), GENERAL(ref R1))", "0x0EEE", "0xFFFFFFFFFFFFFFFF"),
        ("plast", "PLAST(32, PREDICATE(ref P0), GENERAL(ref R1))", "0x0EEE", "0xFFFFFFFFFFFFFFFF"),
    ],
)
def test_the_predicate_scans_write_a_general_register(
    shared_tree: Any, name: str, call: str, predicate: str, expected: str
) -> None:
    tree = shared_tree([name])
    scenario = _predicate_scenario(f"R1 = 0x7777777777777777; P0 = {_predicate(predicate)};", call, "R1")
    assert tree.evaluate(scenario, "scenario()") == f"(SINGLE_STEP, {expected})"


_P0, _P1, _P3 = _predicate("0x00FF"), _predicate("0x5555"), _predicate("0x1F0F0")


@pytest.mark.parametrize(
    ("name", "call", "setup", "expected"),
    [
        # The old destination has bits at VLEN/8 and above: every write of a predicate result clears them.
        ("pfalse", "PFALSE(PREDICATE(ref P3))", "", "0x0000"),
        ("ptrue", "PTRUE(16, PREDICATE(ref P3))", "", "0x5555"),
        # The start is 6 modulo the 4 elements of L: elements 2 and 3 are set.
        ("phead", "PHEAD(32, GENERAL(ref R1), PREDICATE(ref P3))", "R1 = 0x0000000000000006;", "0x1100"),
        # The boundary is 7 modulo 4: elements 0 through 2 are set.
        ("ptail", "PTAIL(32, GENERAL(ref R1), PREDICATE(ref P3))", "R1 = 0x0000000000000007;", "0x0111"),
        # A zero boundary clears every bit.
        ("ptail", "PTAIL(32, GENERAL(ref R1), PREDICATE(ref P3))", "R1 = 0x0000000000000004;", "0x0000"),
        # The packed operations take every bit below VLEN/8, the bits between significant positions too.
        ("pnot", "PNOT(PREDICATE(ref P3))", f"P3 = {_P3};", "0x0F0F"),
        ("por", "POR(PREDICATE(ref P1), PREDICATE(ref P3))", f"P1 = {_P1}; P3 = {_P3};", "0xF5F5"),
        ("pxor", "PXOR(PREDICATE(ref P1), PREDICATE(ref P3))", f"P1 = {_P1}; P3 = {_P3};", "0xA5A5"),
        # A set control bit takes the source bit; a clear one keeps the old destination bit.
        (
            "psel",
            "PSEL(PREDICATE(ref P0), PREDICATE(ref P1), PREDICATE(ref P3))",
            f"P0 = {_P0}; P1 = {_P1}; P3 = {_P3};",
            "0xF055",
        ),
    ],
)
def test_the_predicate_writes_give_the_packed_value_their_prose_gives(
    shared_tree: Any, name: str, call: str, setup: str, expected: str
) -> None:
    tree = shared_tree([name])
    scenario = _predicate_scenario(f"P3 = {_predicate('0xFFFFFF')}; {setup}", call, "sail_zero_extend(P3[31 .. 0], 64)")
    assert tree.evaluate(scenario, "scenario()") == f"(SINGLE_STEP, 0x000000000000{expected[2:]})"


# For the size L at VLEN 128: elements 0 through 3 at bits 0, 4, 8 and 12.
_A, _B = _predicate("0x1101"), _predicate("0x0010")


@pytest.mark.parametrize(
    ("name", "call", "setup", "expected"),
    [
        # The W destination of PPACK*.L has 8 elements; the 4 source elements 1, 0, 1, 1 go to its lower or upper half.
        ("ppacklo", "PPACKLO(32, PREDICATE(ref P1), PREDICATE(ref P3))", f"P1 = {_A};", "0x0051"),
        ("ppackhi", "PPACKHI(32, PREDICATE(ref P1), PREDICATE(ref P3))", f"P1 = {_A};", "0x5100"),
        # The W source elements 1, 1, 0, 1, 0, 0, 1, 1: the L destination takes the lower or upper four.
        ("punpklo", "PUNPKLO(16, PREDICATE(ref P1), PREDICATE(ref P3))", f"P1 = {_predicate('0x5045')};", "0x1011"),
        ("punpkhi", "PUNPKHI(16, PREDICATE(ref P1), PREDICATE(ref P3))", f"P1 = {_predicate('0x5045')};", "0x1100"),
        # Indices 2, 0, 7, 3 of the old elements 1, 0, 1, 0; index 7 is outside the element range and gives 0.
        (
            "pperm",
            "PPERM(32, VECTOR(ref V2), PREDICATE(ref P3))",
            f"P3 = {_predicate('0x0101')}; V2 = {_vector('0x00000003_00000007_00000000_00000002')};",
            "0x0011",
        ),
        # The sequence 1, 0, 0, 1 (old destination), 0, 1, 1, 0 (source) from position 3, then from position 6.
        (
            "pslice",
            "PSLICE(32, PREDICATE(ref P1), Immediate(0x0000000000000003), PREDICATE(ref P3))",
            f"P3 = {_predicate('0x1001')}; P1 = {_predicate('0x0110')};",
            "0x1101",
        ),
        (
            "pslice",
            "PSLICE(32, PREDICATE(ref P1), Immediate(0x0000000000000006), PREDICATE(ref P3))",
            f"P3 = {_predicate('0x1001')}; P1 = {_predicate('0x0110')};",
            "0x0001",
        ),
        # The old elements 1, 0, 1, 1 move down or up by one; a count of 4 clears every element.
        ("pslidedn", "PSLIDEDN(32, Immediate(0x0000000000000001), PREDICATE(ref P3))", f"P3 = {_A};", "0x0110"),
        ("pslidedn", "PSLIDEDN(32, Immediate(0x0000000000000004), PREDICATE(ref P3))", f"P3 = {_A};", "0x0000"),
        ("pslideup", "PSLIDEUP(32, Immediate(0x0000000000000001), PREDICATE(ref P3))", f"P3 = {_A};", "0x1010"),
        # lhs 1, 0, 1, 1 and rhs 0, 1, 0, 0.
        ("pziplo", "PZIPLO(32, PREDICATE(ref P1), PREDICATE(ref P2), PREDICATE(ref P3))", "", "0x1001"),
        ("pziphi", "PZIPHI(32, PREDICATE(ref P1), PREDICATE(ref P2), PREDICATE(ref P3))", "", "0x0101"),
        ("puziplo", "PUZIPLO(32, PREDICATE(ref P1), PREDICATE(ref P2), PREDICATE(ref P3))", "", "0x0011"),
        ("puziphi", "PUZIPHI(32, PREDICATE(ref P1), PREDICATE(ref P2), PREDICATE(ref P3))", "", "0x0110"),
        ("ptrnlo", "PTRNLO(32, PREDICATE(ref P1), PREDICATE(ref P2), PREDICATE(ref P3))", "", "0x0101"),
        ("ptrnhi", "PTRNHI(32, PREDICATE(ref P1), PREDICATE(ref P2), PREDICATE(ref P3))", "", "0x0110"),
    ],
)
def test_the_predicate_permutations_move_the_elements_their_prose_gives(
    shared_tree: Any, name: str, call: str, setup: str, expected: str
) -> None:
    tree = shared_tree([name])
    scenario = _predicate_scenario(
        f"P3 = {_predicate('0xFFFFFF')}; P1 = {_A}; P2 = {_B}; {setup}", call, "sail_zero_extend(P3[31 .. 0], 64)"
    )
    assert tree.evaluate(scenario, "scenario()") == f"(SINGLE_STEP, 0x000000000000{expected[2:]})"


def test_a_predicate_zip_with_one_element_raises_and_writes_nothing(shared_tree: Any) -> None:
    # VLEN 64 with the size Q has one element.
    tree = shared_tree(["pziplo"])
    scenario = _predicate_scenario(
        f"VSTATUS = Mk_VSTATUS_value(0x0000); P3 = {_predicate('0xFF')};",
        "PZIPLO(64, PREDICATE(ref P1), PREDICATE(ref P2), PREDICATE(ref P3))",
        "sail_zero_extend(P3[31 .. 0], 64)",
    )
    assert tree.evaluate(scenario, "scenario()") == "(RESERVED_INSTRUCTION_ENCODING, 0x00000000000000FF)"


def _element_scenario(setup: str, call: str) -> str:
    """A scenario at VLEN 128 that makes setup, executes call and gives the event or SINGLE_STEP and the low 128 bits
    of V1.
    """
    return f"""
        val scenario : unit -> (event, bits(128))
        function scenario() = {{
          {VLEN_128}
          {setup}
          let raised : event = try {{ {call}; SINGLE_STEP }} catch {{ Event(found, _) => found }};
          (raised, V1[127 .. 0])
        }}
    """


# For the size L, the governing bits 0, 4 and 12 make elements 0, 1 and 3 active; element 2 keeps 0x12345678.
_ACTIVE = _predicate("0x1011")
# Elements 3 through 0 of the old destination and of the source.
_DST = _vector("0x80000000_12345678_FFFFFFFE_00000005")
_SRC = _vector("0x80000001_11111111_00000002_00000003")


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("vor", "0x80000001_12345678_FFFFFFFE_00000007"),
        ("vxor", "0x00000001_12345678_FFFFFFFC_00000006"),
        # The high half: -2 * 2 = -4, and -2^31 * (2^31 + 1) is 0xBFFFFFFF_80000000 when the source is unsigned.
        ("vmulhs", "0x3FFFFFFF_12345678_FFFFFFFF_00000000"),
        ("vmulhu", "0x40000000_12345678_00000001_00000000"),
        ("vmulhsu", "0xBFFFFFFF_12345678_FFFFFFFF_00000000"),
        # 0xFFFFFFFE is -2 signed and the greatest value unsigned.
        ("vmaxs", "0x80000001_12345678_00000002_00000005"),
        ("vmaxu", "0x80000001_12345678_FFFFFFFE_00000005"),
        ("vmins", "0x80000000_12345678_FFFFFFFE_00000003"),
        ("vminu", "0x80000000_12345678_00000002_00000003"),
        # Modulo 2^32: 0x80000000 + 0x80000001 is 1 and 0xFFFFFFFE + 2 is 0.
        ("vadd", "0x00000001_12345678_00000000_00000008"),
        ("vsub", "0xFFFFFFFF_12345678_FFFFFFFC_00000002"),
        # The low 32 bits of each product.
        ("vmul", "0x80000000_12345678_FFFFFFFC_0000000F"),
    ],
)
def test_the_binary_element_operations_combine_the_active_elements(shared_tree: Any, name: str, expected: str) -> None:
    tree = shared_tree([name])
    scenario = _element_scenario(
        f"P0 = {_ACTIVE}; V1 = {_DST}; V2 = {_SRC};",
        f"{name.upper()}(32, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1))",
    )
    assert tree.evaluate(scenario, "scenario()") == f"(SINGLE_STEP, {expected.replace('_', '')})"


@pytest.mark.parametrize(
    ("name", "count", "expected"),
    [
        # The counts 3, 0x22 and 0x41: the low six bits modulo 32 give 3, 2 and 1.
        ("vshl", "VECTOR(ref V2)", "0x00000000_12345678_FFFFFFF8_00000028"),
        ("vshr", "VECTOR(ref V2)", "0x40000000_12345678_3FFFFFFF_00000000"),
        ("vsar", "VECTOR(ref V2)", "0xC0000000_12345678_FFFFFFFF_00000000"),
        ("vrol", "VECTOR(ref V2)", "0x00000001_12345678_FFFFFFFB_00000028"),
        ("vror", "VECTOR(ref V2)", "0x40000000_12345678_BFFFFFFF_A0000000"),
        # An immediate count applies to every active element.
        ("vshl", "Immediate(sail_zero_extend(0x04, sizeof(VECTOR_width)))", "0x00000000_12345678_FFFFFFE0_00000050"),
    ],
)
def test_the_shifts_take_each_count_modulo_the_element_width(
    shared_tree: Any, name: str, count: str, expected: str
) -> None:
    tree = shared_tree([name])
    counts = _vector("0x00000041_11111111_00000022_00000003")
    scenario = _element_scenario(
        f"P0 = {_ACTIVE}; V1 = {_DST}; V2 = {counts};",
        f"{name.upper()}(32, PREDICATE(ref P0), {count}, VECTOR(ref V1))",
    )
    assert tree.evaluate(scenario, "scenario()") == f"(SINGLE_STEP, {expected.replace('_', '')})"


@pytest.mark.parametrize(
    ("name", "old", "expected"),
    [
        ("vnot", _DST, "0x7FFFFFFF_12345678_00000001_FFFFFFFA"),
        ("vcls", _DST, "0x00000001_12345678_0000001F_00000000"),
        ("vclz", _DST, "0x00000000_12345678_00000000_0000001D"),
        # An element with every bit zero counts the element width.
        ("vclz", _vector("0x80000000_12345678_FFFFFFFE_00000000"), "0x00000000_12345678_00000000_00000020"),
        ("vcts", _DST, "0x00000000_12345678_00000000_00000001"),
        ("vctz", _DST, "0x0000001F_12345678_00000001_00000000"),
        ("vpopcnt", _DST, "0x00000001_12345678_0000001F_00000002"),
        ("vrevbyte", _DST, "0x00000080_12345678_FEFFFFFF_05000000"),
        # The negation and the absolute value of -2^31 are -2^31.
        ("vneg", _DST, "0x80000000_12345678_00000002_FFFFFFFB"),
        ("vabs", _DST, "0x80000000_12345678_00000002_00000005"),
    ],
)
def test_the_unary_element_operations_replace_the_active_elements(
    shared_tree: Any, name: str, old: str, expected: str
) -> None:
    tree = shared_tree([name])
    scenario = _element_scenario(
        f"P0 = {_ACTIVE}; V1 = {old};", f"{name.upper()}_IN_PLACE(32, PREDICATE(ref P0), VECTOR(ref V1))"
    )
    assert tree.evaluate(scenario, "scenario()") == f"(SINGLE_STEP, {expected.replace('_', '')})"


def test_a_unary_operation_with_a_memory_source_writes_the_register(shared_tree: Any) -> None:
    # VNOT.L with the source at 0xFFFFF0: elements 0, 1 and 3 of V1 take the complemented memory elements.
    tree = shared_tree(["vnot"])
    scenario = PAGED + _element_scenario(
        "paged(0x000000000080000D);"
        " let _ = emulator_write(64, 0x0000000000FFFFF0, 8, 0xFFFFFFFE00000005);"
        " let _ = emulator_write(64, 0x0000000000FFFFF8, 8, 0x8000000012345678);"
        f" P0 = {_ACTIVE}; V1 = {_SRC};"
        " let memory : address = implicit_location(ref DS, 0x0000000000FFFFF0);",
        "VNOT(32, PREDICATE(ref P0), Memory(memory), VECTOR(ref V1))",
    )
    assert tree.evaluate(scenario, "scenario()") == "(SINGLE_STEP, 0x7FFFFFFF1111111100000001FFFFFFFA)"


def test_a_memory_destination_rewrites_only_the_active_elements(shared_tree: Any) -> None:
    # VXOR.L to memory: elements 0, 1 and 3 are read, combined with the source and written back; element 2 keeps its
    # bytes.
    tree = shared_tree(["vxor"])
    scenario = (
        PAGED
        + f"""
        val scenario : unit -> (event, bits(64), bits(64))
        function scenario() = {{
          paged(0x000000000080000D);
          {VLEN_128}
          let _ = emulator_write(64, 0x0000000000FFFFF0, 8, 0xFFFFFFFE00000005);
          let _ = emulator_write(64, 0x0000000000FFFFF8, 8, 0x8000000012345678);
          P0 = {_ACTIVE};
          V2 = {_SRC};
          let memory : address = implicit_location(ref DS, 0x0000000000FFFFF0);
          let raised : event = try {{
            VXOR(32, PREDICATE(ref P0), VECTOR(ref V2), Memory(memory));
            SINGLE_STEP
          }} catch {{ Event(found, _) => found }};
          (raised, emulator_read(64, 0x0000000000FFFFF0, 8), emulator_read(64, 0x0000000000FFFFF8, 8))
        }}
    """
    )
    expected = "(SINGLE_STEP, 0xFFFFFFFC00000006, 0x0000000112345678)"
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("vneg", "0x7FFFFFFF_11111111_00000002_FFFFFFFB"),
        ("vabs", "0x7FFFFFFF_11111111_00000002_00000005"),
    ],
)
def test_vneg_and_vabs_with_a_source_replace_the_active_destination_elements(
    shared_tree: Any, name: str, expected: str
) -> None:
    tree = shared_tree([name])
    source = _vector("0x80000001_99999999_FFFFFFFE_00000005")
    scenario = _element_scenario(
        f"P0 = {_ACTIVE}; V1 = {_SRC}; V2 = {source};",
        f"{name.upper()}(32, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1))",
    )
    assert tree.evaluate(scenario, "scenario()") == f"(SINGLE_STEP, {expected.replace('_', '')})"


@pytest.mark.parametrize(
    ("name", "size", "predicate", "old", "source", "expected"),
    [
        # VADD.L with elements 0 and 2 active.
        (
            "vadd",
            32,
            "0x0101",
            "0x22222222_7FFFFFFF_11111111_FFFFFFFF",
            "0x00000001_00000001_00000001_00000001",
            "0x22222222_80000000_11111111_00000000",
        ),
        # VSUB.W and VMUL.W with elements 0 through 3 active.
        ("vsub", 16, "0x0055", "0x1234_8000_0000_0005", "0x1234_0001_0001_0003", "0x0000_7FFF_FFFF_0002"),
        ("vmul", 16, "0x0055", "0x0003_7FFF_0100_FFFF", "0x0005_0002_0100_0003", "0x000F_FFFE_0000_FFFD"),
        # VNEG.L and VABS.L with elements 0 and 2 active.
        (
            "vneg",
            32,
            "0x0101",
            "0x12345678_12345678_12345678_12345678",
            "0x22222222_80000000_11111111_00000001",
            "0x12345678_80000000_12345678_FFFFFFFF",
        ),
        (
            "vabs",
            32,
            "0x0101",
            "0x12345678_12345678_12345678_12345678",
            "0x22222222_80000000_11111111_FFFFFFFE",
            "0x12345678_80000000_12345678_00000002",
        ),
    ],
)
def test_the_integer_element_operations_give_the_results_of_their_prose_examples(
    shared_tree: Any, name: str, size: int, predicate: str, old: str, source: str, expected: str
) -> None:
    tree = shared_tree([name])
    scenario = _element_scenario(
        f"P0 = {_predicate(predicate)}; V1 = {_vector(old)}; V2 = {_vector(source)};",
        f"{name.upper()}({size}, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1))",
    )
    assert tree.evaluate(scenario, "scenario()") == f"(SINGLE_STEP, 0x{int(expected, 16):032X})"


def _comparison_scenario(setup: str, call: str) -> str:
    """A scenario at VLEN 128 that makes setup with every bit of P3 set, executes call and gives the event or
    SINGLE_STEP and the low 32 bits of P3, zero-extended.
    """
    return f"""
        val scenario : unit -> (event, bits(64))
        function scenario() = {{
          {VLEN_128}
          P3 = {_predicate("0xFFFFFF")};
          {setup}
          let raised : event = try {{ {call}; SINGLE_STEP }} catch {{ Event(found, _) => found }};
          (raised, sail_zero_extend(P3[31 .. 0], 64))
        }}
    """


# For the size L, elements 0, 1 and 2 are active and element 3 is inactive. lhs - rhs: 1 - 2, 0x80000000 - 1 (less
# signed, greater unsigned) and 5 - 5.
_LHS = _vector("0x00000000_00000005_80000000_00000001")
_RHS = _vector("0x00000000_00000005_00000001_00000002")


@pytest.mark.parametrize(
    ("cc", "expected"),
    [
        ("LT", "0x0011"),
        ("ULT", "0x0001"),
        ("EQ", "0x0100"),
        ("NE", "0x0011"),
        ("GE", "0x0100"),
        ("UGE", "0x0110"),
        ("GT", "0x0000"),
        ("UGT", "0x0010"),
        ("LE", "0x0111"),
        ("ULE", "0x0101"),
    ],
)
def test_vcmpcc_sets_the_active_elements_whose_condition_holds_and_clears_every_other_bit(
    shared_tree: Any, cc: str, expected: str
) -> None:
    tree = shared_tree(["vcmpcc"])
    scenario = _comparison_scenario(
        f"P0 = {_predicate('0x0111')}; V1 = {_LHS}; V2 = {_RHS};",
        f"VCMPcc(32, CONDITION_CODE_{cc}, PREDICATE(ref P0), VECTOR(ref V1), VECTOR(ref V2), PREDICATE(ref P3))",
    )
    assert tree.evaluate(scenario, "scenario()") == f"(SINGLE_STEP, 0x{int(expected, 16):016X})"


def test_vcmpcc_reads_the_active_rhs_elements_from_memory(shared_tree: Any) -> None:
    # The rhs at 0xFFFFF0 holds the elements of _RHS; element 3, at 0xFFFFFC, is inactive.
    tree = shared_tree(["vcmpcc"])
    scenario = PAGED + _comparison_scenario(
        "paged(0x000000000080000D);"
        " let _ = emulator_write(64, 0x0000000000FFFFF0, 8, 0x0000000100000002);"
        " let _ = emulator_write(64, 0x0000000000FFFFF8, 8, 0x0000000000000005);"
        f" P0 = {_predicate('0x0111')}; V1 = {_LHS};"
        " let memory : address = implicit_location(ref DS, 0x0000000000FFFFF0);",
        "VCMPcc(32, CONDITION_CODE_LT, PREDICATE(ref P0), VECTOR(ref V1), Memory(memory), PREDICATE(ref P3))",
    )
    assert tree.evaluate(scenario, "scenario()") == "(SINGLE_STEP, 0x0000000000000011)"


def test_vadd_to_memory_rewrites_the_active_elements_and_leaves_the_vector_state_unmodified(shared_tree: Any) -> None:
    tree = shared_tree(["vadd"])
    scenario = (
        PAGED
        + f"""
        val scenario : unit -> (event, bits(64), bits(64), bits(1))
        function scenario() = {{
          paged(0x000000000080000D);
          {VLEN_128}
          let _ = emulator_write(64, 0x0000000000FFFFF0, 8, 0xFFFFFFFE00000005);
          let _ = emulator_write(64, 0x0000000000FFFFF8, 8, 0x8000000012345678);
          P0 = {_ACTIVE};
          V2 = {_SRC};
          let memory : address = implicit_location(ref DS, 0x0000000000FFFFF0);
          let raised : event = try {{
            VADD(32, PREDICATE(ref P0), VECTOR(ref V2), Memory(memory));
            SINGLE_STEP
          }} catch {{ Event(found, _) => found }};
          (raised, emulator_read(64, 0x0000000000FFFFF0, 8), emulator_read(64, 0x0000000000FFFFF8, 8),
           VECTOR_STATE_MODIFIED)
        }}
    """
    )
    expected = "(SINGLE_STEP, 0x0000000000000008, 0x0000000112345678, 0b0)"
    assert tree.evaluate(scenario, "scenario()") == expected


def test_vclr_clears_the_destination(shared_tree: Any) -> None:
    tree = shared_tree(["vclr"])
    scenario = _element_scenario(f"V1 = {_vector('0xFFFFFFFF_FFFFFFFF_FFFFFFFF_FFFFFFFF')};", "VCLR(VECTOR(ref V1))")
    assert tree.evaluate(scenario, "scenario()") == "(SINGLE_STEP, 0x" + "0" * 32 + ")"


def _general_scenario(setup: str, call: str, register: str) -> str:
    """A scenario at VLEN 128 that makes setup, executes call and gives the event or SINGLE_STEP and register."""
    return f"""
        val scenario : unit -> (event, bits(64))
        function scenario() = {{
          {VLEN_128}
          {setup}
          let raised : event = try {{ {call}; SINGLE_STEP }} catch {{ Event(found, _) => found }};
          (raised, {register})
        }}
    """


@pytest.mark.parametrize(
    ("name", "predicate", "expected"),
    [
        # The active elements 5, 0xFFFFFFFE (-2 signed) and 0x80000000; 0x12345678 is inactive.
        ("vredmins", "0x1011", "0x0000000080000000"),
        ("vredminu", "0x1011", "0x0000000000000005"),
        ("vredmaxs", "0x1011", "0x0000000000000005"),
        ("vredmaxu", "0x1011", "0x00000000FFFFFFFE"),
        ("vredand", "0x1011", "0x0000000000000000"),
        ("vredor", "0x1011", "0x00000000FFFFFFFF"),
        ("vredxor", "0x1011", "0x000000007FFFFFFB"),
        # No active element gives the value that the prose of each reduction gives.
        ("vredmins", "0x0000", "0x000000007FFFFFFF"),
        ("vredminu", "0x0000", "0x00000000FFFFFFFF"),
        ("vredmaxs", "0x0000", "0x0000000080000000"),
        ("vredmaxu", "0x0000", "0x0000000000000000"),
        ("vredand", "0x0000", "0x00000000FFFFFFFF"),
        ("vredor", "0x0000", "0x0000000000000000"),
        ("vredxor", "0x0000", "0x0000000000000000"),
    ],
)
def test_the_reductions_combine_the_active_elements(shared_tree: Any, name: str, predicate: str, expected: str) -> None:
    tree = shared_tree([name])
    scenario = _general_scenario(
        f"R1 = 0xFFFFFFFFFFFFFFFF; P0 = {_predicate(predicate)}; V2 = {_DST};",
        f"{name.upper()}(32, PREDICATE(ref P0), VECTOR(ref V2), GENERAL(ref R1))",
        "R1",
    )
    assert tree.evaluate(scenario, "scenario()") == f"(SINGLE_STEP, {expected})"


@pytest.mark.parametrize(
    ("name", "call", "source", "expected"),
    [
        # The old destination 5, 0xFFFFFFFE, 0x12345678, 0x80000000 and the source 3, 2, 0x11111111, 0x80000001 by
        # element; element 2 is inactive and keeps 0x12345678.
        ("vziphi", "VZIPHI(32, {p}, VECTOR(ref V2), VECTOR(ref V1))", _SRC, "0x80000001_12345678_11111111_12345678"),
        ("vuziplo", "VUZIPLO(32, {p}, VECTOR(ref V2), VECTOR(ref V1))", _SRC, "0x11111111_12345678_12345678_00000005"),
        ("vuziphi", "VUZIPHI(32, {p}, VECTOR(ref V2), VECTOR(ref V1))", _SRC, "0x80000001_12345678_80000000_FFFFFFFE"),
        ("vtrnlo", "VTRNLO(32, {p}, VECTOR(ref V2), VECTOR(ref V1))", _SRC, "0x11111111_12345678_00000003_00000005"),
        ("vtrnhi", "VTRNHI(32, {p}, VECTOR(ref V2), VECTOR(ref V1))", _SRC, "0x80000001_12345678_00000002_FFFFFFFE"),
        # The indices 3, 9, 1 and 0; 9 is outside the element range and gives zero.
        (
            "vperm",
            "VPERM(32, {p}, VECTOR(ref V2), VECTOR(ref V1))",
            _vector("0x00000000_00000001_00000009_00000003"),
            "0x00000005_12345678_00000000_80000000",
        ),
        # The sequence of the old destination, then the source, from position 2, then from position 7.
        (
            "vslice",
            "VSLICE(32, {p}, VECTOR(ref V2), Immediate(0x0000000000000002), VECTOR(ref V1))",
            _SRC,
            "0x00000002_12345678_80000000_12345678",
        ),
        (
            "vslice",
            "VSLICE(32, {p}, VECTOR(ref V2), Immediate(0x0000000000000007), VECTOR(ref V1))",
            _SRC,
            "0x00000000_12345678_00000000_80000001",
        ),
        (
            "vslideup",
            "VSLIDEUP(32, {p}, Immediate(0x0000000000000001), VECTOR(ref V1))",
            _SRC,
            "0x12345678_12345678_00000005_00000000",
        ),
        (
            "vslidedn",
            "VSLIDEDN(32, {p}, Immediate(0x0000000000000001), VECTOR(ref V1))",
            _SRC,
            "0x00000000_12345678_12345678_FFFFFFFE",
        ),
    ],
)
def test_the_permutations_move_the_elements_their_prose_gives(
    shared_tree: Any, name: str, call: str, source: str, expected: str
) -> None:
    tree = shared_tree([name])
    scenario = _element_scenario(f"P0 = {_ACTIVE}; V1 = {_DST}; V2 = {source};", call.format(p="PREDICATE(ref P0)"))
    assert tree.evaluate(scenario, "scenario()") == f"(SINGLE_STEP, {expected.replace('_', '')})"


@pytest.mark.parametrize(
    ("name", "size", "predicate", "source", "old", "expected"),
    [
        # B into W containers: container 1 is inactive; the low bytes CC, AA, 00, 7F, FF, 01 and 80 extend.
        (
            "vextzw",
            8,
            "0x5551",
            "0x1180220133FF447F550066AA778188CC",
            "0x" + "E" * 32,
            "0x00800001_00FF007F_000000AA_EEEE00CC",
        ),
        (
            "vextsw",
            8,
            "0x5551",
            "0x1180220133FF447F550066AA778188CC",
            "0x" + "E" * 32,
            "0xFF800001_FFFF007F_0000FFAA_EEEEFFCC",
        ),
        # W into Q containers: 0x8001 sign-extends, 0x7FFF does not change.
        (
            "vextsq",
            16,
            "0x0101",
            "0x4444555566667FFF_1111222233338001",
            "0x" + "E" * 32,
            "0x0000000000007FFF_FFFFFFFFFFFF8001",
        ),
        # The low byte of each active L container replaces the low byte of the old destination container.
        (
            "vtruncb",
            32,
            "0x1011",
            "0x80000001_11111111_00000002_00000003",
            "0x80000000_12345678_FFFFFFFE_00000005",
            "0x80000001_12345678_FFFFFF02_00000003",
        ),
        # The low W field of each Q container; the bytes above it keep their old values.
        (
            "vtruncw",
            64,
            "0x0101",
            "0x1111222233334444_5555666677778888",
            "0x" + "E" * 32,
            "0xEEEEEEEEEEEE4444_EEEEEEEEEEEE8888",
        ),
    ],
)
def test_the_width_changes_use_the_containers_of_the_larger_size(
    shared_tree: Any, name: str, size: int, predicate: str, source: str, old: str, expected: str
) -> None:
    tree = shared_tree([name])
    scenario = _element_scenario(
        f"P0 = {_predicate(predicate)}; V1 = {_vector(old)}; V2 = {_vector(source)};",
        f"{name.upper()}({size}, PREDICATE(ref P0), VECTOR(ref V2), VECTOR(ref V1))",
    )
    assert tree.evaluate(scenario, "scenario()") == f"(SINGLE_STEP, {expected.replace('_', '')})"


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        # The ANDs of the active elements: 5 & 2 = 0, 0xFFFFFFFE & 2 = 2, 0x80000000 & 0x7FFFFFFF = 0.
        ("vtestz", "0x1001"),
        ("vtestnz", "0x0010"),
    ],
)
def test_the_element_tests_set_the_positions_of_the_active_elements(shared_tree: Any, name: str, expected: str) -> None:
    tree = shared_tree([name])
    scenario = _predicate_scenario(
        f"P0 = {_ACTIVE}; P3 = {_predicate('0xFFFFFF')}; V1 = {_DST};"
        f" V2 = {_vector('0x7FFFFFFF_11111111_00000002_00000002')};",
        f"{name.upper()}(32, PREDICATE(ref P0), VECTOR(ref V1), VECTOR(ref V2), PREDICATE(ref P3))",
        "sail_zero_extend(P3[31 .. 0], 64)",
    )
    assert tree.evaluate(scenario, "scenario()") == f"(SINGLE_STEP, 0x000000000000{expected[2:]})"


@pytest.mark.parametrize(
    ("name", "call", "expected"),
    [
        # The low L field of R1 in every element.
        ("vdup", "VDUP(32, GENERAL(ref R1), VECTOR(ref V1))", "0x89ABCDEF89ABCDEF89ABCDEF89ABCDEF"),
        ("vdup", "VDUP(8, Immediate(0xAB), VECTOR(ref V1))", "0x" + "AB" * 16),
        ("vindex", "VINDEX(16, VECTOR(ref V1))", "0x00070006000500040003000200010000"),
    ],
)
def test_the_whole_vector_writes_replace_every_element(shared_tree: Any, name: str, call: str, expected: str) -> None:
    tree = shared_tree([name])
    scenario = _element_scenario(f"R1 = 0x1234567889ABCDEF; V1 = {_vector('0x' + 'F' * 32)};", call)
    assert tree.evaluate(scenario, "scenario()") == f"(SINGLE_STEP, {expected})"


@pytest.mark.parametrize(
    ("name", "call", "expected"),
    [
        # VLEN 128 holds 16 B elements and 2 Q elements.
        ("vecnt", "VECNT(8, GENERAL(ref R1))", "0x0000000000000010"),
        ("vecnt", "VECNT(64, GENERAL(ref R1))", "0x0000000000000002"),
        # 100 + (-3) * 8 W elements.
        ("vecadd", "VECADD(16, Immediate(0xFFFFFFFFFFFFFFFD), GENERAL(ref R1))", "0x000000000000004C"),
    ],
)
def test_the_element_counts_follow_vlen(shared_tree: Any, name: str, call: str, expected: str) -> None:
    tree = shared_tree([name])
    assert tree.evaluate(_general_scenario("R1 = 0x0000000000000064;", call, "R1"), "scenario()") == (
        f"(SINGLE_STEP, {expected})"
    )


@pytest.mark.parametrize(
    ("index", "expected"),
    [
        ("0x0000000000000003", "(SINGLE_STEP, 0x0000000080000001)"),
        # An index not less than the element count raises the event and writes nothing.
        ("0x0000000000000004", "(VECTOR_ELEMENT_INDEX_OUT_OF_RANGE, 0x7777777777777777)"),
    ],
)
def test_vextract_zero_extends_the_element_at_the_index(shared_tree: Any, index: str, expected: str) -> None:
    tree = shared_tree(["vextract"])
    scenario = _general_scenario(
        f"R1 = {index}; R2 = 0x7777777777777777; V2 = {_SRC};",
        "VEXTRACT(32, VECTOR(ref V2), GENERAL(ref R1), GENERAL(ref R2))",
        "R2",
    )
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("index", "expected"),
    [
        # W element 5 of the old destination takes the low W field 0xBEEF of R1.
        ("0x0000000000000005", "(SINGLE_STEP, 0x80000000BEEF5678FFFFFFFE00000005)"),
        # An index not less than the element count raises the event and writes nothing.
        ("0x0000000000000008", "(VECTOR_ELEMENT_INDEX_OUT_OF_RANGE, 0x8000000012345678FFFFFFFE00000005)"),
    ],
)
def test_vinsert_replaces_only_the_element_at_the_index(shared_tree: Any, index: str, expected: str) -> None:
    tree = shared_tree(["vinsert"])
    scenario = _element_scenario(
        f"R1 = 0x000000000000BEEF; R3 = {index}; V1 = {_DST};",
        "VINSERT(16, GENERAL(ref R1), GENERAL(ref R3), VECTOR(ref V1))",
    )
    assert tree.evaluate(scenario, "scenario()") == expected


def test_vmovz_zeroes_the_inactive_elements(shared_tree: Any) -> None:
    # Memory elements 5, 0xFFFFFFFE, 0x12345678 and 0x80000000; element 2 is inactive and becomes zero.
    tree = shared_tree(["vmovz"])
    scenario = PAGED + _element_scenario(
        "paged(0x000000000080000D);"
        " let _ = emulator_write(64, 0x0000000000FFFFF0, 8, 0xFFFFFFFE00000005);"
        " let _ = emulator_write(64, 0x0000000000FFFFF8, 8, 0x8000000012345678);"
        f" P0 = {_ACTIVE}; V1 = {_SRC};"
        " let memory : address = implicit_location(ref DS, 0x0000000000FFFFF0);",
        "VMOVZ(32, PREDICATE(ref P0), Memory(memory), VECTOR(ref V1))",
    )
    assert tree.evaluate(scenario, "scenario()") == "(SINGLE_STEP, 0x8000000000000000FFFFFFFE00000005)"


def _pmov(clause: str, setup: str, result: str) -> str:
    """A scenario that executes PMOV form clause with the postincrement EA [R3]+ at 0xFFFFF0 and P1, at VLEN 128, and
    gives the event or SINGLE_STEP, result and R3.
    """
    return (
        PAGED
        + f"""
        val scenario : unit -> (event, bits(64), bits(64))
        function scenario() = {{
          paged(0x000000000080000D);
          {VLEN_128}
          R3 = 0x0000000000FFFFF0;
          let _ = emulator_write(64, 0x0000000000FFFFF0, 8, 0xAAAAAAAAAAAA1234);
          {setup}
          let ea = EA_decode(0b0110100, 0x009C, sail_zeros(64));
          let raised : event = try {{
            execute({clause}(struct {{src = {"ea" if clause.endswith("0") else "ref P1"},
              dst = {"ref P1" if clause.endswith("0") else "ea"}}}));
            SINGLE_STEP
          }} catch {{ Event(found, _) => found }};
          (raised, {result}, R3)
        }}
    """
    )


def test_pmov_loads_vlen_over_64_bytes_and_advances_the_base_by_them(shared_tree: Any) -> None:
    # PMOV: at VLEN 128 the predicate is 16 bits, 2 bytes of memory. The bits at VLEN/8 and above become 0, and the
    # postincrement adds the transfer size, 2, to R3.
    tree = shared_tree(["pmov"])
    scenario = _pmov("PMOV_FORM0", f"P1 = {_predicate('0xFFFFFFFF')};", "P1[63 .. 0]")
    assert tree.evaluate(scenario, "scenario()") == "(SINGLE_STEP, 0x0000000000001234, 0x0000000000FFFFF2)"


def test_pmov_stores_the_low_vlen_over_8_bits_of_the_predicate(shared_tree: Any) -> None:
    tree = shared_tree(["pmov"])
    scenario = _pmov("PMOV_FORM1", f"P1 = {_predicate('0xFFFF5678')};", "emulator_read(64, 0x0000000000FFFFF0, 8)")
    assert tree.evaluate(scenario, "scenario()") == "(SINGLE_STEP, 0xAAAAAAAAAAAA5678, 0x0000000000FFFFF2)"


def _vector_record(setup: str, between: str) -> str:
    """A scenario at VLEN 128 that makes setup, executes VSAVE [R1] with R1 0x2000, makes between and executes
    VRESTORE [R1]. It gives the low 128 bits of V3, the low 16 bits of P2, VSTATUS and VECTOR_STATE_MODIFIED.
    """
    return f"""
        val scenario : unit -> (bits(128), bits(16), bits(16), bits(1))
        function scenario() = {{
          {VLEN_128}
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          platform_device_base = sail_zeros(64);
          platform_device_limit = sail_zeros(64);
          DS = Mk_SEGMENT_value(0x0000000000003FFE);
          R1 = 0x0000000000002000;
          {setup}
          VSAVE(GENERAL(ref R1));
          {between}
          VRESTORE(GENERAL(ref R1));
          (V3[127 .. 0], P2[15 .. 0], VSTATUS.bits, VECTOR_STATE_MODIFIED)
        }}
    """


def test_vrestore_of_a_modified_save_gives_back_the_vector_state(shared_tree: Any) -> None:
    # Vector User-State Record: VSAVE of modified state saves V3 and P2 in slots of the MAX_VLEN 128 layout, and
    # VRESTORE reads them back and leaves the vector state modified.
    tree = shared_tree(["vsave", "vrestore"])
    setup = (
        f"V3 = {_vector('0x0123456789ABCDEF_FEDCBA9876543210')}; P2 = {_predicate('0xA55A')};"
        " VECTOR_STATE_MODIFIED = 0b1;"
    )
    between = f"V3 = {_vector('0x0')}; P2 = {_predicate('0x0')}; VECTOR_STATE_MODIFIED = 0b0;"
    assert tree.evaluate(_vector_record(setup, between), "scenario()") == (
        "(0x0123456789ABCDEFFEDCBA9876543210, 0xA55A, 0x0001, 0b1)"
    )


def test_vrestore_of_a_clean_save_installs_the_initial_vector_state(shared_tree: Any) -> None:
    # Presence Bitmap: VSAVE of initial state writes clear V and P bits; VRESTORE installs 0 in V0-V31 and P0-P15 and
    # restores VSTATUS from its slot, and the vector state is not modified after it.
    tree = shared_tree(["vsave", "vrestore"])
    between = f"V3 = {_vector('0x1')}; P2 = {_predicate('0x1')}; VECTOR_STATE_MODIFIED = 0b1;"
    assert tree.evaluate(_vector_record("", between), "scenario()") == (
        "(0x00000000000000000000000000000000, 0x0000, 0x0001, 0b0)"
    )


def test_vrestore_checks_the_reserved_bits_of_vstatus(shared_tree: Any) -> None:
    # State Records, Record Access: a restore checks that each bit of the record that holds no register value is 0.
    # VSTATUS bits 15..3 are reserved, so a record whose VSTATUS has bit 3 set raises RESERVED_CONTROL_BITS and
    # changes no state. VSTATUS is bits 31..16 of the STATUS slot at offset 8, so its low byte is at 0x200A.
    tree = shared_tree(["vsave", "vrestore"])
    scenario = f"""
        val scenario : unit -> (event, bits(16))
        function scenario() = {{
          {VLEN_128}
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          platform_device_base = sail_zeros(64);
          platform_device_limit = sail_zeros(64);
          DS = Mk_SEGMENT_value(0x0000000000003FFE);
          R1 = 0x0000000000002000;
          VSAVE(GENERAL(ref R1));
          let _ = emulator_write(64, 0x000000000000200A, 1, 0x09);
          let raised : event = try {{ VRESTORE(GENERAL(ref R1)); SINGLE_STEP }} catch {{ Event(e, _) => e }};
          (raised, VSTATUS.bits)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == "(RESERVED_CONTROL_BITS, 0x0001)"


# The PAGED leaf of 0x800000 with the AM MMIO_RW (0b111) and U: an access through it is an MMIO access.
_MMIO_LEAF = "0x000000000080001D"


@pytest.mark.parametrize(
    ("predicate", "expected"),
    [
        # Vector Memory Accesses: active elements 0 and 1 are 4-byte stores in MMIO, and the operand raises
        # UNSUPPORTED_MMIO_OPERATION before it writes an element.
        ("0x0011", "(UNSUPPORTED_MMIO_OPERATION, 0xAAAAAAAAAAAAAAAA)"),
        # One active element in MMIO also raises it.
        ("0x0001", "(UNSUPPORTED_MMIO_OPERATION, 0xAAAAAAAAAAAAAAAA)"),
        # Element 2 is not mapped: the translation of every active element comes before the MMIO check of element 0.
        ("0x0101", "(PAGE_NOT_PRESENT, 0xAAAAAAAAAAAAAAAA)"),
    ],
)
def test_a_vector_memory_operand_in_mmio_raises_after_the_translation_of_every_element(
    shared_tree: Any, predicate: str, expected: str
) -> None:
    tree = shared_tree(["vmov"])
    scenario = (
        PAGED
        + f"""
        val scenario : unit -> (event, bits(64))
        function scenario() = {{
          paged({_MMIO_LEAF});
          {VLEN_128}
          let _ = emulator_write(64, 0x0000000000FFFFF8, 8, 0xAAAAAAAAAAAAAAAA);
          V1 = {_vector("0x44444444_33333333_22222222_11111111")};
          P0 = {_predicate(predicate)};
          let memory : address = implicit_location(ref DS, 0x0000000000FFFFF8);
          let raised : event = try {{
            VMOV(32, PREDICATE(ref P0), VECTOR(ref V1), Memory(memory));
            SINGLE_STEP
          }} catch {{ Event(found, _) => found }};
          (raised, emulator_read(64, 0x0000000000FFFFF8, 8))
        }}
    """
    )
    assert tree.evaluate(scenario, "scenario()") == expected


def test_vgather_raises_for_an_element_in_mmio_and_leaves_it_pending(shared_tree: Any) -> None:
    # One governed element in MMIO: no element is read, and its completion bit stays clear.
    tree = shared_tree(["vgather"])
    setup = f"paged({_MMIO_LEAF}); R1 = 0x0000000000FFFFF0;" + _TWO_VALUES
    expected = "(UNSUPPORTED_MMIO_OPERATION, 0x00000000000000000000000000000000, 0x0000, 0x0000000000003008)"
    scenario = _gather(setup, _STRIDE, "0x0001", "0x0000", 1).replace("paged(0x000000000080000D);", "", 1)
    assert tree.evaluate(scenario, "scenario()") == expected


def test_vscatter_raises_for_an_element_in_mmio_and_stores_nothing(shared_tree: Any) -> None:
    tree = shared_tree(["vscatter"])
    scenario = _scatter(0xFFFFE8, "0x0001", "0x0000", 1).replace(
        "paged(0x000000000080000D);", f"paged({_MMIO_LEAF});", 1
    )
    expected = "(UNSUPPORTED_MMIO_OPERATION, 0xAAAAAAAAAAAAAAAA, 0xAAAAAAAAAAAAAAAA, 0x0000, 0x0000000000003008)"
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    "call",
    [
        "PMOV_LOAD(implicit_location(ref DS, 0x0000000000FFFFF8), PREDICATE(ref P1))",
        "PMOV_STORE(PREDICATE(ref P1), implicit_location(ref DS, 0x0000000000FFFFF8))",
    ],
)
def test_pmov_raises_for_its_predicate_image_in_mmio(shared_tree: Any, call: str) -> None:
    # At VLEN 128 the image is one access of 2 bytes, and it still raises: no memory operand of a vector instruction is
    # allowed in MMIO. Neither P1 nor the memory changes.
    tree = shared_tree(["pmov"])
    scenario = (
        PAGED
        + f"""
        val scenario : unit -> (event, bits(16), bits(64))
        function scenario() = {{
          paged({_MMIO_LEAF});
          {VLEN_128}
          let _ = emulator_write(64, 0x0000000000FFFFF8, 8, 0xAAAAAAAAAAAAAAAA);
          P1 = {_predicate("0x1234")};
          let raised : event = try {{ {call}; SINGLE_STEP }} catch {{ Event(found, _) => found }};
          (raised, P1[15 .. 0], emulator_read(64, 0x0000000000FFFFF8, 8))
        }}
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "(UNSUPPORTED_MMIO_OPERATION, 0x1234, 0xAAAAAAAAAAAAAAAA)"


# A call of each vector floating-point instruction that can write a memory dst with element 0 active: its source, the
# FFLAGS value of the causes and the quadword of the memory before the call. Element 0 of V1 is 0 for VFDIV: the memory
# element, finite and not zero, divided by 0 generates DZ (bit 3). Element 0 of V2 is the signaling NaN S 0x7F800001:
# NV (bit 4). For VFMAX and VFMIN the memory element is that NaN and V3 holds 2.0, so the result differs from the
# memory.
_MEMORY = "0x0102030405060708"
_VECTOR_MEMORY_DST_CALLS = [
    ("vfsqrt", "VFSQRT", "V3", "0x0001", _MEMORY),
    ("vfdiv", "VFDIV", "V1", "0x0008", _MEMORY),
    *((name.lower(), name, "V2", "0x0010", _MEMORY) for name in ["VFCEIL", "VFFLOOR", "VFROUND", "VFTRUNC"]),
    *((name.lower(), name, "V3", "0x0010", "0x010203047F800001") for name in ["VFMAX", "VFMIN"]),
]


@pytest.mark.parametrize(("member", "name", "source", "flags", "memory"), _VECTOR_MEMORY_DST_CALLS)
@pytest.mark.parametrize("leaf", ["0x000000000080000D", "0x0000000000800001"])
def test_a_vector_floating_point_result_writes_fflags_only_after_its_store(
    shared_tree: Any, member: str, name: str, source: str, flags: str, memory: str, leaf: str
) -> None:
    # A writable page: the store writes the active element, and then FFLAGS. A read-only page: the store raises
    # PAGE_PERMISSION_VIOLATION before the commit, so neither the memory nor FFLAGS changes.
    tree = shared_tree([member])
    scenario = (
        PAGED
        + f"""
        val scenario : unit -> (event, bits(16), bool)
        function scenario() = {{
          paged({leaf});
          let _ = emulator_write(64, 0x0000000000812340, 8, {memory});
          {VLEN_128}
          {_FP_STATE}
          FSTATUS = Mk_FSTATUS_value(0x0000);
          V1 = {_vector("0x00000000_00000000_00000000_00000000")};
          V2 = {_vector("0x00000000_00000000_00000000_7F800001")};
          V3 = {_vector("0x00000000_00000000_00000000_40000000")};
          P0 = {_predicate("0x0001")};
          let raised : event = try {{
            {name}(32, PREDICATE(ref P0), VECTOR(ref {source}),
                   Memory(implicit_location(ref DS, 0x0000000000812340)));
            SINGLE_STEP
          }} catch {{ Event(found, _) => found }};
          (raised, FFLAGS.bits, emulator_read(64, 0x0000000000812340, 8) == {memory})
        }}
    """
    )
    expected = (
        f"(SINGLE_STEP, {flags}, false)"
        if leaf == "0x000000000080000D"
        else "(PAGE_PERMISSION_VIOLATION, 0x0000, true)"
    )
    assert tree.evaluate(scenario, "scenario()") == expected


def test_vrestore_writes_zero_above_the_restored_vlen(shared_tree: Any) -> None:
    # VECTOR Data Formats: a write of a vector register writes 0 above VLEN. MAX_VLEN is 256 and V0 holds ones in all
    # 256 bits when VSAVE saves it; the record's VSTATUS then selects VLEN 128 (its low byte at 0x200A), so VRESTORE
    # writes 0 to bits 255..128 of V0.
    tree = shared_tree(["vsave", "vrestore"])
    scenario = """
        val scenario : unit -> bits(256)
        function scenario() = {
          max_vlen_log2_quadwords = 2;
          VSTATUS = Mk_VSTATUS_value(0x0002);
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          platform_device_base = sail_zeros(64);
          platform_device_limit = sail_zeros(64);
          DS = Mk_SEGMENT_value(0x0000000000003FFE);
          R1 = 0x0000000000002000;
          V0 = sail_zero_extend(sail_ones(256), sizeof(VECTOR_width));
          VECTOR_STATE_MODIFIED = 0b1;
          VSAVE(GENERAL(ref R1));
          let _ = emulator_write(64, 0x000000000000200A, 1, 0x01);
          V0 = sail_zeros(sizeof(VECTOR_width));
          VRESTORE(GENERAL(ref R1));
          V0[255 .. 0]
        }
    """
    expected = "0x00000000000000000000000000000000FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF"
    assert tree.evaluate(scenario, "scenario()") == expected
