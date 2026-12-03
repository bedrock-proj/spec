"""Sail scenarios of the payload of an event: the page error code, FAULT_EA and FAULT_LINEAR of an access, and the
floating-point exception error code, as the declarations of the event frame and the error codes and the Events chapter
give them.
"""

from __future__ import annotations

from typing import Any

import pytest
from sail_scenarios import FRAME_HEADER, PAGED, frame_is, frame_slot, stepped

from bedrock.statement.assemble import Assembler

# The page error code values: ACCESS NONE, READ, WRITE, EXECUTE; ACCESS_SIZE UNAVAILABLE, B, W, L, Q.
NONE, READ, WRITE, EXECUTE = 0, 1, 2, 3
UNAVAILABLE, L, Q = 0, 3, 4
IMPLICIT = 0xFF


def _page_code(
    access: int, size: int, *, level: int = 0, operand: int = IMPLICIT, atomic: int = 0, linear: int = 1
) -> int:
    """The page error code of a supervisor access: ACCESS, ATOMIC, WALK_LEVEL, OPERAND, FAULT_EA_VALID,
    FAULT_LINEAR_VALID and ACCESS_SIZE."""
    return access << 8 | atomic << 11 | level << 12 | operand << 16 | 1 << 24 | linear << 25 | size << 27


def _access(setup: str, call: str) -> str:
    """A scenario in supervisor mode with DS over every offset and paging disabled: setup, then call. It gives the
    event of call with its ERROR_CODE, FAULT_EA and FAULT_LINEAR.
    """
    return (
        PAGED
        + f"""
        val scenario : unit -> (event, bits(64), bits(64), bits(64))
        function scenario() = {{
          pabits = 40;
          platform_device_base = sail_zeros(64);
          platform_device_limit = sail_zeros(64);
          PTCR = Mk_PTCR_value(sail_zeros(64));
          STATUS = [Mk_STATUS_value(0x0000) with PM = 0b1];
          DS = Mk_SEGMENT_value(0x0000000000003FFE);
          CS = Mk_SEGMENT_value(0x0000000000003FFE);
          {setup}
          try {{
            {call};
            (SINGLE_STEP, sail_zeros(64), sail_zeros(64), sail_zeros(64))
          }} catch {{
            Event(raised, payload) => (raised, payload.ERROR_CODE, payload.FAULT_EA, payload.FAULT_LINEAR)
          }}
        }}
    """
    )


def _result(event: str, code: int, ea: int, linear: int) -> str:
    return f"({event}, 0x{code:016X}, 0x{ea:016X}, 0x{linear:016X})"


_READ_L = "let _ : bits(32) = read_memory(implicit_location(ref DS, {address}))"
# DS as a translated window from base 0x800000: the effective address 0x12340 has the linear address 0x812340.
_WINDOW = "DS = Mk_SEGMENT_value(0x0000000000803FFE);"


def test_a_basic_event_has_no_payload_slot(shared_tree: Any, assembler: Assembler) -> None:
    # WRCR R1 to the unassigned selector 0x7FFF: the BASIC frame is the header alone, 8 slots of 8 bytes.
    tree = shared_tree(["wrcr"])
    scenario = stepped(
        assembler.assemble("WRCR R1, 0x7FFF").data,
        "",
        f"({frame_is('INVALID_CONTROL_SELECTOR')},"
        f" unsigned(Mk_FRAME_FRAME_CONTROL({FRAME_HEADER}.FRAME_CONTROL)[FRAME_SIZE]))",
        "(bool, int)",
    )
    assert tree.evaluate(scenario, "scenario()") == "(true, 8)"


