"""Sail scenarios of the debug triggers: the trigger slots through DTRSEL and DTRDATA, matching and the trigger events,
and the trace unit, as the Debug Events and Triggers chapter and the descriptions of DTRSEL and DTRDATA give them.
"""

from __future__ import annotations

from typing import Any

import pytest
from sail_scenarios import FRAME_HEADER, frame_is, frame_slot, stepped, store

from bedrock.statement.assemble import Assembler

DTRSEL = 0x0400
DTRDATA = 0x0401
CONFIG, LOW, HIGH = 0, 1, 2
# VALID, MATCH_WRITE and MATCH_USER: the write watchpoint of the chapter's example.
USER_WRITE = 0x19


def _select(slot: int, bank: int) -> int:
    return bank << 16 | slot


def _write(slot: int, bank: int, value: int) -> str:
    """Sail that selects the word of bank of slot through DTRSEL and writes value to it through DTRDATA."""
    return (
        f"write_control_register(0x{DTRSEL:04X}, 0x{_select(slot, bank):016X});"
        f" write_control_register(0x{DTRDATA:04X}, 0x{value:016X});"
    )


def _read(slot: int, bank: int) -> str:
    """A Sail expression: the word of bank of slot, read through DTRDATA."""
    return (
        f"{{ write_control_register(0x{DTRSEL:04X}, 0x{_select(slot, bank):016X});"
        f" read_control_register(0x{DTRDATA:04X}) }}"
    )


def _caught(statements: str) -> str:
    """A Sail expression: the event that statements raise, or SINGLE_STEP when they raise none."""
    return f"try {{ {statements} SINGLE_STEP }} catch {{ Event(e, _) => e }}"


def _run(tree: Any, result: str, body: str, slots: int = 4) -> str:
    scenario = f"""
        val scenario : unit -> {result}
        function scenario() = {{
          trigger_slot_count = {slots};
          trigger_slots = [||];
          DTRSEL = Mk_DTRSEL_value(sail_zeros(64));
          {body}
        }}
    """
    return tree.evaluate(scenario, "scenario()")


_WATCHPOINT = _write(2, LOW, 0x1000) + _write(2, HIGH, 0x1008) + _write(2, CONFIG, USER_WRITE)


# Slot state and reset.


def test_cpuid_reports_the_slot_count_of_the_implementation(shared_tree: Any) -> None:
    # Class 2 (IMPLEMENTATION), leaf 6 (DEBUG_TRIGGERS), index 1 (PARAMETERS).
    tree = shared_tree(["wrcr"])
    assert _run(tree, "bits(64)", "cpuid_result(0x0000000200060001)", slots=6) == "0x0000000000000006"


def test_a_warm_reset_disables_every_slot(shared_tree: Any) -> None:
    # Reset clears VALID and keeps the other bits of CONFIG.
    tree = shared_tree(["wrcr"])
    body = f"{_WATCHPOINT} warm_reset(); {_read(2, CONFIG)}"
    assert _run(tree, "bits(64)", body) == "0x0000000000000018"


# DTRSEL.


@pytest.mark.parametrize(
    ("value", "event"),
    [
        (_select(0, 3), "INVALID_CONTROL_VALUE"),  # bank 3 selects no word
        (_select(4, 0), "INVALID_CONTROL_VALUE"),  # slot 4 of 4 slots
        (1 << 63, "RESERVED_CONTROL_BITS"),
    ],
)
def test_a_dtrsel_write_outside_the_slots_and_words_is_rejected(shared_tree: Any, value: int, event: str) -> None:
    tree = shared_tree(["wrcr"])
    body = f"""
          DTRSEL = Mk_DTRSEL_value(0x0000000000010001);
          let raised : event = {_caught(f"write_control_register(0x{DTRSEL:04X}, 0x{value:016X});")};
          (raised, DTRSEL.bits)
    """
    assert _run(tree, "(event, bits(64))", body) == f"({event}, 0x0000000000010001)"


def test_dtrsel_selects_the_last_slot(shared_tree: Any) -> None:
    tree = shared_tree(["wrcr"])
    body = f"""
          let raised : event = {_caught(f"write_control_register(0x{DTRSEL:04X}, 0x{_select(3, HIGH):016X});")};
          (raised, DTRSEL.bits)
    """
    assert _run(tree, "(event, bits(64))", body) == "(SINGLE_STEP, 0x0000000000020003)"


# DTRDATA.


def test_dtrdata_reads_the_word_that_dtrsel_selects(shared_tree: Any) -> None:
    tree = shared_tree(["wrcr"])
    body = f"{_write(2, LOW, 0x1000)} {_write(1, LOW, 0x2000)} {_read(2, LOW)}"
    assert _run(tree, "bits(64)", body) == "0x0000000000001000"


