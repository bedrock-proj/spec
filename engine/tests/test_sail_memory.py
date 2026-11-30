"""The Sail of the base memory instructions: fences, atomics and exchanges, against what their descriptions and
the Memory Model chapter give.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from sail_scenarios import PAGED, reference_of

# Leaves of the PAGED mapping of 0x800000 (PFN 0x200, P 1): AM in bits 4..2, U in bit 5.
_RW_USER = "0x000000000080002D"
_R_USER = "0x0000000000800021"
_W_USER = "0x0000000000800025"
_RW_SUPERVISOR = "0x000000000080000D"

_FLAT = """
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          DS = Mk_SEGMENT_value(0x0000000000003FFE);
"""


@pytest.mark.parametrize(
    ("member", "path", "body"),
    [
        ("afence", "isa/instructions/AFENCE", "fence(FENCE_ALL)"),
        ("wfence", "isa/instructions/WFENCE", "fence(FENCE_WRITE)"),
        ("specfence", "isa/instructions/SPECFENCE", "fence(FENCE_SPECULATION)"),
    ],
)
def test_a_fence_is_one_named_event(make_tree: Any, tmp_path: Path, member: str, path: str, body: str) -> None:
    # memory-system-effects (U-244): the body of a fence is one event.
    tree = make_tree([member])
    assert reference_of(tree, tmp_path).operations[path].body == body


@pytest.mark.parametrize("call", ["AFENCE()", "WFENCE()", "SPECFENCE()"])
def test_a_fence_changes_no_register_flag_or_memory_value(make_tree: Any, call: str) -> None:
    tree = make_tree(["afence", "wfence", "specfence"])
    scenario = f"""
        val scenario : unit -> bool
        function scenario() = {{
          R1 = 0x0000000000000011;
          FLAGS = Mk_FLAGS_value(0x0005);
          let _ = emulator_write(64, 0x0000000000002000, 8, 0x0102030405060708);
          {call};
          R1 == 0x0000000000000011 & FLAGS.bits == 0x0005
          & emulator_read(64, 0x0000000000002000, 8) == 0x0102030405060708
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == "true"


@pytest.mark.parametrize(
    ("member", "old", "value", "stored"),
    [
        ("FETCHSUB", "0x05", "0x03", "0x02"),
        ("FETCHSUB", "0x00", "0x01", "0xFF"),
        ("FETCHAND", "0x0F", "0x3C", "0x0C"),
        ("FETCHOR", "0x0F", "0x30", "0x3F"),
        ("FETCHXCHG", "0x0F", "0x30", "0x30"),
        # The B value 0x80 is -128 signed and 128 unsigned.
        ("FETCHMAXS", "0x80", "0x01", "0x01"),
        ("FETCHMAXU", "0x80", "0x01", "0x80"),
        ("FETCHMINS", "0x80", "0x01", "0x80"),
        ("FETCHMINU", "0x80", "0x01", "0x01"),
    ],
)
def test_an_atomic_fetch_returns_the_old_value_and_stores_its_result(
    make_tree: Any, member: str, old: str, value: str, stored: str
) -> None:
    # The value register receives the old B memory value zero-extended; the byte above it does not change.
    tree = make_tree([member.lower()])
    scenario = f"""
        val scenario : unit -> (bits(16), bits(64))
        function scenario() = {{
          {_FLAT}
          let _ = emulator_write(64, 0x0000000000002000, 2, 0xAA{old[2:]});
          R1 = 0xFFFFFFFFFFFFFF{value[2:]};
          {member}(8, MEMORY_ORDER_SEQCST, GENERAL(ref R1), struct {{segment = ref DS, offset = 0x0000000000002000}});
          (emulator_read(64, 0x0000000000002000, 2), R1)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == f"(0xAA{stored[2:]}, 0x00000000000000{old[2:]})"


@pytest.mark.parametrize(
    ("leaf", "offset", "expected"),
    [
        (_RW_USER, "0x0000000000812340", "(SINGLE_STEP, 0x0000000000000009, 0x0000000000000005)"),
        # An atomic operation needs read and write permission and natural alignment; a failed check changes neither
        # memory nor the value register.
        (_R_USER, "0x0000000000812340", "(PAGE_PERMISSION_VIOLATION, 0x0000000000000005, 0x0000000000000009)"),
        (_RW_USER, "0x0000000000812342", "(ALIGNMENT_FAULT, 0x0000000000000005, 0x0000000000000009)"),
    ],
)
def test_fetchxchg_stores_the_value_only_after_the_checks_of_the_atomic_access(
    make_tree: Any, leaf: str, offset: str, expected: str
) -> None:
    tree = make_tree(["fetchxchg"])
    scenario = (
        PAGED
        + f"""
        val scenario : unit -> (event, bits(64), bits(64))
        function scenario() = {{
          paged({leaf});
          let _ = emulator_write(64, 0x0000000000812340, 8, 0x0000000000000005);
          R1 = 0x0000000000000009;
          let raised : event = try {{
            FETCHXCHG(32, MEMORY_ORDER_RELAXED, GENERAL(ref R1), struct {{segment = ref DS, offset = {offset}}});
            SINGLE_STEP
          }} catch {{ Event(found) => found }};
          (raised, emulator_read(64, 0x0000000000812340, 8), R1)
        }}
    """
    )
    assert tree.evaluate(scenario, "scenario()") == expected


def _cmpxchgp(expected_high: str, offset: str) -> str:
    return f"""
        val scenario : unit -> (event, bits(16), bits(64), bits(64), bits(64), bits(64))
        function scenario() = {{
          {_FLAT}
          FLAGS = Mk_FLAGS_value(0x0007);
          let _ = emulator_write(64, 0x0000000000002000, 8, 0x1111111111111111);
          let _ = emulator_write(64, 0x0000000000002008, 8, 0x2222222222222222);
          let _ = emulator_write(64, 0x0000000000002010, 8, 0x1111111111111111);
          R2 = 0x1111111111111111;
          R3 = {expected_high};
          R4 = 0x3333333333333333;
          R5 = 0x4444444444444444;
          let raised : event = try {{
            CMPXCHGP(MEMORY_ORDER_SEQCST, GENERAL_PAIR((ref R2, ref R3)), GENERAL_PAIR((ref R4, ref R5)),
                     struct {{segment = ref DS, offset = {offset}}});
            SINGLE_STEP
          }} catch {{ Event(found) => found }};
          (raised, FLAGS.bits, emulator_read(64, 0x0000000000002000, 8), emulator_read(64, 0x0000000000002008, 8),
           R2, R3)
        }}
    """


@pytest.mark.parametrize(
    ("expected_high", "offset", "result"),
    [
        # Both halves equal: the desired pair is stored, Z is 1 and N, C and V are 0, and expected takes the old value.
        (
            "0x2222222222222222",
            "0x0000000000002000",
            "(SINGLE_STEP, 0x0008, 0x3333333333333333, 0x4444444444444444, 0x1111111111111111, 0x2222222222222222)",
        ),
        # The high half differs: memory does not change, Z is 0 and expected takes the observed value.
        (
            "0x5555555555555555",
            "0x0000000000002000",
            "(SINGLE_STEP, 0x0000, 0x1111111111111111, 0x2222222222222222, 0x1111111111111111, 0x2222222222222222)",
        ),
        # A 16-byte operand at an offset that is not a multiple of 16 changes no register, flag or memory value.
        (
            "0x2222222222222222",
            "0x0000000000002008",
            "(ALIGNMENT_FAULT, 0x0007, 0x1111111111111111, 0x2222222222222222, 0x1111111111111111, 0x2222222222222222)",
        ),
    ],
)
def test_cmpxchgp_compares_and_exchanges_one_16_byte_value(
    make_tree: Any, expected_high: str, offset: str, result: str
) -> None:
    tree = make_tree(["cmpxchgp"])
    assert tree.evaluate(_cmpxchgp(expected_high, offset), "scenario()") == result


_XCHG = (
    PAGED
    + """
    val exchange : (bits(64), int) -> (event, bits(64), bits(64))
    function exchange(leaf, form) = {
      paged(leaf);
      let location : address = struct {segment = ref DS, offset = 0x0000000000812340};
      R1 = 0x00000000000000AA;
      R2 = 0x00000000000000BB;
      let raised : event = try {
        if form == 0 then XCHG(64, GENERAL(ref R1), GENERAL(ref R2))
        else if form == 1 then XCHG(64, GENERAL(ref R1), Memory(location))
        else XCHG(64, Memory(location), GENERAL(ref R1));
        SINGLE_STEP
      } catch { Event(found) => found };
      (raised, R1, if form == 0 then R2 else emulator_read(64, 0x0000000000812340, 8))
    }
"""
)


@pytest.mark.parametrize(
    ("leaf", "form", "expected"),
    [
        (_RW_USER, 0, "(SINGLE_STEP, 0x00000000000000BB, 0x00000000000000AA)"),
        (_RW_USER, 1, "(SINGLE_STEP, 0x0102030405060708, 0x00000000000000AA)"),
        (_RW_USER, 2, "(SINGLE_STEP, 0x0102030405060708, 0x00000000000000AA)"),
        # The load passes and the store fails on a read-only leaf: XCHG commits neither destination, in either order of
        # its operands.
        (_R_USER, 1, "(PAGE_PERMISSION_VIOLATION, 0x00000000000000AA, 0x0102030405060708)"),
        (_R_USER, 2, "(PAGE_PERMISSION_VIOLATION, 0x00000000000000AA, 0x0102030405060708)"),
    ],
)
def test_xchg_exchanges_its_operands_and_commits_both_destinations_together(
    make_tree: Any, leaf: str, form: int, expected: str
) -> None:
    tree = make_tree(["xchg"])
    assert tree.evaluate(_XCHG, f"exchange({leaf}, {form})") == expected
