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


def test_cfissave_and_cfisrestore_move_the_key_through_the_record(make_tree: Any) -> None:
    # CFI supervisor-state record: LKL in the slot at the record address, LKH in the next. CFISRESTORE replaces both.
    tree = make_tree(["cfissave", "cfisrestore"])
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


def test_cfisrestore_accepts_the_all_zero_key(make_tree: Any) -> None:
    # CFISRESTORE: the all-zero value is valid and disables CFI.
    tree = make_tree(["cfisrestore"])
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
    make_tree: Any, setup: str, expected: str
) -> None:
    tree = make_tree(["fpcall", "pret"])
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
def test_plret_authenticates_the_record_that_plcall_writes(make_tree: Any, between: str, expected: str) -> None:
    tree = make_tree(["plcall", "plret"])
    assert tree.evaluate(_long(between), "scenario()") == expected


@pytest.mark.parametrize(
    "call",
    [
        "PLCALL(GENERAL(ref R2), GENERAL(ref R3))",
        "PLRET()",
    ],
)
def test_the_long_protected_transfers_need_a_nonzero_key(make_tree: Any, call: str) -> None:
    # While the CFI key is zero, the event comes before any access to an operand or the stack.
    tree = make_tree(["plcall", "plret"])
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


def test_plret_with_a_resident_continuation_raises_invalid_control_transition(make_tree: Any) -> None:
    tree = make_tree(["plret"])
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
    make_tree: Any, offset: str, expected: str
) -> None:
    tree = make_tree(["wait", "wake"])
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