def test_a_staged_slot_takes_its_words_in_any_order(shared_tree: Any) -> None:
    tree = shared_tree(["wrcr"])
    body = f"""
          {_write(2, HIGH, 0x1008)}
          {_write(2, LOW, 0x1000)}
          ({_read(2, LOW)}, {_read(2, HIGH)}, trigger_slot_active(trigger_slot(2)))
    """
    assert _run(tree, "(bits(64), bits(64), bool)", body) == "(0x0000000000001000, 0x0000000000001008, false)"


def test_a_staged_config_with_valid_0_needs_no_check(shared_tree: Any) -> None:
    # A reserved bit and no access kind, while VALID stays 0.
    tree = shared_tree(["wrcr"])
    body = f"let raised : event = {_caught(_write(2, CONFIG, 0x100))}; (raised, {_read(2, CONFIG)})"
    assert _run(tree, "(event, bits(64))", body) == "(SINGLE_STEP, 0x0000000000000100)"


def test_the_last_write_activates_the_slot(shared_tree: Any) -> None:
    tree = shared_tree(["wrcr"])
    body = f"""
          let raised : event = {_caught(_WATCHPOINT)};
          (raised, {_read(2, CONFIG)}, trigger_slot_active(trigger_slot(2)))
    """
    assert _run(tree, "(event, bits(64), bool)", body) == "(SINGLE_STEP, 0x0000000000000019, true)"


@pytest.mark.parametrize(
    ("low", "high", "config"),
    [
        (0x1000, 0x1000, USER_WRITE),  # an empty range
        (0x1008, 0x1000, USER_WRITE),  # LOW above HIGH
        (0x1000, 0x1008, 0x11),  # no access kind
        (0x1000, 0x1008, 0x09),  # no domain
        (0x1000, 0x1008, USER_WRITE | 0x40),  # a reserved bit
    ],
)
def test_an_activation_that_breaks_a_condition_is_rejected(shared_tree: Any, low: int, high: int, config: int) -> None:
    # The slot and DTRSEL keep their values.
    tree = shared_tree(["wrcr"])
    body = f"""
          {_write(2, LOW, low)}
          {_write(2, HIGH, high)}
          write_control_register(0x{DTRSEL:04X}, 0x{_select(2, CONFIG):016X});
          let raised : event = {_caught(f"write_control_register(0x{DTRDATA:04X}, 0x{config:016X});")};
          (raised, DTRSEL.bits, read_control_register(0x{DTRDATA:04X}))
    """
    assert _run(tree, "(event, bits(64), bits(64))", body) == (
        "(INVALID_CONTROL_VALUE, 0x0000000000000002, 0x0000000000000000)"
    )


@pytest.mark.parametrize(("bank", "value"), [(LOW, 0x0800), (HIGH, 0x2000), (CONFIG, USER_WRITE | 0x02)])
def test_a_write_to_an_active_slot_other_than_valid_is_rejected(shared_tree: Any, bank: int, value: int) -> None:
    # The CONFIG write adds MATCH_EXECUTE.
    tree = shared_tree(["wrcr"])
    body = f"""
          {_WATCHPOINT}
          let raised : event = {_caught(_write(2, bank, value))};
          (raised, {_read(2, LOW)}, {_read(2, HIGH)}, {_read(2, CONFIG)})
    """
    assert _run(tree, "(event, bits(64), bits(64), bits(64))", body) == (
        "(INVALID_CONTROL_VALUE, 0x0000000000001000, 0x0000000000001008, 0x0000000000000019)"
    )


def test_clearing_only_valid_disables_an_active_slot(shared_tree: Any) -> None:
    tree = shared_tree(["wrcr"])
    body = f"""
          {_WATCHPOINT}
          let raised : event = {_caught(_write(2, CONFIG, USER_WRITE & ~1))};
          (raised, {_read(2, CONFIG)}, trigger_slot_active(trigger_slot(2)))
    """
    assert _run(tree, "(event, bits(64), bool)", body) == "(SINGLE_STEP, 0x0000000000000018, false)"


# Matching and the trigger events. CONFIG bits: VALID, MATCH_EXECUTE, MATCH_READ, MATCH_WRITE, MATCH_USER,
# MATCH_SUPERVISOR.
V, X, R, W, U, S = 0x01, 0x02, 0x04, 0x08, 0x10, 0x20


def _slot(slot: int, low: int, high: int, config: int) -> str:
    """Sail that stages and activates slot with the range [low, high) and config."""
    return _write(slot, LOW, low) + _write(slot, HIGH, high) + _write(slot, CONFIG, config | V)


def _watchpoint_code(slot: int, size: int, operand: int, user: int) -> int:
    """The memory watchpoint error code of a match that is not MMIO: LINEAR_VALID, USER_DOMAIN, ACCESS_SIZE, OPERAND
    and TRIGGER_SLOT."""
    return 1 << 42 | user << 40 | size << 24 | operand << 16 | slot


_SAVED_RF = f"Mk_STATUS_value(Mk_FRAME_FRAME_CONTROL({FRAME_HEADER}.FRAME_CONTROL)[STATUS])[RF]"


def test_an_execution_match_raises_execution_breakpoint_before_the_instruction(
    shared_tree: Any, assembler: Assembler
) -> None:
    # The saved PC is the instruction, the saved RF is 1, the handler runs with RF 0 and ADD has no effect.
    tree = shared_tree(["add"])
    scenario = stepped(
        assembler.assemble("ADD.Q R1, R2").data,
        f"{_slot(3, 0x3000, 0x3001, X | S)} R1 = 0x0000000000000011; R2 = 0x0000000000000022;",
        f"({frame_is('EXECUTION_BREAKPOINT')}, {FRAME_HEADER}.SAVED_PC, {_SAVED_RF}, {frame_slot(0)}, R2, STATUS[RF])",
        "(bool, bits(64), bits(1), bits(64), bits(64), bits(1))",
    )
    expected = "(true, 0x0000000000003000, 0b1, 0x0000000000000003, 0x0000000000000022, 0b0)"
    assert tree.evaluate(scenario, "scenario()") == expected


def test_a_user_mode_execution_match_saves_rf_in_the_user_context_bank(shared_tree: Any, assembler: Assembler) -> None:
    tree = shared_tree(["add"])
    scenario = stepped(
        assembler.assemble("ADD.Q R1, R2").data,
        _slot(3, 0x3000, 0x3001, X | U),
        "(UINFO[EVENT_CODE] == event_code(EXECUTION_BREAKPOINT), UPC, Mk_STATUS_value(UCTL[STATUS])[RF],"
        " emulator_read(64, SP, 8))",
        "(bool, bits(64), bits(1), bits(64))",
        user=True,
    )
    assert tree.evaluate(scenario, "scenario()") == "(true, 0x0000000000003000, 0b1, 0x0000000000000003)"


def test_an_execution_in_another_domain_does_not_match(shared_tree: Any, assembler: Assembler) -> None:
    tree = shared_tree(["add"])
    scenario = stepped(
        assembler.assemble("ADD.Q R1, R2").data,
        f"{_slot(3, 0x3000, 0x3001, X | U)} R1 = 0x0000000000000011; R2 = 0x0000000000000022;",
        "(R2, PC)",
        "(bits(64), bits(64))",
    )
    assert tree.evaluate(scenario, "scenario()") == "(0x0000000000000033, 0x0000000000003002)"


def test_a_store_with_a_byte_in_the_range_raises_memory_write_watchpoint(
    shared_tree: Any, assembler: Assembler
) -> None:
    # The chapter's example: slot 2 watches user-domain writes to [0x1000, 0x1008); a 4-byte user-mode store to 0x1006
    # writes 0x1006 and 0x1007 in the range. The user-origin entry puts the payload at SP, and the store writes nothing.
    tree = shared_tree(["add"])
    scenario = stepped(
        assembler.assemble("ADD.L R1, [R3 + 0]").data,
        f"{_WATCHPOINT} R1 = 0x0000000000000001; R3 = 0x0000000000001006;"
        f" {store(0x1006, bytes([0x10, 0x20, 0x30, 0x40]))}",
        "(UINFO[EVENT_CODE] == event_code(MEMORY_WRITE_WATCHPOINT), emulator_read(64, SP, 8),"
        " emulator_read(64, SP + 0x0000000000000008, 8), emulator_read(64, SP + 0x0000000000000010, 8),"
        " emulator_read(64, 0x0000000000001006, 4))",
        "(bool, bits(64), bits(64), bits(64), bits(32))",
        user=True,
    )
    code = _watchpoint_code(2, 4, 0, 1)
    expected = f"(true, 0x{code:016X}, 0x0000000000001006, 0x0000000000001006, 0x40302010)"
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("line", "address"),
    [
        ("ADD.L R1, [R3 + 0]", 0x1008),  # a store after the range
        ("ADD.L [R3 + 0], R1", 0x1004),  # a load in the range of a write watchpoint
    ],
)
def test_an_access_outside_the_range_or_of_another_kind_does_not_match(
    shared_tree: Any, assembler: Assembler, line: str, address: int
) -> None:
    tree = shared_tree(["add"])
    code = assembler.assemble(line).data
    scenario = stepped(
        code, f"{_WATCHPOINT} R1 = 0x0000000000000001; R3 = 0x{address:016X};", "PC", "bits(64)", user=True
    )
    assert tree.evaluate(scenario, "scenario()") == "0x0000000000003004"


def test_a_load_reports_its_effective_and_linear_address(shared_tree: Any, assembler: Assembler) -> None:
    # DS is a translated window from base 0x10000: the effective address 0x20 has the linear address 0x10020. The
    # source is the only EA operand of the form, so its memory-operand number is 0.
    tree = shared_tree(["add"])
    scenario = stepped(
        assembler.assemble("ADD.Q [R3 + 0], R1").data,
        f"{_slot(1, 0x20, 0x28, R | S)} DS = Mk_SEGMENT_value(0x0000000000013FFE); R3 = 0x0000000000000020;",
        f"({frame_is('MEMORY_READ_WATCHPOINT')}, {frame_slot(0)}, {frame_slot(1)}, {frame_slot(2)})",
        "(bool, bits(64), bits(64), bits(64))",
    )
    code = _watchpoint_code(1, 8, 0, 0)
    assert tree.evaluate(scenario, "scenario()") == f"(true, 0x{code:016X}, 0x0000000000000020, 0x0000000000010020)"


@pytest.mark.parametrize(
    ("config", "address", "event", "operand"),
    [
        (R | S, 0x1000, "MEMORY_READ_WATCHPOINT", 0),  # the source, first in syntax order
        (W | S, 0x2000, "MEMORY_WRITE_WATCHPOINT", 1),  # the destination
    ],
)
def test_the_operand_of_a_watchpoint_counts_the_memory_operands_in_syntax_order(
    shared_tree: Any, assembler: Assembler, config: int, address: int, event: str, operand: int
) -> None:
    # Two EA operands, each with a one-byte displacement.
    tree = shared_tree(["mov"])
    scenario = stepped(
        assembler.assemble("MOV.Q [R1 + 0], [R2 + 0]").data,
        f"{_slot(1, address, address + 8, config)} R1 = 0x0000000000001000; R2 = 0x0000000000002000;",
        f"({frame_is(event)}, {frame_slot(0)})",
        "(bool, bits(64))",
    )
    assert tree.evaluate(scenario, "scenario()") == f"(true, 0x{_watchpoint_code(1, 8, operand, 0):016X})"


def test_the_lowest_numbered_matching_slot_raises_the_event(shared_tree: Any, assembler: Assembler) -> None:
    # Slot 3 is written after slot 1.
    tree = shared_tree(["add"])
    scenario = stepped(
        assembler.assemble("ADD.L R1, [R3 + 0]").data,
        f"{_slot(1, 0x1004, 0x1005, W | S)} {_slot(3, 0x1000, 0x2000, W | S)} R3 = 0x0000000000001004;",
        f"({frame_is('MEMORY_WRITE_WATCHPOINT')}, {frame_slot(0)})",
        "(bool, bits(64))",
    )
    assert tree.evaluate(scenario, "scenario()") == f"(true, 0x{_watchpoint_code(1, 4, 0, 0):016X})"


def test_an_event_of_an_access_check_comes_before_a_trigger_event(shared_tree: Any, assembler: Assembler) -> None:
    # The instruction matches an execution slot, and DS covers no offset.
    tree = shared_tree(["add"])
    scenario = stepped(
        assembler.assemble("ADD.L R1, [R3 + 0]").data,
        f"{_slot(0, 0x3000, 0x3001, X | S)} DS = Mk_SEGMENT_value(sail_zeros(64));",
        frame_is("SEGMENT_BOUNDS_VIOLATION"),
        "bool",
    )
    assert tree.evaluate(scenario, "scenario()") == "true"


def test_a_matching_stack_write_leaves_sp_and_pc_unchanged(shared_tree: Any, assembler: Assembler) -> None:
    # CALL to 0x3010 at 0x3000 writes the continuation to the 8 bytes below SP, an implicit access.
    tree = shared_tree(["call"])
    scenario = stepped(
        assembler.assemble("CALL 0x3010", address=0x3000).data,
        _slot(2, 0x87FF8, 0x88000, W | S),
        f"({frame_is('MEMORY_WRITE_WATCHPOINT')}, {frame_slot(0)}, {FRAME_HEADER}.SAVED_SP, {FRAME_HEADER}.SAVED_PC)",
        "(bool, bits(64), bits(64), bits(64))",
    )
    code = _watchpoint_code(2, 8, 0xFF, 0)
    assert tree.evaluate(scenario, "scenario()") == f"(true, 0x{code:016X}, 0x0000000000088000, 0x0000000000003000)"


def test_the_frame_of_an_event_entry_does_not_match(shared_tree: Any, assembler: Assembler) -> None:
    # Slot 1 watches the stack where the entry writes the frame of the execution breakpoint of slot 2.
    tree = shared_tree(["add"])
    scenario = stepped(
        assembler.assemble("ADD.Q R1, R2").data,
        f"{_slot(1, 0x80000, 0x88000, W | S)} {_slot(2, 0x3000, 0x3001, X | S)}",
        f"({frame_is('EXECUTION_BREAKPOINT')}, {frame_slot(0)}, shutdown)",
        "(bool, bits(64), bool)",
    )
    assert tree.evaluate(scenario, "scenario()") == "(true, 0x0000000000000002, false)"


@pytest.mark.parametrize(
    ("access", "matches"),
    [
        ("let _ : bits(8) = read_memory(implicit_location(ref DS, 0x0000000000001000))", "true"),
        ("maintain_cache(CACHE_INVALIDATE_DATA, implicit_location(ref DS, 0x0000000000001000))", "false"),
        ("wake_monitor(implicit_location(ref DS, 0x0000000000001000))", "false"),
    ],
)
def test_only_an_access_that_the_instruction_makes_matches(shared_tree: Any, access: str, matches: str) -> None:
    # During the evaluation of the triggers, a load records a match; a cache-maintenance operation and the address
    # that WAKE resolves make no access.
    tree = shared_tree(["wrcr"])
    body = f"""
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          platform_device_base = sail_zeros(64);
          platform_device_limit = sail_zeros(64);
          maintenance_granule_bytes = 64;
          STATUS = [Mk_STATUS_value(0x0000) with PM = 0b1];
          DS = Mk_SEGMENT_value(0x0000000000003FFE);
          {_slot(0, 0x1000, 0x1001, R | W | S)}
          trigger_trial = true;
          {access};
          is_some(trigger_found)
    """
    assert _run(tree, "bool", body) == matches


def test_an_iteration_that_matches_keeps_the_iterations_before_it(shared_tree: Any, assembler: Assembler) -> None:
    # REP R2, (ADD.L [R3++], R1): the third iteration reads 0x1008, in the range of slot 1. Two iterations add 1 and 2
    # and leave the counter 3; the event saves the address of the REP.
    tree = shared_tree(["repcc", "add"])
    scenario = stepped(
        assembler.assemble("REP R2, (ADD.L [R3++], R1)").data,
        f"""{_slot(1, 0x1008, 0x100C, R | S)}
          REPEAT_CONTROL = Mk_REPEAT_CONTROL_value(sail_zeros(64));
          {store(0x1000, bytes([1, 0, 0, 0, 2, 0, 0, 0, 3, 0, 0, 0]))}
          R1 = 0x0000000000000000; R2 = 0x0000000000000005; R3 = 0x0000000000001000;""",
        f"({frame_is('MEMORY_READ_WATCHPOINT')}, {FRAME_HEADER}.SAVED_PC, R1, R2, R3)",
        "(bool, bits(64), bits(64), bits(64), bits(64))",
        steps=4,
    )
    expected = "(true, 0x0000000000003000, 0x0000000000000003, 0x0000000000000003, 0x0000000000001008)"
    assert tree.evaluate(scenario, "scenario()") == expected


def test_the_address_of_a_rep_matches_when_the_repeat_starts(shared_tree: Any, assembler: Assembler) -> None:
    tree = shared_tree(["repcc", "add"])
    scenario = stepped(
        assembler.assemble("REP R2, (ADD.L [R3++], R1)").data,
        f"""{_slot(0, 0x3000, 0x3001, X | S)}
          REPEAT_CONTROL = Mk_REPEAT_CONTROL_value(sail_zeros(64));
          R2 = 0x0000000000000005; R3 = 0x0000000000001000;""",
        f"({frame_is('EXECUTION_BREAKPOINT')}, {FRAME_HEADER}.SAVED_PC, R2, REPEAT_CONTROL[ACTIVE])",
        "(bool, bits(64), bits(64), bits(1))",
    )
    assert tree.evaluate(scenario, "scenario()") == "(true, 0x0000000000003000, 0x0000000000000005, 0b0)"


def test_a_gather_element_that_matches_keeps_the_elements_before_it(shared_tree: Any, assembler: Assembler) -> None:
    # VGATHER.Q of elements 0 and 1 at 0x5000 and 0x5008: the first execution completes element 0, and the second
    # matches the read watchpoint of element 1.
    tree = shared_tree(["vgather"])
    scenario = stepped(
        assembler.assemble("VGATHER.Q P0, P1, [R1 + R2], V1").data,
        f"""{_slot(1, 0x5008, 0x5010, R | S)}
          max_vlen_log2_quadwords = 1;
          VSTATUS = Mk_VSTATUS_value(0x0001);
          VECTOR_STATE_MODIFIED = 0b0;
          P0 = sail_zero_extend(0x0101, sizeof(PREDICATE_width));
          P1 = sail_zeros(sizeof(PREDICATE_width));
          V1 = sail_zeros(sizeof(VECTOR_width));
          R1 = 0x0000000000005000; R2 = 0x0000000000000008;
          {store(0x5000, bytes(range(16)))}""",
        f"({frame_is('MEMORY_READ_WATCHPOINT')}, {FRAME_HEADER}.SAVED_PC, P1[15 .. 0], V1[127 .. 0])",
        "(bool, bits(64), bits(16), bits(128))",
        steps=2,
    )
    expected = "(true, 0x0000000000003000, 0x0001, 0x00000000000000000706050403020100)"
    assert tree.evaluate(scenario, "scenario()") == expected


# The trace unit: STATUS.RF and STATUS.TF.


def _with_status(fields: str) -> str:
    """Sail that sets fields of STATUS in supervisor mode."""
    return f"STATUS = [Mk_STATUS_value(0x0000) with PM = 0b1, {fields}];"


def test_a_trace_unit_with_rf_raises_no_trigger_and_clears_rf(shared_tree: Any, assembler: Assembler) -> None:
    # The instruction at 0x3000 commits without the event of slot 3; executed again, it raises it.
    tree = shared_tree(["add"])
    scenario = stepped(
        assembler.assemble("ADD.Q R1, R2").data,
        f"{_slot(3, 0x3000, 0x3001, X | S)} {_with_status('RF = 0b1')}"
        " R1 = 0x0000000000000011; R2 = 0x0000000000000022;",
        f"""let after = (R2, STATUS[RF]);
          PC = 0x0000000000003000;
          step();
          (after, {frame_is("EXECUTION_BREAKPOINT")}, {FRAME_HEADER}.SAVED_PC)""",
        "((bits(64), bits(1)), bool, bits(64))",
    )
    assert tree.evaluate(scenario, "scenario()") == "((0x0000000000000033, 0b0), true, 0x0000000000003000)"


def test_an_event_before_the_commit_keeps_rf(shared_tree: Any, assembler: Assembler) -> None:
    tree = shared_tree(["add"])
    scenario = stepped(
        assembler.assemble("ADD.L R1, [R3 + 0]").data,
        f"{_with_status('RF = 0b1')} DS = Mk_SEGMENT_value(sail_zeros(64));",
        f"({frame_is('SEGMENT_BOUNDS_VIOLATION')}, {_SAVED_RF}, STATUS[RF])",
        "(bool, bits(1), bits(1))",
    )
    assert tree.evaluate(scenario, "scenario()") == "(true, 0b1, 0b0)"


def test_the_first_iteration_shares_the_trace_unit_of_the_start_of_the_repeat(
    shared_tree: Any, assembler: Assembler
) -> None:
    # With RF 1 at the REP, the first iteration raises no event of slot 0 on the body at 0x3003 and clears RF; the
    # second iteration raises it.
    tree = shared_tree(["repcc", "add"])
    scenario = stepped(
        assembler.assemble("REP R2, (ADD.L [R3++], R1)").data,
        f"""{_slot(0, 0x3003, 0x3004, X | S)} {_with_status("RF = 0b1")}
          REPEAT_CONTROL = Mk_REPEAT_CONTROL_value(sail_zeros(64));
          {store(0x1000, bytes([1, 0, 0, 0, 2, 0, 0, 0]))}
          R1 = 0x0000000000000000; R2 = 0x0000000000000005; R3 = 0x0000000000001000;""",
        f"({frame_is('EXECUTION_BREAKPOINT')}, {FRAME_HEADER}.SAVED_PC, R1, {_SAVED_RF})",
        "(bool, bits(64), bits(64), bits(1))",
        steps=3,
    )
    assert tree.evaluate(scenario, "scenario()") == "(true, 0x0000000000003000, 0x0000000000000001, 0b1)"


def test_a_trace_unit_with_tf_raises_single_step_after_it_commits(shared_tree: Any, assembler: Assembler) -> None:
    # The saved PC is the next instruction, and the handler runs with TF 0.
    tree = shared_tree(["add"])
    scenario = stepped(
        assembler.assemble("ADD.Q R1, R2").data,
        f"{_with_status('TF = 0b1')} R1 = 0x0000000000000011; R2 = 0x0000000000000022;",
        f"({frame_is('SINGLE_STEP')}, {FRAME_HEADER}.SAVED_PC, R2, STATUS[TF])",
        "(bool, bits(64), bits(64), bits(1))",
    )
    assert tree.evaluate(scenario, "scenario()") == "(true, 0x0000000000003002, 0x0000000000000033, 0b0)"


def test_the_instruction_after_wrstatus_sets_tf_raises_single_step(shared_tree: Any, assembler: Assembler) -> None:
    # WRSTATUS at 0x3000 samples TF 0; ADD at 0x3003 samples TF 1.
    tree = shared_tree(["wrstatus", "add"])
    scenario = stepped(
        assembler.assemble("WRSTATUS R1").data + assembler.assemble("ADD.Q R1, R2").data,
        "R1 = sail_zero_extend([STATUS with TF = 0b1].bits, 64);",
        f"""let after = (PC, STATUS[TF]);
          step();
          (after, {frame_is("SINGLE_STEP")}, {FRAME_HEADER}.SAVED_PC)""",
        "((bits(64), bits(1)), bool, bits(64))",
    )
    assert tree.evaluate(scenario, "scenario()") == "((0x0000000000003003, 0b1), true, 0x0000000000003005)"


def test_single_step_comes_before_an_nmi_that_is_pending_after_the_instruction(
    shared_tree: Any, assembler: Assembler
) -> None:
    # The Event Priority section's example: the NMI enters at the boundary before the first instruction of the
    # SINGLE_STEP handler at EPC.
    tree = shared_tree(["add"])
    scenario = stepped(
        assembler.assemble("ADD.Q R1, R2").data,
        _with_status("TF = 0b1"),
        f"""let single_step = {frame_is("SINGLE_STEP")};
          nmi_posted = true;
          nmi_selector = 0x000002;
          step();
          (single_step, {FRAME_HEADER}.SAVED_PC)""",
        "(bool, bits(64))",
    )
    assert tree.evaluate(scenario, "scenario()") == "(true, 0x0000000000001000)"


def test_each_iteration_is_one_trace_unit_for_single_step(shared_tree: Any, assembler: Assembler) -> None:
    # The start of the repeat raises no SINGLE_STEP; the first iteration does, with the address of the REP while the
    # repeat goes on.
    tree = shared_tree(["repcc", "add"])
    scenario = stepped(
        assembler.assemble("REP R2, (ADD.L [R3++], R1)").data,
        f"""{_with_status("TF = 0b1")}
          REPEAT_CONTROL = Mk_REPEAT_CONTROL_value(sail_zeros(64));
          R1 = 0x0000000000000000; R2 = 0x0000000000000005; R3 = 0x0000000000001000;""",
        f"""let after = (PC, REPEAT_CONTROL[ACTIVE]);
          step();
          (after, {frame_is("SINGLE_STEP")}, {FRAME_HEADER}.SAVED_PC, R2)""",
        "((bits(64), bits(1)), bool, bits(64), bits(64))",
    )
    expected = "((0x0000000000003003, 0b1), true, 0x0000000000003000, 0x0000000000000004)"
    assert tree.evaluate(scenario, "scenario()") == expected


def test_a_trace_unit_that_ends_in_an_event_raises_no_single_step(shared_tree: Any, assembler: Assembler) -> None:
    tree = shared_tree(["add"])
    scenario = stepped(
        assembler.assemble("ADD.L R1, [R3 + 0]").data,
        f"{_with_status('TF = 0b1')} DS = Mk_SEGMENT_value(sail_zeros(64));",
        f"({frame_is('SEGMENT_BOUNDS_VIOLATION')}, {FRAME_HEADER}.SAVED_SP)",
        "(bool, bits(64))",
    )
    # The frame at SP is the only one: its saved SP is the SP before the instruction.
    assert tree.evaluate(scenario, "scenario()") == "(true, 0x0000000000088000)"


def test_bkpt_commits_its_trace_unit_and_clears_rf(shared_tree: Any, assembler: Assembler) -> None:
    # U-273: BKPT completes, so a sampled RF of 1 is cleared before the entry saves STATUS, and no SINGLE_STEP follows.
    tree = shared_tree(["bkpt"])
    scenario = stepped(
        assembler.assemble("BKPT").data,
        _with_status("RF = 0b1, TF = 0b1"),
        f"({frame_is('EXPLICIT_BREAKPOINT')}, {FRAME_HEADER}.SAVED_PC, {_SAVED_RF})",
        "(bool, bits(64), bits(1))",
    )
    assert tree.evaluate(scenario, "scenario()") == "(true, 0x0000000000003001, 0b0)"


def test_the_entry_of_single_step_after_halt_ends_the_halted_state(shared_tree: Any, assembler: Assembler) -> None:
    # U-274: the SINGLE_STEP handler at EPC runs at once; the saved PC is the instruction after HALT.
    tree = shared_tree(["halt"])
    scenario = stepped(
        assembler.assemble("HALT").data,
        _with_status("TF = 0b1"),
        f"({frame_is('SINGLE_STEP')}, {FRAME_HEADER}.SAVED_PC, halted, PC)",
        "(bool, bits(64), bool, bits(64))",
    )
    assert tree.evaluate(scenario, "scenario()") == "(true, 0x0000000000003002, false, 0x0000000000001000)"


# The events that come after the trigger events (U-272) and the effects of the evaluation.


def test_the_execution_breakpoint_of_bkpt_comes_before_explicit_breakpoint(
    shared_tree: Any, assembler: Assembler
) -> None:
    # BKPT raises EXPLICIT_BREAKPOINT after it completes, so the match of its address raises its event first.
    tree = shared_tree(["bkpt"])
    scenario = stepped(
        assembler.assemble("BKPT").data,
        _slot(3, 0x3000, 0x3001, X | S),
        f"({frame_is('EXECUTION_BREAKPOINT')}, {FRAME_HEADER}.SAVED_PC)",
        "(bool, bits(64))",
    )
    assert tree.evaluate(scenario, "scenario()") == "(true, 0x0000000000003000)"


def test_an_enabled_floating_point_cause_raises_no_event_during_the_evaluation(shared_tree: Any) -> None:
    # The evaluation goes on past the exception check to the accesses after it.
    tree = shared_tree(["wrcr"])
    body = f"""
          FSTATUS = [Mk_FSTATUS_value(sail_zeros(16)) with NX_EN = 0b1];
          trigger_trial = true;
          {_caught("fp_signal_causes({no_causes with NX = true});")}
    """
    assert _run(tree, "event", body) == "SINGLE_STEP"


def test_an_mmio_load_during_the_evaluation_does_not_reach_the_device(shared_tree: Any) -> None:
    # Without paging, 0x9000 is a device address, so the load is MMIO; the device holds 0x55.
    tree = shared_tree(["wrcr"])
    body = f"""
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          platform_device_base = 0x0000000000009000;
          platform_device_limit = 0x000000000000A000;
          STATUS = [Mk_STATUS_value(0x0000) with PM = 0b1];
          DS = Mk_SEGMENT_value(0x0000000000003FFE);
          {store(0x9000, bytes([0x55]))}
          trigger_trial = true;
          read_memory(8, implicit_location(ref DS, 0x0000000000009000))
    """
    assert _run(tree, "bits(8)", body) == "0x00"


def test_a_gather_is_one_trace_unit_for_single_step(shared_tree: Any, assembler: Assembler) -> None:
    # Two executions complete elements 0 and 1; SINGLE_STEP follows the second with the next instruction as saved PC.
    tree = shared_tree(["vgather"])
    vgather = assembler.assemble("VGATHER.Q P0, P1, [R1 + R2], V1").data
    scenario = stepped(
        vgather,
        f"""{_with_status("TF = 0b1")}
          max_vlen_log2_quadwords = 1;
          VSTATUS = Mk_VSTATUS_value(0x0001);
          P0 = sail_zero_extend(0x0101, sizeof(PREDICATE_width));
          P1 = sail_zeros(sizeof(PREDICATE_width));
          V1 = sail_zeros(sizeof(VECTOR_width));
          R1 = 0x0000000000005000; R2 = 0x0000000000000008;
          {store(0x5000, bytes(range(16)))}""",
        f"({frame_is('SINGLE_STEP')}, {FRAME_HEADER}.SAVED_PC, {FRAME_HEADER}.SAVED_SP, P1[15 .. 0])",
        "(bool, bits(64), bits(64), bits(16))",
        steps=2,
    )
    saved_pc = 0x3000 + len(vgather)
    assert tree.evaluate(scenario, "scenario()") == f"(true, 0x{saved_pc:016X}, 0x0000000000088000, 0x0101)"


def test_the_delivery_failure_of_a_trigger_event_saves_rf(shared_tree: Any, assembler: Assembler) -> None:
    # SS covers no offset, so the frame of the execution breakpoint fails and the delivery failure enters on DSS:DSP.
    tree = shared_tree(["add"])
    scenario = stepped(
        assembler.assemble("ADD.Q R1, R2").data,
        f"""{_slot(3, 0x3000, 0x3001, X | S)}
          SS = Mk_SEGMENT_value(sail_zeros(64));
          DSS = Mk_SEGMENT_value(0x0000000000003FFE);
          DSP = 0x0000000000070000;""",
        f"({frame_is('EVENT_FRAME_ADDRESS_FAILURE')}, {_SAVED_RF})",
        "(bool, bits(1))",
    )
    assert tree.evaluate(scenario, "scenario()") == "(true, 0b1)"
