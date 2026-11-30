"""Sail scenarios of the system instructions: their results and events as their descriptions and chapters give."""

from __future__ import annotations

from typing import Any

import pytest
from sail_scenarios import ENTRY_STATE, FETCH_STATE, PAGED, STEP_STATE, encoded, execute_in_mode, store

_HALT = encoded("10", "10111000000000")
_RESET = encoded("10", "10111000000001")
_ADD_R1_R2 = encoded("10", "00001100010010")  # ADD.Q R1, R2

# The slots of the base user-state record from the lowest address: the register of each slot and its slot value.
_USER_SLOTS = [
    *((f"R{index}", 0x1100 + index) for index in range(16)),
    *((f"GS{index}", 0x3FFE + 0x10000 * index) for index in range(5)),
    ("FLAGS", 0x0005),
    ("LPC", 0x4005),
    ("LPA", 0x8000000000000000),
]
_BITFIELDS = {"FLAGS": "FLAGS", "LPA": "LPA", **{f"GS{index}": "SEGMENT" for index in range(5)}}


def _set(register: str, value: int) -> str:
    kind = _BITFIELDS.get(register)
    literal = f"0x{value:04X}" if register == "FLAGS" else f"0x{value:016X}"
    return f"{register} = Mk_{kind}_value({literal});" if kind else f"{register} = {literal};"


def _holds(registers: list[tuple[str, int]]) -> str:
    """Each register holds its value, truncated to the register, as one comparison of the registers' bits joined in
    order. A chain of & over many comparisons does not finish the Sail type check.
    """
    joined = " @ ".join(f"{register}.bits" if register in _BITFIELDS else register for register, _ in registers)
    digits = "".join(
        f"{value & 0xFFFF:04X}" if register == "FLAGS" else f"{value:016X}" for register, value in registers
    )
    return f"{joined} == 0x{digits}"


_MEMORY = """
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          platform_device_base = sail_zeros(64);
          platform_device_limit = sail_zeros(64);
          DS = Mk_SEGMENT_value(0x0000000000003FFE);
"""


def _restore(record: list[tuple[str, int]], address: int) -> str:
    """A scenario that stores record at 0x2000, sets each register to a value of its own, executes RESTORE R1 with R1
    holding address, and gives the event, whether each register holds its record value and whether each register
    holds the value it had before.
    """
    before = [(register, 0x7700 + index) for index, (register, _) in enumerate(_USER_SLOTS)]
    before = [(register, 0x3FFE if register.startswith("GS") else value) for register, value in before]
    before[21] = ("FLAGS", 0x000A)
    before[1] = ("R1", address)
    data = b"".join(value.to_bytes(8, "little") for _, value in record)
    newline = "\n          "
    return f"""
        val scenario : unit -> (event, bool, bool)
        function scenario() = {{
          {_MEMORY}
          STATUS = Mk_STATUS_value(0x0000);
          {store(0x2000, data)}
          {newline.join(_set(register, value) for register, value in before)}
          let raised : event = try {{ RESTORE(GENERAL(ref R1)); SINGLE_STEP }} catch {{ Event(e) => e }};
          (raised, {_holds(record)}, {_holds(before)})
        }}
    """


def _with(register: str, value: int) -> list[tuple[str, int]]:
    return [(name, value if name == register else slot) for name, slot in _USER_SLOTS]


@pytest.mark.parametrize(
    ("record", "address", "expected"),
    [
        (_USER_SLOTS, 0x2000, "(SINGLE_STEP, true, false)"),
        (_USER_SLOTS, 0x2004, "(ALIGNMENT_FAULT, false, true)"),
        (_with("FLAGS", 0x0015), 0x2000, "(RESERVED_CONTROL_BITS, false, true)"),
        (_with("FLAGS", 0x0000000100000005), 0x2000, "(RESERVED_CONTROL_BITS, false, true)"),
        (_with("GS2", 0x0100), 0x2000, "(INVALID_CONTROL_VALUE, false, true)"),
    ],
)
def test_restore_replaces_the_base_user_state_from_the_record(
    make_tree: Any, record: list[tuple[str, int]], address: int, expected: str
) -> None:
    # RESTORE and the Record Access section: the record at R1 replaces R0 through R15, GS0 through GS4, FLAGS, LPC and
    # LPA in one commit. A misaligned record, a reserved bit of the FLAGS slot that is 1 and a GS value that is not a
    # valid segment value (E = 1, M = 0, B = 0) raise their events and change no register.
    tree = make_tree(["restore"])
    assert tree.evaluate(_restore(record, address), "scenario()") == expected