def test_the_frame_holds_the_page_payload_of_an_explicit_operand(shared_tree: Any, assembler: Assembler) -> None:
    # ADD.L R1, [R3 + 0] reads its destination, the second explicit operand, through DS, which covers no offset.
    tree = shared_tree(["add"])
    scenario = stepped(
        assembler.assemble("ADD.L R1, [R3 + 0]").data,
        "DS = Mk_SEGMENT_value(sail_zeros(64)); R3 = 0x0000000000001006;",
        f"({frame_is('SEGMENT_BOUNDS_VIOLATION')}, {frame_slot(0)}, {frame_slot(1)}, {frame_slot(2)})",
        "(bool, bits(64), bits(64), bits(64))",
    )
    code = _page_code(READ, L, operand=1, linear=0)
    expected = f"(true, 0x{code:016X}, 0x0000000000001006, 0x0000000000000000)"
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("setup", "call", "expected"),
    [
        # The segment range check fails: no linear address.
        (
            "DS = Mk_SEGMENT_value(sail_zeros(64));",
            _READ_L.format(address="0x0000000000000020"),
            _result("SEGMENT_BOUNDS_VIOLATION", _page_code(READ, L, linear=0), 0x20, 0),
        ),
        # A linear address that is not canonical, before the walk.
        (
            "paged(0x000000000080002D); DS = Mk_SEGMENT_value(0x0000000000003FFE);",
            _READ_L.format(address="0x8000000000000000"),
            _result("NONCANONICAL_ADDRESS", _page_code(READ, L), 0x8000000000000000, 0x8000000000000000),
        ),
        # The L2 leaf of the window's linear address is not present.
        (
            f"paged(0x0000000000000000); {_WINDOW}",
            _READ_L.format(address="0x0000000000012340"),
            _result("PAGE_NOT_PRESENT", _page_code(READ, L, level=2), 0x12340, 0x812340),
        ),
        # A store through a read-only L2 leaf.
        (
            "paged(0x0000000000800021);",
            "write_memory(implicit_location(ref DS, 0x0000000000812340), 0x0102030405060708)",
            _result("PAGE_PERMISSION_VIOLATION", _page_code(WRITE, Q, level=2), 0x812340, 0x812340),
        ),
        # An atomic access reports a write, beyond PABITS with paging disabled.
        (
            "",
            "let _ = atomic_compare_swap(implicit_location(ref DS, 0x0000010000000000), 0x0000000000000000,"
            " 0x0000000000000001, MEMORY_ORDER_RELAXED)",
            _result("PHYSICAL_ADDRESS_FAULT", _page_code(WRITE, Q, atomic=1), 1 << 40, 1 << 40),
        ),
        # An instruction fetch has no transfer width.
        (
            "PC = 0x0000010000000000;",
            "let _ = fetch_instruction()",
            _result("PHYSICAL_ADDRESS_FAULT", _page_code(EXECUTE, UNAVAILABLE), 1 << 40, 1 << 40),
        ),
        # A cache-maintenance operation makes no access.
        (
            "paged(0x0000000000000000);",
            "maintain_cache(CACHE_INVALIDATE_DATA, implicit_location(ref DS, 0x0000000000812345))",
            _result("PAGE_NOT_PRESENT", _page_code(NONE, UNAVAILABLE, level=2), 0x812345, 0x812345),
        ),
    ],
)
def test_an_access_event_reports_the_context_of_the_access(
    shared_tree: Any, setup: str, call: str, expected: str
) -> None:
    tree = shared_tree(["add"])
    assert tree.evaluate(_access(setup, call), "scenario()") == expected


def test_a_floating_point_exception_reports_only_its_enabled_causes(shared_tree: Any) -> None:
    # FMUL.S of 4 and 2^127 overflows and generates OF and NX; FSTATUS enables OF only.
    tree = shared_tree(["fmul"])
    scenario = """
        val scenario : unit -> (event, bits(64))
        function scenario() = {
          FSTATUS = [Mk_FSTATUS_value(0x0000) with OF_EN = 0b1];
          FFLAGS = Mk_FFLAGS_value(0x0000);
          FP_STATE_MODIFIED = 0b0;
          F1 = 0x0000000040800000;
          F2 = 0x000000007F000000;
          let operands : FMUL_FORM0_operands = struct {size = 32, src = ref F1, dst = ref F2};
          try {
            execute(FMUL_FORM0(operands));
            (SINGLE_STEP, sail_zeros(64))
          } catch {
            Event(raised, payload) => (raised, payload.ERROR_CODE)
          }
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "(FLOATING_POINT_EXCEPTION, 0x0000000000000004)"


def test_a_frame_address_failure_reports_the_address_of_the_failed_frame(
    shared_tree: Any, assembler: Assembler
) -> None:
    # SYSCALL in supervisor mode enters on SS:SP, and SS covers no offset: the 64-byte basic frame would start at
    # 0x88000 - 0x40. The segment check produces no linear address. The error code holds EVENT_AUX_VALID (bit 26) and
    # FAULT_EA_VALID (bit 24); EVENT_AUX holds the event code of SYSTEM_CALL.
    tree = shared_tree(["syscall"])
    scenario = stepped(
        assembler.assemble("SYSCALL").data,
        """SS = Mk_SEGMENT_value(sail_zeros(64));
          DSS = Mk_SEGMENT_value(0x0000000000003FFE);
          DSP = 0x0000000000070000;""",
        f"({frame_is('EVENT_FRAME_ADDRESS_FAILURE')}, {frame_slot(0)}, {frame_slot(1)}, {frame_slot(2)},"
        f" {frame_slot(3)} == sail_zero_extend(event_code(SYSTEM_CALL), 64))",
        "(bool, bits(64), bits(64), bits(64), bool)",
    )
    expected = "(true, 0x0000000005000000, 0x0000000000087FC0, 0x0000000000000000, true)"
    assert tree.evaluate(scenario, "scenario()") == expected
