"""Sail scenarios of the debug triggers: the trigger slots through DTRSEL and DTRDATA, as the Debug Events and Triggers
chapter and the descriptions of DTRSEL and DTRDATA give them.
"""

from __future__ import annotations

from typing import Any

import pytest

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
    return f"try {{ {statements} SINGLE_STEP }} catch {{ Event(e) => e }}"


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