def test_restore_of_a_saved_record_gives_back_the_saved_state(make_tree: Any) -> None:
    # SAVE and RESTORE: a record that SAVE writes restores each register that SAVE saved.
    tree = make_tree(["save", "restore"])
    newline = "\n          "
    scenario = f"""
        val scenario : unit -> bool
        function scenario() = {{
          {_MEMORY}
          STATUS = Mk_STATUS_value(0x0000);
          {newline.join(_set(register, value) for register, value in _with("R1", 0x2000))}
          SAVE(GENERAL(ref R1));
          {newline.join(_set(register, 0x3FFE if register.startswith("GS") else 0) for register, _ in _USER_SLOTS)}
          R1 = 0x0000000000002000;
          RESTORE(GENERAL(ref R1));
          {_holds(_with("R1", 0x2000))}
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == "true"


def _halted(setup: str, wake: str) -> str:
    """A scenario that executes HALT at 0x2000 in supervisor mode, makes setup, takes one more step, then makes wake
    and takes one more step. It gives PC and the halted state after each of those steps, and the saved PC of the frame
    at SP.
    """
    return (
        ENTRY_STATE
        + STEP_STATE
        + f"""
        val scenario : unit -> (bits(64), bool, bits(64), bool, bits(64))
        function scenario() = {{
          ready();
          step_ready();
          STATUS = [Mk_STATUS_value(0x0000) with PM = 0b1, IE = 0b1];
          ECR = [Mk_ECR_value(sail_zeros(64)) with V = 0b1, MAX_EDEPTH = 0xF];
          ICAP = Mk_ICAP_value(0x00000000000000FF);
          ITHRESH = Mk_ITHRESH_value(sail_zeros(64));
          halted = false;
          SP = 0x0000000000088000;
          R1 = 0x0000000000000001;
          R2 = 0x0000000000000002;
          {store(0x2000, _HALT + _ADD_R1_R2)}
          PC = 0x0000000000002000;
          step();
          {setup}
          step();
          let (first_pc, first_halted) = (PC, halted);
          {wake}
          step();
          (first_pc, first_halted, PC, halted, FRAME_of_bits(emulator_read(64, SP, 64)).SAVED_PC)
        }}
    """
    )


@pytest.mark.parametrize(
    ("setup", "wake"),
    [
        ("", "interrupt_pending = [|0x000003|]; interrupt_enabled = [|0x000003|];"),
        ("", "nmi_posted = true; nmi_selector = 0x000002;"),
        ("interrupt_pending = [|0x000003|];", "interrupt_enabled = [|0x000003|];"),
    ],
)
def test_halt_stops_fetch_until_an_event_is_admitted(make_tree: Any, setup: str, wake: str) -> None:
    # HALT: after HALT the processor fetches no instruction; ADD at the continuation does not execute. An admitted
    # interrupt or NMI leaves the halted state and is delivered with the continuation, 0x2002, as its saved PC. Time
    # chapter example: a pending identity whose enable bit is 0 is not admissible, and the processor stays halted.
    tree = make_tree(["halt", "add"])
    found = tree.evaluate(_halted(setup, wake), "scenario()")
    assert found == "(0x0000000000002002, true, 0x0000000000001000, false, 0x0000000000002002)"


def test_halt_in_user_mode_raises_privilege_violation(make_tree: Any) -> None:
    tree = make_tree(["halt"])
    scenario = execute_in_mode(_HALT, "0b0", "halted = false;", "if halted then 0x0000000000000001 else sail_zeros(64)")
    assert tree.evaluate(scenario, "scenario()") == "(PRIVILEGE_VIOLATION, 0x0000000000000000)"


def test_prefetch_makes_no_access(make_tree: Any) -> None:
    # PREFETCH: the hint makes no access, so a byte that DS does not cover raises no event, and memory keeps its value.
    tree = make_tree(["prefetch"])
    scenario = f"""
        val scenario : unit -> (event, bits(64))
        function scenario() = {{
          {_MEMORY}
          DS = Mk_SEGMENT_value(sail_zeros(64));
          {store(0x2000, bytes(range(1, 9)))}
          let location : address = struct {{segment = ref DS, offset = 0x0000000000002000}};
          let raised : event = try {{ PREFETCH(location); SINGLE_STEP }} catch {{ Event(e) => e }};
          (raised, emulator_read(64, 0x0000000000002000, 8))
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == "(SINGLE_STEP, 0x0807060504030201)"


def _rdpmc(counter: int) -> bytes:
    return encoded("110010", "11101101000101" + "0011", counter.to_bytes(2, "little"))  # RDPMC <counter>, R3


@pytest.mark.parametrize(
    ("counter", "present", "expected"),
    [
        (2, "0x0000000000000001", "(SINGLE_STEP, 0x0000000000001234)"),
        (2, "0x0000000000000000", "(UNAVAILABLE_INSTRUCTION_EXTENSION, 0x0000000000000055)"),
        (0, "0x0000000000000001", "(RESERVED_INSTRUCTION_ENCODING, 0x0000000000000055)"),
        (4, "0x0000000000000001", "(RESERVED_INSTRUCTION_ENCODING, 0x0000000000000055)"),
    ],
)
def test_rdpmc_reads_the_counter_of_its_id_in_user_mode(
    make_tree: Any, counter: int, present: str, expected: str
) -> None:
    # RDPMC and the PERFORMANCE_COUNTERS leaf: ID 2 selects INSTRET, which user mode reads. A counter whose PRESENT is
    # 0 and an ID that selects no counter (0, the leaf header, and 4) raise their events and leave R3 unchanged.
    tree = make_tree(["rdpmc"])
    setup = (
        f"CPUID_PERFORMANCE_COUNTERS_INSTRET = Mk_CPUID_PERFORMANCE_COUNTERS_INSTRET_value({present});"
        " INSTRET = 0x0000000000001234; R3 = 0x0000000000000055;"
    )
    assert tree.evaluate(execute_in_mode(_rdpmc(counter), "0b0", setup, "R3"), "scenario()") == expected


def test_reset_applies_the_warm_reset_state(make_tree: Any) -> None:
    # RESET and the Reset sections of the Events and Time chapters: execution resumes at BOOTPC; R1, FLAGS and the
    # counters take 0, STATUS takes 0x10 and CS 0x3FFE; the timebase and BOOTPC keep their values; the deadline timer
    # is disarmed and the interrupt file clears its pending and enable bits.
    tree = make_tree(["reset"])
    scenario = (
        ENTRY_STATE
        + STEP_STATE
        + f"""
        val scenario : unit -> (bits(64), bits(64), bits(16), bits(64), bits(16), bits(64), bits(64), bits(64), bits(1),
                                bool, bool)
        function scenario() = {{
          ready();
          step_ready();
          STATUS = [Mk_STATUS_value(0x0000) with PM = 0b1];
          BOOTPC = 0x0000000000005000;
          R1 = 0x0000000000000011;
          FLAGS = Mk_FLAGS_value(0x000F);
          INSTRET = 0x0000000000000077;
          TIMEBASE = 0x0000000000000099;
          DEADLINE_CONTROL = [Mk_DEADLINE_CONTROL_value(sail_zeros(64)) with ARMED = 0b1];
          interrupt_pending = [|0x000003|];
          interrupt_enabled = [|0x000003|];
          CS = Mk_SEGMENT_value(0x0000000000003F7E);
          {store(0x2000, _RESET)}
          PC = 0x0000000000002000;
          step();
          (PC, R1, FLAGS.bits, INSTRET, STATUS.bits, CS.bits, TIMEBASE, BOOTPC, DEADLINE_CONTROL[ARMED],
           is_empty(interrupt_pending), is_empty(interrupt_enabled))
        }}
    """
    )
    expected = (
        "(0x0000000000005000, 0x0000000000000000, 0x0000, 0x0000000000000000, 0x0010, 0x0000000000003FFE,"
        " 0x0000000000000099, 0x0000000000005000, 0b0, true, true)"
    )
    assert tree.evaluate(scenario, "scenario()") == expected


def test_reset_in_user_mode_raises_privilege_violation(make_tree: Any) -> None:
    tree = make_tree(["reset"])
    scenario = execute_in_mode(_RESET, "0b0", "R1 = 0x0000000000000011;", "R1")
    assert tree.evaluate(scenario, "scenario()") == "(PRIVILEGE_VIOLATION, 0x0000000000000011)"


def test_trace_changes_no_architectural_state(make_tree: Any) -> None:
    # TRACE: the marker goes to the implementation trace stream; FLAGS and the registers keep their values.
    tree = make_tree(["trace"])
    trace = encoded("110010", "111011110000001010", bytes([0x34, 0x12]))  # TRACE 0x1234
    setup = "FLAGS = Mk_FLAGS_value(0x000F); R1 = 0x0000000000000011;"
    read = "sail_zero_extend(FLAGS.bits, 64) + R1"
    assert (
        tree.evaluate(execute_in_mode(trace, "0b0", setup, read), "scenario()") == "(SINGLE_STEP, 0x0000000000000020)"
    )


def _rep(condition: str, counter: str) -> bytes:
    """REPcc with a condition and a counter register, as 4-bit values."""
    return encoded("110000", "1110111110" + condition + counter)


def test_a_repeat_observes_a_written_memory_operand_without_reading_it(make_tree: Any) -> None:
    # Repeat Condition section: the observed value of an operand that the body writes is the value that it writes. A
    # body that only stores to a write-only page (AM W) completes its iteration; observing its destination makes no
    # load, so no PAGE_PERMISSION_VIOLATION follows and the processor does not shut down.
    tree = make_tree(["repcc", "add"])
    tree.write(
        "isa/instructions/add/instruction.sail",
        """
        val ADD : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand('n)) -> unit
        function ADD(size, src, dst) = write(dst, read(src))
        """,
    )
    body = encoded("110001", "00001" + "11" + "0001" + "0010011", bytes([0]))  # ADD.Q R1, [R3 + 0]
    scenario = (
        FETCH_STATE
        + PAGED
        + f"""
        val scenario : unit -> bool
        function scenario() = {{
          fetch_ready();
          ECR = Mk_ECR_value(sail_zeros(64));
          ICAP = Mk_ICAP_value(sail_zeros(64));
          interrupt_pending = [||];
          interrupt_enabled = [||];
          nmi_posted = false;
          shutdown = false;
          LKH = sail_zeros(64);
          LKL = sail_zeros(64);
          LANDING_PENDING = 0b0;
          REPEAT_CONTROL = Mk_REPEAT_CONTROL_value(sail_zeros(64));
          {store(0x3000, _rep("0000", "0010") + body)}
          PC = 0x0000000000003000;
          R1 = 0x0000000000001234;
          R2 = 0x0000000000000001;
          R3 = 0x0000000000812340;
          step();
          paged(0x0000000000800025);
          step();
          not(shutdown) & R2 == sail_zeros(64) & REPEAT_CONTROL[ACTIVE] == 0b0
          & emulator_read(64, 0x0000000000812340, 8) == 0x0000000000001234
        }}
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "true"


@pytest.mark.parametrize(
    ("formats", "value", "expected"),
    [
        # PE 1 with TT LA45, which the implementation reports, and the root page 1 at 0x4000.
        ("0x0000000000000004", "0x0000000000004005", "(SINGLE_STEP, 0x0000000000004005)"),
        # LA45 is not a reported format.
        ("0x0000000000000008", "0x0000000000004005", "(INVALID_CONTROL_VALUE, 0x0000000000000000)"),
        # The root page 2^26 is at 2^40, which PABITS 40 does not represent.
        ("0x0000000000000004", "0x0000010000000005", "(INVALID_CONTROL_VALUE, 0x0000000000000000)"),
        # With PE 0, TT and ROOT_PAGE need not be usable.
        ("0x0000000000000000", "0x0000010000000004", "(SINGLE_STEP, 0x0000010000000004)"),
    ],
)
def test_a_ptcr_write_checks_the_format_and_the_root(make_tree: Any, formats: str, value: str, expected: str) -> None:
    # PTCR: while PE is one, TT selects a format that TRANSLATION_FORMATS reports and ROOT_PAGE fits PABITS bits; a
    # write that breaks them raises INVALID_CONTROL_VALUE and leaves PTCR unchanged.
    tree = make_tree(["wrcr"])
    scenario = f"""
        val scenario : unit -> (event, bits(64))
        function scenario() = {{
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          ASCR = Mk_ASCR_value(sail_zeros(64));
          CPUID_ADDRESS_WIDTHS_TRANSLATION_FORMATS = Mk_CPUID_ADDRESS_WIDTHS_TRANSLATION_FORMATS_value({formats});
          let raised : event = try {{ write_control_register(0x0000, {value}); SINGLE_STEP }} catch {{ Event(e) => e }};
          (raised, PTCR.bits)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected
