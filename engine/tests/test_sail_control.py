"""Sail scenarios of the control-transfer, stack, FLAGS and move instructions: each instruction's result, events and
FLAGS, as its description gives them.
"""

from __future__ import annotations

from typing import Any

import pytest
from sail_scenarios import execute_in_mode

from bedrock.statement.assemble import Assembler

# Stack memory through a segment that covers every offset, with SP at 0x8000 and the instruction at 0x3000, three bytes
# long; no resident link and no CFI key.
_STACK_STATE = """
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          SS = Mk_SEGMENT_value(0x0000000000003FFE);
          DS = Mk_SEGMENT_value(0x0000000000003FFE);
          CS = Mk_SEGMENT_value(0x0000000000003FFE);
          LKH = sail_zeros(64);
          LKL = sail_zeros(64);
          LANDING_PENDING = 0b0;
          LPC = sail_zeros(64);
          LPA = Mk_LPA_value(sail_zeros(64));
          SP = 0x0000000000008000;
          PC = 0x0000000000003000;
          instruction_bytes = 3;
          next_pc = 0x0000000000003003;
"""

# Stack setup for execute_in_mode, which sets CS, pabits and PTCR itself.
_STACK_SETUP = "SS = Mk_SEGMENT_value(0x0000000000003FFE); SP = 0x0000000000008000;"

_UPWARD = "0x0000000000003FFF"  # E = 63, M = 127, B = 1: upward bounds-only from base 0
_RESERVED = "0x0000000000000002"  # E = 0, M = 1, B = 0
_DISABLED = "Mk_SEGMENT_value(sail_zeros(64))"


def _run(tree: Any, result: str, body: str) -> str:
    """The value of a scenario of result type that makes the stack state, then body, whose last expression is the
    result."""
    scenario = f"""
        val scenario : unit -> {result}
        function scenario() = {{
          {_STACK_STATE}
          {body}
        }}
    """
    return tree.evaluate(scenario, "scenario()")


def _raised(call: str) -> str:
    return f"let raised : event = try {{ {call}; SINGLE_STEP }} catch {{ Event(e, _) => e }};"


# Branches.


def test_a_relative_jmp_moves_to_its_address_plus_the_displacement(shared_tree: Any, assembler: Assembler) -> None:
    # JMP to 0x3010 at 0x3000: the displacement 0x10 (imm8s).
    tree = shared_tree(["jmp"])
    jmp = assembler.assemble("JMP 0x3010", address=0x3000).data
    assert tree.evaluate(execute_in_mode(jmp, "0b0", "", "next_pc"), "scenario()") == (
        "(SINGLE_STEP, 0x0000000000003010)"
    )


@pytest.mark.parametrize("name", ["jmp", "jcc"])
def test_an_l_register_target_is_its_low_32_bits_zero_extended(shared_tree: Any, name: str) -> None:
    tree = shared_tree([name])
    call = "JMP(32, GENERAL(ref R1))" if name == "jmp" else "Jcc(32, CONDITION_CODE_T, GENERAL(ref R1))"
    body = f"R1 = 0xFFFFFFFF80004000; {call}; next_pc"
    assert _run(tree, "bits(64)", body) == "0x0000000080004000"


_INDIRECT = [
    ("jmp", "JMP(64, GENERAL(ref R1))"),
    ("callcc", "CALLcc(CONDITION_CODE_T, GENERAL(ref R1))"),
    ("djcc", "DJcc(CONDITION_CODE_T, GENERAL(ref R2), GENERAL(ref R1))"),
    ("ijcc", "IJcc(CONDITION_CODE_T, GENERAL(ref R2), GENERAL(ref R3), GENERAL(ref R1))"),
    ("ljmp", "LJMP(GENERAL(ref R4), GENERAL(ref R1))"),
    ("lcall", "LCALL(GENERAL(ref R4), GENERAL(ref R1))"),
]


@pytest.mark.parametrize(("name", "call"), _INDIRECT, ids=[name for name, _ in _INDIRECT])
def test_a_taken_register_target_sets_landing_pending_while_the_key_is_nonzero(
    shared_tree: Any, name: str, call: str
) -> None:
    # cfi/landing-check: R2 = 2 leaves a nonzero counter for DJcc; R3 = 5 is a bound that IJcc does not reach.
    tree = shared_tree([name, "cfiland"])
    body = f"""
          LKL = 0x0000000000000001;
          R1 = 0x0000000000004000; R2 = 0x0000000000000002; R3 = 0x0000000000000005; R4 = {_UPWARD};
          {call};
          (next_pc, LANDING_PENDING)
    """
    assert _run(tree, "(bits(64), bits(1))", body) == "(0x0000000000004000, 0b1)"


_NOT_TAKEN = [
    ("callcc", "CALLcc(CONDITION_CODE_F, GENERAL(ref R1))"),
    ("djcc", "DJcc(CONDITION_CODE_F, GENERAL(ref R2), GENERAL(ref R1))"),
    ("ijcc", "IJcc(CONDITION_CODE_F, GENERAL(ref R2), GENERAL(ref R3), GENERAL(ref R1))"),
    ("callcc", "CALLcc(CONDITION_CODE_T, Relative(0x0000000000000010))"),
]


@pytest.mark.parametrize(
    ("name", "call"), _NOT_TAKEN, ids=["callcc false", "djcc false", "ijcc false", "callcc relative"]
)
def test_a_false_condition_or_a_relative_target_keeps_landing_pending(shared_tree: Any, name: str, call: str) -> None:
    tree = shared_tree([name, "cfiland"])
    body = f"""
          LKL = 0x0000000000000001;
          R1 = 0x0000000000004000; R2 = 0x0000000000000002; R3 = 0x0000000000000005;
          {call};
          LANDING_PENDING
    """
    assert _run(tree, "bits(1)", body) == "0b0"


def test_a_true_callcc_writes_the_near_return_record_and_moves_to_its_target(shared_tree: Any) -> None:
    tree = shared_tree(["callcc"])
    body = """
          FLAGS = Mk_FLAGS_value(0x0008);
          CALLcc(CONDITION_CODE_EQ, Relative(0x0000000000000100));
          (next_pc, SP, emulator_read(64, 0x0000000000007FF8, 8))
    """
    assert _run(tree, "(bits(64), bits(64), bits(64))", body) == (
        "(0x0000000000003100, 0x0000000000007FF8, 0x0000000000003003)"
    )


def test_a_false_callcc_ignores_a_resident_link_and_writes_no_stack(shared_tree: Any) -> None:
    tree = shared_tree(["callcc"])
    body = f"""
          LPA = Mk_LPA_value(0x8000000000000000);
          FLAGS = Mk_FLAGS_value(0x0000);
          let _ = emulator_write(64, 0x0000000000007FF8, 8, 0x1111111111111111);
          {_raised("CALLcc(CONDITION_CODE_EQ, Relative(0x0000000000000100))")}
          (raised, next_pc, SP, emulator_read(64, 0x0000000000007FF8, 8))
    """
    assert _run(tree, "(event, bits(64), bits(64), bits(64))", body) == (
        "(SINGLE_STEP, 0x0000000000003003, 0x0000000000008000, 0x1111111111111111)"
    )


def test_a_true_callcc_with_a_resident_link_raises_invalid_control_transition(shared_tree: Any) -> None:
    tree = shared_tree(["callcc"])
    body = f"""
          LPA = Mk_LPA_value(0x8000000000000000);
          {_raised("CALLcc(CONDITION_CODE_T, Relative(0x0000000000000100))")}
          (raised, SP)
    """
    assert _run(tree, "(event, bits(64))", body) == "(INVALID_CONTROL_TRANSITION, 0x0000000000008000)"


@pytest.mark.parametrize(
    ("size", "lhs", "rhs", "condition", "taken"),
    [
        # Flags chapter examples: 0x01 - 0x02 gives N = 1 and C = 1; 0x80 - 0x01 gives V = 1 and N = 0.
        (8, "0x0000000000000001", "0x0000000000000002", "ULT", True),
        (8, "0x0000000000000080", "0x0000000000000001", "LT", True),
        (8, "0x0000000000000080", "0x0000000000000001", "ULT", False),
        # The bits above the size do not take part: as B values, 0x01 and 0x02.
        (8, "0x0000000000000201", "0x0000000000000102", "ULT", True),
        (64, "0x0000000000000201", "0x0000000000000102", "ULT", False),
        (32, "0x0000000500000007", "0x0000000300000007", "EQ", True),
    ],
)
def test_cmpjcc_branches_on_the_flags_of_lhs_minus_rhs_and_keeps_flags(
    shared_tree: Any, size: int, lhs: str, rhs: str, condition: str, taken: bool
) -> None:
    tree = shared_tree(["cmpjcc"])
    body = f"""
          FLAGS = Mk_FLAGS_value(0x0000);
          R1 = {lhs}; R2 = {rhs};
          CMPJcc({size}, CONDITION_CODE_{condition}, GENERAL(ref R2), GENERAL(ref R1), 0x0000000000000040);
          (next_pc, FLAGS.bits)
    """
    target = "0x0000000000003040" if taken else "0x0000000000003003"
    assert _run(tree, "(bits(64), bits(16))", body) == f"({target}, 0x0000)"


@pytest.mark.parametrize(
    ("size", "lhs", "rhs", "condition", "taken"),
    [
        # The AND is 0: Z = 1.
        (8, "0x00000000000000F0", "0x000000000000000F", "EQ", True),
        # The AND is 0x80: N = 1 and Z = 0.
        (8, "0x0000000000000080", "0x00000000000000FF", "MI", True),
        (8, "0x0000000000000080", "0x00000000000000FF", "EQ", False),
        # C and V are 0.
        (64, "0xFFFFFFFFFFFFFFFF", "0x0000000000000001", "UGE", True),
        (64, "0xFFFFFFFFFFFFFFFF", "0x0000000000000001", "VS", False),
        # The bits above the size do not take part: as B values, the AND is 0.
        (8, "0x0000000000000100", "0x0000000000000100", "EQ", True),
        (16, "0x0000000000008100", "0x0000000000008100", "MI", True),
    ],
)
def test_testjcc_branches_on_the_flags_of_the_and_and_keeps_flags(
    shared_tree: Any, size: int, lhs: str, rhs: str, condition: str, taken: bool
) -> None:
    tree = shared_tree(["testjcc"])
    body = f"""
          FLAGS = Mk_FLAGS_value(0x000F);
          R1 = {lhs}; R2 = {rhs};
          TESTJcc({size}, CONDITION_CODE_{condition}, GENERAL(ref R2), GENERAL(ref R1), 0x0000000000000040);
          (next_pc, FLAGS.bits)
    """
    target = "0x0000000000003040" if taken else "0x0000000000003003"
    assert _run(tree, "(bits(64), bits(16))", body) == f"({target}, 0x000F)"


@pytest.mark.parametrize(
    ("counter", "condition", "expected"),
    [
        # The decremented counter is 1: DJcc branches.
        ("0x0000000000000002", "T", "(0x0000000000004000, 0x0000000000000001)"),
        # The decremented counter is 0: DJcc continues at the next instruction.
        ("0x0000000000000001", "T", "(0x0000000000003003, 0x0000000000000000)"),
        # A false condition: DJcc writes the decremented counter and continues.
        ("0x0000000000000005", "F", "(0x0000000000003003, 0x0000000000000004)"),
        # The counter is a Q value: 0 decrements to all ones.
        ("0x0000000000000000", "T", "(0x0000000000004000, 0xFFFFFFFFFFFFFFFF)"),
    ],
)
def test_djcc_decrements_the_counter_and_branches_while_it_is_nonzero(
    shared_tree: Any, counter: str, condition: str, expected: str
) -> None:
    tree = shared_tree(["djcc"])
    body = f"""
          R1 = 0x0000000000004000; R2 = {counter};
          DJcc(CONDITION_CODE_{condition}, GENERAL(ref R2), GENERAL(ref R1));
          (next_pc, R2)
    """
    assert _run(tree, "(bits(64), bits(64))", body) == expected


@pytest.mark.parametrize("name", ["djcc", "ijcc"])
def test_a_memory_target_that_faults_leaves_the_counter_unchanged(shared_tree: Any, name: str) -> None:
    tree = shared_tree([name])
    target = "Memory(implicit_location(ref DS, 0x0000000000001000) : address)"
    call = (
        f"DJcc(CONDITION_CODE_T, GENERAL(ref R2), {target})"
        if name == "djcc"
        else f"IJcc(CONDITION_CODE_T, GENERAL(ref R2), GENERAL(ref R3), {target})"
    )
    body = f"""
          DS = {_DISABLED};
          R2 = 0x0000000000000002; R3 = 0x0000000000000005;
          {_raised(call)}
          (raised, R2, next_pc)
    """
    assert _run(tree, "(event, bits(64), bits(64))", body) == (
        "(SEGMENT_BOUNDS_VIOLATION, 0x0000000000000002, 0x0000000000003003)"
    )


def test_an_immediate_target_supplies_the_target_value(shared_tree: Any) -> None:
    tree = shared_tree(["djcc"])
    body = """
          R2 = 0x0000000000000002;
          DJcc(CONDITION_CODE_T, GENERAL(ref R2), Immediate(0x0000000000005000));
          next_pc
    """
    assert _run(tree, "bits(64)", body) == "0x0000000000005000"


@pytest.mark.parametrize(
    ("index", "bound", "expected"),
    [
        ("0x0000000000000001", "0x0000000000000003", "(0x0000000000004000, 0x0000000000000002)"),
        ("0x0000000000000002", "0x0000000000000003", "(0x0000000000003003, 0x0000000000000003)"),
        ("0xFFFFFFFFFFFFFFFF", "0x0000000000000000", "(0x0000000000003003, 0x0000000000000000)"),
    ],
)
def test_ijcc_increments_the_index_and_branches_while_it_differs_from_the_bound(
    shared_tree: Any, index: str, bound: str, expected: str
) -> None:
    tree = shared_tree(["ijcc"])
    body = f"""
          R1 = 0x0000000000004000; R2 = {index}; R3 = {bound};
          IJcc(CONDITION_CODE_T, GENERAL(ref R2), GENERAL(ref R3), GENERAL(ref R1));
          (next_pc, R2)
    """
    assert _run(tree, "(bits(64), bits(64))", body) == expected


def test_ljmp_writes_the_new_cs_and_the_target_offset(shared_tree: Any) -> None:
    tree = shared_tree(["ljmp"])
    body = f"""
          R1 = 0x0000000000004000; R4 = {_UPWARD};
          LJMP(GENERAL(ref R4), GENERAL(ref R1));
          (CS.bits, next_pc)
    """
    assert _run(tree, "(bits(64), bits(64))", body) == f"({_UPWARD}, 0x0000000000004000)"


@pytest.mark.parametrize("name", ["ljmp", "lcall"])
def test_a_reserved_new_cs_raises_invalid_control_value_and_changes_nothing(shared_tree: Any, name: str) -> None:
    tree = shared_tree([name])
    call = f"{name.upper()}(GENERAL(ref R4), GENERAL(ref R1))"
    body = f"""
          R1 = 0x0000000000004000; R4 = {_RESERVED};
          {_raised(call)}
          (raised, CS.bits, next_pc, SP)
    """
    assert _run(tree, "(event, bits(64), bits(64), bits(64))", body) == (
        "(INVALID_CONTROL_VALUE, 0x0000000000003FFE, 0x0000000000003003, 0x0000000000008000)"
    )


def test_lcall_writes_the_long_return_record_with_the_pc_at_the_lowest_address(shared_tree: Any) -> None:
    tree = shared_tree(["lcall"])
    body = f"""
          R1 = 0x0000000000004000; R4 = {_UPWARD};
          LCALL(GENERAL(ref R4), GENERAL(ref R1));
          (SP, emulator_read(64, 0x0000000000007FF0, 8), emulator_read(64, 0x0000000000007FF8, 8), CS.bits, next_pc)
    """
    assert _run(tree, "(bits(64), bits(64), bits(64), bits(64), bits(64))", body) == (
        f"(0x0000000000007FF0, 0x0000000000003003, 0x0000000000003FFE, {_UPWARD}, 0x0000000000004000)"
    )


@pytest.mark.parametrize("name", ["lcall", "lret"])
def test_a_long_transfer_with_a_resident_link_raises_invalid_control_transition(shared_tree: Any, name: str) -> None:
    tree = shared_tree([name])
    call = "LCALL(GENERAL(ref R4), GENERAL(ref R1))" if name == "lcall" else "LRET()"
    body = f"""
          LPA = Mk_LPA_value(0x8000000000000000);
          R1 = 0x0000000000004000; R4 = {_UPWARD};
          {_raised(call)}
          (raised, SP, CS.bits)
    """
    assert _run(tree, "(event, bits(64), bits(64))", body) == (
        "(INVALID_CONTROL_TRANSITION, 0x0000000000008000, 0x0000000000003FFE)"
    )


def test_lret_restores_cs_and_pc_from_the_long_return_record(shared_tree: Any) -> None:
    tree = shared_tree(["lret"])
    body = f"""
          let _ = emulator_write(64, 0x0000000000008000, 8, 0x0000000000005005);
          let _ = emulator_write(64, 0x0000000000008008, 8, {_UPWARD});
          LRET();
          (next_pc, CS.bits, SP)
    """
    assert _run(tree, "(bits(64), bits(64), bits(64))", body) == (
        f"(0x0000000000005005, {_UPWARD}, 0x0000000000008010)"
    )


def test_lret_with_a_reserved_cs_in_its_record_changes_nothing(shared_tree: Any) -> None:
    tree = shared_tree(["lret"])
    body = f"""
          let _ = emulator_write(64, 0x0000000000008000, 8, 0x0000000000005005);
          let _ = emulator_write(64, 0x0000000000008008, 8, {_RESERVED});
          {_raised("LRET()")}
          (raised, next_pc, CS.bits, SP)
    """
    assert _run(tree, "(event, bits(64), bits(64), bits(64))", body) == (
        "(INVALID_CONTROL_VALUE, 0x0000000000003003, 0x0000000000003FFE, 0x0000000000008000)"
    )


# Stack.


def test_push_cs_writes_the_value_of_cs(shared_tree: Any, assembler: Assembler) -> None:
    tree = shared_tree(["push"])
    read = "emulator_read(64, 0x0000000000007FF8, 8)"
    scenario = execute_in_mode(assembler.assemble("PUSH CS").data, "0b0", _STACK_SETUP, read)
    assert tree.evaluate(scenario, "scenario()") == "(SINGLE_STEP, 0x0000000000003FFE)"


def test_push_writes_its_source_below_sp_and_subtracts_8_from_sp(shared_tree: Any) -> None:
    tree = shared_tree(["push"])
    body = """
          R5 = 0x0123456789ABCDEF;
          PUSH(GENERAL(ref R5));
          (SP, emulator_read(64, 0x0000000000007FF8, 8))
    """
    assert _run(tree, "(bits(64), bits(64))", body) == "(0x0000000000007FF8, 0x0123456789ABCDEF)"


def test_pop_writes_the_value_at_sp_to_its_destination_and_adds_8_to_sp(shared_tree: Any) -> None:
    tree = shared_tree(["pop"])
    body = """
          let _ = emulator_write(64, 0x0000000000008000, 8, 0x0123456789ABCDEF);
          POP(GENERAL(ref R5));
          (R5, SP)
    """
    assert _run(tree, "(bits(64), bits(64))", body) == "(0x0123456789ABCDEF, 0x0000000000008008)"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (_UPWARD, f"(SINGLE_STEP, {_UPWARD}, 0x0000000000008008)"),
        (_RESERVED, "(INVALID_CONTROL_VALUE, 0x0000000000003FFE, 0x0000000000008000)"),
    ],
)
def test_pop_to_a_segment_register_validates_the_value(shared_tree: Any, value: str, expected: str) -> None:
    tree = shared_tree(["pop"])
    body = f"""
          GS0 = Mk_SEGMENT_value(0x0000000000003FFE);
          let _ = emulator_write(64, 0x0000000000008000, 8, {value});
          {_raised("POP(SEGMENT(ref GS0))")}
          (raised, GS0.bits, SP)
    """
    assert _run(tree, "(event, bits(64), bits(64))", body) == expected


def test_pushp_writes_the_second_register_at_the_lower_address(shared_tree: Any) -> None:
    # Stack Memory example: SP 0x1000 and the pair (R2, R3); R3 goes to 0x0FF0 and R2 to 0x0FF8.
    tree = shared_tree(["pushp"])
    body = """
          SP = 0x0000000000001000;
          R2 = 0x2222222222222222; R3 = 0x3333333333333333;
          PUSHP(GENERAL_PAIR((ref R2, ref R3)));
          (SP, emulator_read(64, 0x0000000000000FF0, 8), emulator_read(64, 0x0000000000000FF8, 8))
    """
    assert _run(tree, "(bits(64), bits(64), bits(64))", body) == (
        "(0x0000000000000FF0, 0x3333333333333333, 0x2222222222222222)"
    )


def test_popp_takes_the_second_register_from_sp(shared_tree: Any) -> None:
    tree = shared_tree(["popp"])
    body = """
          let _ = emulator_write(64, 0x0000000000008000, 8, 0x3333333333333333);
          let _ = emulator_write(64, 0x0000000000008008, 8, 0x2222222222222222);
          POPP(GENERAL_PAIR((ref R2, ref R3)));
          (R2, R3, SP)
    """
    assert _run(tree, "(bits(64), bits(64), bits(64))", body) == (
        "(0x2222222222222222, 0x3333333333333333, 0x0000000000008010)"
    )


def test_clrlink_clears_lpc_and_lpa_and_keeps_the_key(shared_tree: Any) -> None:
    tree = shared_tree(["clrlink"])
    body = """
          LPC = 0x0000000000004005;
          LPA = Mk_LPA_value(0x8000000000000123);
          LKL = 0x0000000000000077;
          CLRLINK();
          (LPC, LPA.bits, LKL)
    """
    assert _run(tree, "(bits(64), bits(64), bits(64))", body) == (
        "(0x0000000000000000, 0x0000000000000000, 0x0000000000000077)"
    )


# FLAGS.


def test_rdflags_writes_flags_zero_extended(shared_tree: Any) -> None:
    tree = shared_tree(["rdflags"])
    body = """
          FLAGS = Mk_FLAGS_value(0x000B);
          R1 = 0xFFFFFFFFFFFFFFFF;
          RDFLAGS(GENERAL(ref R1));
          R1
    """
    assert _run(tree, "bits(64)", body) == "0x000000000000000B"


def test_wrflags_writes_the_flags_of_the_low_16_bits_of_its_source(shared_tree: Any) -> None:
    # 0x5 in the layout of FLAGS is N and V.
    tree = shared_tree(["wrflags"])
    body = """
          FLAGS = Mk_FLAGS_value(0x000A);
          R1 = 0xFFFFFFFFFFFF0005;
          WRFLAGS(GENERAL(ref R1));
          FLAGS.bits
    """
    assert _run(tree, "bits(16)", body) == "0x0005"


def test_setf_replaces_flags_with_its_bitmap(shared_tree: Any, assembler: Assembler) -> None:
    # SETF with the bitmap 0b1010, Z and C.
    tree = shared_tree(["setf"])
    setf = assembler.assemble("SETF 0b1010").data
    scenario = execute_in_mode(setf, "0b0", "FLAGS = Mk_FLAGS_value(0x0005);", "sail_zero_extend(FLAGS.bits, 64)")
    assert tree.evaluate(scenario, "scenario()") == "(SINGLE_STEP, 0x000000000000000A)"


# Moves.


def test_nop_changes_no_register_or_flag(shared_tree: Any, assembler: Assembler) -> None:
    tree = shared_tree(["nop"])
    setup = "R1 = 0x0000000000000011; FLAGS = Mk_FLAGS_value(0x0003); SP = 0x0000000000008000;"
    kept = "R1 == 0x0000000000000011 & SP == 0x0000000000008000 & FLAGS.bits == 0x0003"
    read = f"if {kept} then 0x0000000000000001 else 0x0000000000000000"
    scenario = execute_in_mode(assembler.assemble("NOP").data, "0b0", setup, read)
    assert tree.evaluate(scenario, "scenario()") == "(SINGLE_STEP, 0x0000000000000001)"


@pytest.mark.parametrize(
    ("size", "expected"),
    [(64, "0xFFFFFFFF80001234"), (8, "0x0000000000000034"), (16, "0x0000000000001234")],
)
def test_lea_writes_the_address_of_its_memory_operand_without_reading_it(
    shared_tree: Any, size: int, expected: str
) -> None:
    # DS is disabled, so a read of the operand would raise SEGMENT_BOUNDS_VIOLATION.
    tree = shared_tree(["lea"])
    body = f"""
          DS = {_DISABLED};
          R2 = 0x1111111111111111;
          LEA({size}, Memory(implicit_location(ref DS, 0xFFFFFFFF80001234) : address), GENERAL(ref R2));
          R2
    """
    assert _run(tree, "bits(64)", body) == expected


def test_lea_of_a_register_writes_its_value_at_the_size(shared_tree: Any) -> None:
    tree = shared_tree(["lea"])
    body = """
          R1 = 0xFFFFFFFF80001234; R2 = 0x1111111111111111;
          LEA(32, GENERAL(ref R1), GENERAL(ref R2));
          R2
    """
    assert _run(tree, "bits(64)", body) == "0x0000000080001234"


def test_mov_q_rn_sp_writes_the_register_to_sp(shared_tree: Any, assembler: Assembler) -> None:
    tree = shared_tree(["mov"])
    mov = assembler.assemble("MOV.Q R1, SP").data
    scenario = execute_in_mode(mov, "0b0", "R1 = 0x0000000000006000;", "SP")
    assert tree.evaluate(scenario, "scenario()") == "(SINGLE_STEP, 0x0000000000006000)"


@pytest.mark.parametrize(("size", "expected"), [(8, "0x0000000000000034"), (64, "0x0000000000001234")])
def test_mov_to_a_register_zero_extends_the_source_bits(shared_tree: Any, size: int, expected: str) -> None:
    tree = shared_tree(["mov"])
    body = f"""
          R1 = 0x0000000000001234; R2 = 0xFFFFFFFFFFFFFFFF;
          MOV({size}, GENERAL(ref R1), GENERAL(ref R2));
          R2
    """
    assert _run(tree, "bits(64)", body) == expected


def test_mov_copies_a_memory_source_to_a_memory_destination(shared_tree: Any) -> None:
    # The destination overlaps the source: MOV reads the whole source before it writes.
    tree = shared_tree(["mov"])
    body = """
          let _ = emulator_write(64, 0x0000000000002000, 8, 0x0102030405060708);
          let source : operand(64) = Memory(implicit_location(ref DS, 0x0000000000002000) : address);
          let destination : operand(64) = Memory(implicit_location(ref DS, 0x0000000000002004) : address);
          MOV(64, source, destination);
          emulator_read(64, 0x0000000000002004, 8)
    """
    assert _run(tree, "bits(64)", body) == "0x0102030405060708"


_SOURCE = "Memory(implicit_location(ref DS, 0x0000000000002000) : address)"


@pytest.mark.parametrize(
    ("flags", "expected"),
    [("0x0008", "(SINGLE_STEP, 0x0000000000000034)"), ("0x0000", "(SINGLE_STEP, 0xFFFFFFFFFFFFFFFF)")],
    ids=["true", "false"],
)
def test_movcc_moves_only_while_its_condition_is_true(shared_tree: Any, flags: str, expected: str) -> None:
    tree = shared_tree(["movcc"])
    body = f"""
          FLAGS = Mk_FLAGS_value({flags});
          let _ = emulator_write(64, 0x0000000000002000, 1, 0x34);
          R2 = 0xFFFFFFFFFFFFFFFF;
          {_raised(f"MOVcc(8, CONDITION_CODE_EQ, {_SOURCE}, GENERAL(ref R2))")}
          (raised, R2)
    """
    assert _run(tree, "(event, bits(64))", body) == expected


def test_a_false_movcc_does_not_read_its_memory_source(shared_tree: Any) -> None:
    tree = shared_tree(["movcc"])
    body = f"""
          FLAGS = Mk_FLAGS_value(0x0000);
          DS = {_DISABLED};
          {_raised(f"MOVcc(64, CONDITION_CODE_EQ, {_SOURCE}, GENERAL(ref R2))")}
          raised
    """
    assert _run(tree, "event", body) == "SINGLE_STEP"


def test_set_writes_one(shared_tree: Any) -> None:
    tree = shared_tree(["set"])
    body = "R1 = 0xFFFFFFFFFFFFFFFF; SET(GENERAL(ref R1)); R1"
    assert _run(tree, "bits(64)", body) == "0x0000000000000001"


@pytest.mark.parametrize(
    ("flags", "expected"), [("0x0008", "0x0000000000000001"), ("0x0000", "0x0000000000000000")], ids=["true", "false"]
)
def test_setcc_writes_one_or_zero_by_its_condition(shared_tree: Any, flags: str, expected: str) -> None:
    tree = shared_tree(["setcc"])
    body = f"R1 = 0xFFFFFFFFFFFFFFFF; FLAGS = Mk_FLAGS_value({flags}); SETcc(CONDITION_CODE_EQ, GENERAL(ref R1)); R1"
    assert _run(tree, "bits(64)", body) == expected
