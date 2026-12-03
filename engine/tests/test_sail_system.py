"""Sail scenarios of the system instructions: their results and events as their descriptions and chapters give."""

from __future__ import annotations

from typing import Any

import pytest
from sail_scenarios import ENTRY_STATE, FETCH_STATE, PAGED, STEP_STATE, encoded, execute_in_mode, stepped, store

from bedrock.statement.assemble import Assembler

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
          let raised : event = try {{ RESTORE(GENERAL(ref R1)); SINGLE_STEP }} catch {{ Event(e, _) => e }};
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
    shared_tree: Any, record: list[tuple[str, int]], address: int, expected: str
) -> None:
    # RESTORE and the Record Access section: the record at R1 replaces R0 through R15, GS0 through GS4, FLAGS, LPC and
    # LPA in one commit. A misaligned record, a reserved bit of the FLAGS slot that is 1 and a GS value that is not a
    # valid segment value (E = 1, M = 0, B = 0) raise their events and change no register.
    tree = shared_tree(["restore"])
    assert tree.evaluate(_restore(record, address), "scenario()") == expected


def test_restore_of_a_saved_record_gives_back_the_saved_state(shared_tree: Any) -> None:
    # SAVE and RESTORE: a record that SAVE writes restores each register that SAVE saved.
    tree = shared_tree(["save", "restore"])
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


def _halted(assembler: Assembler, setup: str, wake: str) -> str:
    """A scenario that executes HALT at 0x2000 in supervisor mode, makes setup, takes one more step, then makes wake
    and takes one more step. It gives PC and the halted state after each of those steps, and the saved PC of the frame
    at SP.
    """
    code = assembler.assemble("HALT").data + assembler.assemble("ADD.Q R1, R2").data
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
          {store(0x2000, code)}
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
def test_halt_stops_fetch_until_an_event_is_admitted(
    shared_tree: Any, assembler: Assembler, setup: str, wake: str
) -> None:
    # HALT: after HALT the processor fetches no instruction; ADD at the continuation does not execute. An admitted
    # interrupt or NMI leaves the halted state and is delivered with the continuation, 0x2002, as its saved PC. Time
    # chapter example: a pending identity whose enable bit is 0 is not admissible, and the processor stays halted.
    tree = shared_tree(["halt", "add"])
    found = tree.evaluate(_halted(assembler, setup, wake), "scenario()")
    assert found == "(0x0000000000002002, true, 0x0000000000001000, false, 0x0000000000002002)"


def test_halt_in_user_mode_raises_privilege_violation(shared_tree: Any, assembler: Assembler) -> None:
    tree = shared_tree(["halt"])
    halt = assembler.assemble("HALT").data
    scenario = execute_in_mode(halt, "0b0", "halted = false;", "if halted then 0x0000000000000001 else sail_zeros(64)")
    assert tree.evaluate(scenario, "scenario()") == "(PRIVILEGE_VIOLATION, 0x0000000000000000)"


def test_prefetch_makes_no_access(shared_tree: Any) -> None:
    # PREFETCH: the hint makes no access, so a byte that DS does not cover raises no event, and memory keeps its value.
    tree = shared_tree(["prefetch"])
    scenario = f"""
        val scenario : unit -> (event, bits(64))
        function scenario() = {{
          {_MEMORY}
          DS = Mk_SEGMENT_value(sail_zeros(64));
          {store(0x2000, bytes(range(1, 9)))}
          let location : address = implicit_location(ref DS, 0x0000000000002000);
          let raised : event = try {{ PREFETCH(location); SINGLE_STEP }} catch {{ Event(e, _) => e }};
          (raised, emulator_read(64, 0x0000000000002000, 8))
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == "(SINGLE_STEP, 0x0807060504030201)"


def _rdpmc_setup(present: str) -> str:
    """INSTRET 0x1234 with the PRESENT bit of its PERFORMANCE_COUNTERS index, and R3 0x55."""
    return (
        f"CPUID_PERFORMANCE_COUNTERS_INSTRET = Mk_CPUID_PERFORMANCE_COUNTERS_INSTRET_value({present});"
        " INSTRET = 0x0000000000001234; R3 = 0x0000000000000055;"
    )


@pytest.mark.parametrize(
    ("present", "expected"),
    [
        ("0x0000000000000001", "(SINGLE_STEP, 0x0000000000001234)"),
        ("0x0000000000000000", "(UNAVAILABLE_INSTRUCTION_EXTENSION, 0x0000000000000055)"),
    ],
)
def test_rdpmc_reads_the_counter_of_its_id_in_user_mode(
    shared_tree: Any, assembler: Assembler, present: str, expected: str
) -> None:
    # RDPMC and the PERFORMANCE_COUNTERS leaf: ID 2 selects INSTRET, which user mode reads. A counter whose PRESENT is
    # 0 raises its event and leaves R3 unchanged.
    tree = shared_tree(["rdpmc"])
    rdpmc = assembler.assemble("RDPMC 2, R3").data
    assert tree.evaluate(execute_in_mode(rdpmc, "0b0", _rdpmc_setup(present), "R3"), "scenario()") == expected


@pytest.mark.parametrize("counter", [0, 4])
def test_rdpmc_of_an_id_that_selects_no_counter_raises_reserved_instruction_encoding(
    shared_tree: Any, counter: int
) -> None:
    # An ID that selects no counter (0, the leaf header, and 4) leaves R3 unchanged. The assembler gives no encoding
    # with such an ID, so the bytes of RDPMC <counter>, R3 are written here.
    tree = shared_tree(["rdpmc"])
    rdpmc = encoded("110010", "11101101000101" + "0011", counter.to_bytes(2, "little"))
    found = tree.evaluate(execute_in_mode(rdpmc, "0b0", _rdpmc_setup("0x0000000000000001"), "R3"), "scenario()")
    assert found == "(RESERVED_INSTRUCTION_ENCODING, 0x0000000000000055)"


def test_reset_applies_the_warm_reset_state(shared_tree: Any, assembler: Assembler) -> None:
    # RESET and the Reset sections of the Events and Time chapters: execution resumes at BOOTPC; R1, FLAGS and the
    # counters take 0, STATUS takes 0x10 and CS 0x3FFE; the timebase, BOOTPC and the implementation value of ICAP keep
    # their values; the deadline timer is disarmed and the interrupt file clears its pending and enable bits.
    tree = shared_tree(["reset"])
    reset = assembler.assemble("RESET").data
    scenario = (
        ENTRY_STATE
        + STEP_STATE
        + f"""
        val scenario : unit -> (bits(64), bits(64), bits(16), bits(64), bits(16), bits(64), bits(64), bits(64), bits(1),
                                bool, bool, bits(64))
        function scenario() = {{
          ready();
          step_ready();
          STATUS = [Mk_STATUS_value(0x0000) with PM = 0b1];
          ICAP = Mk_ICAP_value(0x0000000000000040);
          BOOTPC = 0x0000000000005000;
          R1 = 0x0000000000000011;
          FLAGS = Mk_FLAGS_value(0x000F);
          INSTRET = 0x0000000000000077;
          TIMEBASE = 0x0000000000000099;
          DEADLINE_CONTROL = [Mk_DEADLINE_CONTROL_value(sail_zeros(64)) with ARMED = 0b1];
          interrupt_pending = [|0x000003|];
          interrupt_enabled = [|0x000003|];
          CS = Mk_SEGMENT_value(0x0000000000003F7E);
          {store(0x2000, reset)}
          PC = 0x0000000000002000;
          step();
          (PC, R1, FLAGS.bits, INSTRET, STATUS.bits, CS.bits, TIMEBASE, BOOTPC, DEADLINE_CONTROL[ARMED],
           is_empty(interrupt_pending), is_empty(interrupt_enabled), ICAP.bits)
        }}
    """
    )
    expected = (
        "(0x0000000000005000, 0x0000000000000000, 0x0000, 0x0000000000000000, 0x0010, 0x0000000000003FFE,"
        " 0x0000000000000099, 0x0000000000005000, 0b0, true, true, 0x0000000000000040)"
    )
    assert tree.evaluate(scenario, "scenario()") == expected


def test_a_warm_reset_discards_an_nmi_that_is_not_delivered(shared_tree: Any, assembler: Assembler) -> None:
    # U-275: an NMI posted while ECR.V is 0 is pending; after the reset, ECR.V is 0 again and NMI_P stays 0.
    tree = shared_tree(["reset"])
    reset = assembler.assemble("RESET").data
    scenario = (
        ENTRY_STATE
        + STEP_STATE
        + f"""
        val scenario : unit -> bits(1)
        function scenario() = {{
          ready();
          step_ready();
          STATUS = [Mk_STATUS_value(0x0000) with PM = 0b1];
          ECR = Mk_ECR_value(sail_zeros(64));
          BOOTPC = 0x0000000000005000;
          nmi_posted = true;
          nmi_selector = 0x000001;
          {store(0x2000, reset)}
          PC = 0x0000000000002000;
          step();
          step();
          ECR[NMI_P]
        }}
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "0b0"


def test_reset_in_user_mode_raises_privilege_violation(shared_tree: Any, assembler: Assembler) -> None:
    tree = shared_tree(["reset"])
    scenario = execute_in_mode(assembler.assemble("RESET").data, "0b0", "R1 = 0x0000000000000011;", "R1")
    assert tree.evaluate(scenario, "scenario()") == "(PRIVILEGE_VIOLATION, 0x0000000000000011)"


def test_trace_changes_no_architectural_state(shared_tree: Any, assembler: Assembler) -> None:
    # TRACE: the marker goes to the implementation trace stream; FLAGS and the registers keep their values.
    tree = shared_tree(["trace"])
    trace = assembler.assemble("TRACE 0x1234").data
    setup = "FLAGS = Mk_FLAGS_value(0x000F); R1 = 0x0000000000000011;"
    read = "sail_zero_extend(FLAGS.bits, 64) + R1"
    assert (
        tree.evaluate(execute_in_mode(trace, "0b0", setup, read), "scenario()") == "(SINGLE_STEP, 0x0000000000000020)"
    )


def test_a_repeat_observes_a_written_memory_operand_without_reading_it(make_tree: Any, assembler: Assembler) -> None:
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
    # The tree changes the semantics of ADD and not its encodings.
    code = assembler.assemble("REP R2, (ADD.Q R1, [R3 + 0])").data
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
          {store(0x3000, code)}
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
def test_a_ptcr_write_checks_the_format_and_the_root(shared_tree: Any, formats: str, value: str, expected: str) -> None:
    # PTCR: while PE is one, TT selects a format that TRANSLATION_FORMATS reports and ROOT_PAGE fits PABITS bits; a
    # write that breaks them raises INVALID_CONTROL_VALUE and leaves PTCR unchanged.
    tree = shared_tree(["wrcr"])
    scenario = f"""
        val scenario : unit -> (event, bits(64))
        function scenario() = {{
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          ASCR = Mk_ASCR_value(sail_zeros(64));
          CPUID_ADDRESS_WIDTHS_TRANSLATION_FORMATS = Mk_CPUID_ADDRESS_WIDTHS_TRANSLATION_FORMATS_value({formats});
          let raised : event = try {{ write_control_register(0x0000, {value}); SINGLE_STEP }}
            catch {{ Event(e, _) => e }};
          (raised, PTCR.bits)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("record", "expected"),
    [
        # PM 1, EA 1, EDEPTH 1 and DFA 1.
        ("0x0000000000010051", "(SINGLE_STEP, 0x0051, 0b1)"),
        # PM 0.
        ("0x0000000000000041", "(INVALID_CONTROL_VALUE, 0x0010, 0b0)"),
        # EA 0 with DFA 1.
        ("0x0000000000010010", "(INVALID_CONTROL_VALUE, 0x0010, 0b0)"),
        # EA 0 with EDEPTH 1.
        ("0x0000000000000050", "(INVALID_CONTROL_VALUE, 0x0010, 0b0)"),
        # UO 1 while UCTL.V is 0.
        ("0x0000000000000451", "(INVALID_CONTROL_VALUE, 0x0010, 0b0)"),
        # A reserved bit of the slot.
        ("0x0000000000020051", "(RESERVED_CONTROL_BITS, 0x0010, 0b0)"),
    ],
)
def test_srestore_checks_the_saved_event_state(shared_tree: Any, record: str, expected: str) -> None:
    # SRESTORE: PM is 1; with EA 0, EDEPTH, UO and DFA are 0; with UO 1, UCTL.V is 1. A broken rule raises
    # INVALID_CONTROL_VALUE, a reserved bit raises RESERVED_CONTROL_BITS, and STATUS and DFA keep their values.
    tree = shared_tree(["srestore"])
    scenario = f"""
        val scenario : unit -> (event, bits(16), bits(1))
        function scenario() = {{
          {_MEMORY}
          STATUS = Mk_STATUS_value(0x0010);
          DFA = 0b0;
          UCTL = Mk_UCTL_value(sail_zeros(64));
          let _ = emulator_write(64, 0x0000000000002000, 8, {record});
          R1 = 0x0000000000002000;
          let raised : event = try {{ SRESTORE(GENERAL(ref R1)); SINGLE_STEP }} catch {{ Event(e, _) => e }};
          (raised, STATUS.bits, DFA)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


def test_ssave_writes_the_base_supervisor_state_record(shared_tree: Any) -> None:
    # Base supervisor-state record: DFA in bit 16 and STATUS in bits 15 through 0; the other bits are 0.
    tree = shared_tree(["ssave"])
    scenario = f"""
        val scenario : unit -> bits(64)
        function scenario() = {{
          {_MEMORY}
          STATUS = Mk_STATUS_value(0x0051);
          DFA = 0b1;
          let _ = emulator_write(64, 0x0000000000002000, 8, 0xFFFFFFFFFFFFFFFF);
          R1 = 0x0000000000002000;
          SSAVE(GENERAL(ref R1));
          emulator_read(64, 0x0000000000002000, 8)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == "0x0000000000010051"


@pytest.mark.parametrize(
    ("instruction", "line", "expected"),
    [
        ("relax", "RELAX", "(SINGLE_STEP, 0x0000000000000011)"),
        ("yield", "YIELD", "(SINGLE_STEP, 0x0000000000000011)"),
        ("bkpt", "BKPT", "(EXPLICIT_BREAKPOINT, 0x0000000000000011)"),
        ("illegal", "ILLEGAL", "(EXPLICIT_ILLEGAL_INSTRUCTION, 0x0000000000000011)"),
    ],
)
def test_the_hints_and_the_explicit_events_in_user_mode(
    shared_tree: Any, assembler: Assembler, instruction: str, line: str, expected: str
) -> None:
    # RELAX and YIELD change no register; BKPT raises EXPLICIT_BREAKPOINT and ILLEGAL raises
    # EXPLICIT_ILLEGAL_INSTRUCTION.
    tree = shared_tree([instruction])
    encoding = assembler.assemble(line).data
    assert tree.evaluate(execute_in_mode(encoding, "0b0", "R1 = 0x0000000000000011;", "R1"), "scenario()") == expected


@pytest.mark.parametrize(
    ("instruction", "line"),
    [("invtlb", "INVTLB"), ("invasid", "INVASID 0x1234"), ("tcancel", "TCANCEL")],
)
@pytest.mark.parametrize(("mode", "event"), [("0b1", "SINGLE_STEP"), ("0b0", "PRIVILEGE_VIOLATION")])
def test_the_supervisor_tlb_and_timer_instructions(
    shared_tree: Any, assembler: Assembler, instruction: str, line: str, mode: str, event: str
) -> None:
    # INVTLB, INVASID and TCANCEL execute in supervisor mode; TCANCEL disarms the deadline timer and keeps the pending
    # identities of the interrupt file. User mode raises PRIVILEGE_VIOLATION and changes nothing.
    tree = shared_tree([instruction])
    setup = (
        "DEADLINE_CONTROL = [Mk_DEADLINE_CONTROL_value(sail_zeros(64)) with ARMED = 0b1];"
        " interrupt_pending = [|0x000003|];"
    )
    armed = "0b0" if instruction == "tcancel" and event == "SINGLE_STEP" else "0b1"
    read = (
        "sail_zero_extend(DEADLINE_CONTROL[ARMED], 64)"
        " + (if is_empty(interrupt_pending) then 0x0000000000000002 else 0x0000000000000000)"
    )
    found = tree.evaluate(execute_in_mode(assembler.assemble(line).data, mode, setup, read), "scenario()")
    assert found == f"({event}, 0x{int(armed, 2):016X})"


def _ptquery(setup: str, level: int, address: str) -> str:
    """A scenario with the Paging example's tables and LA45 reported: setup, then PTQUERY of level at address."""
    return (
        PAGED
        + f"""
        val scenario : unit -> (bits(64), bits(1))
        function scenario() = {{
          paged(0x000000000080002D);
          CPUID_ADDRESS_WIDTHS_TRANSLATION_FORMATS = [
            Mk_CPUID_ADDRESS_WIDTHS_TRANSLATION_FORMATS_value(sail_zeros(64)) with LA45 = 0b1
          ];
          {setup}
          FLAGS = Mk_FLAGS_value(0x000F);
          R1 = {address};
          R2 = 0x0000000000000055;
          PTQUERY(0x{level:016X}, GENERAL(ref R1), GENERAL(ref R2));
          (R2, FLAGS[Z])
        }}
    """
    )


@pytest.mark.parametrize(
    ("setup", "level", "address", "expected"),
    [
        # The L2 leaf and the L3 table pointer of 0x812340.
        ("", 2, "0x0000000000812340", "(0x000000000080002D, 0b1)"),
        ("", 3, "0x0000000000812340", "(0x000000000010403F, 0b1)"),
        # The walk of LA45 starts at L3, so an L4 query is unsuccessful.
        ("", 4, "0x0000000000812340", "(0x0000000000000000, 0b0)"),
        # A valid leaf at L2 stops the walk before L1.
        ("", 1, "0x0000000000812340", "(0x0000000000000000, 0b0)"),
        # A leaf with a reserved bit set is read but is not structurally valid.
        ("descriptor_write(1064968, 0x400000000080002D);", 2, "0x0000000000812340", "(0x400000000080002D, 0b0)"),
        # A noncanonical address and an unreported format make the query unsuccessful.
        ("", 2, "0x8000000000812340", "(0x0000000000000000, 0b0)"),
        (
            "CPUID_ADDRESS_WIDTHS_TRANSLATION_FORMATS[LA45] = 0b0;",
            2,
            "0x0000000000812340",
            "(0x0000000000000000, 0b0)",
        ),
    ],
)
def test_ptquery_reads_the_descriptor_of_the_requested_level(
    shared_tree: Any, setup: str, level: int, address: str, expected: str
) -> None:
    # PTQUERY: the raw PTE of the requested level, with Z 1 when it is structurally valid; an unsuccessful query gives 0
    # and Z 0.
    tree = shared_tree(["ptquery"])
    assert tree.evaluate(_ptquery(setup, level, address), "scenario()") == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        # A valid PTCR value: PTCR takes it and ASCR becomes 0.
        ("0x0000000000004005", "(SINGLE_STEP, 0x0000000000004005, 0x0000000000000000)"),
        # LA56 is not reported: neither register changes.
        ("0x0000000000004007", "(INVALID_CONTROL_VALUE, 0x0000000000000000, 0x0000000000050001)"),
    ],
)
def test_swpt_switches_the_page_table_and_clears_ascr(shared_tree: Any, source: str, expected: str) -> None:
    tree = shared_tree(["swpt"])
    scenario = f"""
        val scenario : unit -> (event, bits(64), bits(64))
        function scenario() = {{
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          ASCR = Mk_ASCR_value(0x0000000000050001);
          CPUID_ADDRESS_WIDTHS_TRANSLATION_FORMATS = [
            Mk_CPUID_ADDRESS_WIDTHS_TRANSLATION_FORMATS_value(sail_zeros(64)) with LA45 = 0b1
          ];
          R1 = {source};
          let raised : event = try {{ SWPT(GENERAL(ref R1)); SINGLE_STEP }} catch {{ Event(e, _) => e }};
          (raised, PTCR.bits, ASCR.bits)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        # PTCR takes the value; ASCR takes ASID 0x1234 and AE 1.
        ("0x0000000000004005", "(SINGLE_STEP, 0x0000000000004005, 0x0000000012340001)"),
        ("0x0000000000004007", "(INVALID_CONTROL_VALUE, 0x0000000000000000, 0x0000000000050001)"),
    ],
)
def test_swpta_switches_the_page_table_with_a_context(shared_tree: Any, source: str, expected: str) -> None:
    tree = shared_tree(["swpta"])
    scenario = f"""
        val scenario : unit -> (event, bits(64), bits(64))
        function scenario() = {{
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          ASCR = Mk_ASCR_value(0x0000000000050001);
          CPUID_ADDRESS_WIDTHS_TRANSLATION_FORMATS = [
            Mk_CPUID_ADDRESS_WIDTHS_TRANSLATION_FORMATS_value(sail_zeros(64)) with LA45 = 0b1
          ];
          R1 = {source};
          R2 = 0xFFFFFFFFFFFF1234;
          let raised : event = try {{ SWPTA(GENERAL(ref R1), GENERAL(ref R2)); SINGLE_STEP }}
            catch {{ Event(e, _) => e }};
          (raised, PTCR.bits, ASCR.bits)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


def test_rdtime_rdstatus_and_rdseg_read_their_state(shared_tree: Any) -> None:
    # RDTIME reads the timebase, RDSTATUS STATUS zero-extended and RDSEG the segment register value.
    tree = shared_tree(["rdtime", "rdstatus", "rdseg"])
    scenario = """
        val scenario : unit -> (bits(64), bits(64), bits(64))
        function scenario() = {
          TIMEBASE = 0x0000000000000099;
          STATUS = Mk_STATUS_value(0x0051);
          GS1 = Mk_SEGMENT_value(0x0000000000013FFE);
          RDTIME(GENERAL(ref R1));
          RDSTATUS(GENERAL(ref R2));
          RDSEG(SEGMENT(ref GS1), GENERAL(ref R3));
          (R1, R2, R3)
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "(0x0000000000000099, 0x0000000000000051, 0x0000000000013FFE)"


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("0x0000000000023FFE", "(SINGLE_STEP, 0x0000000000023FFE)"),
        # E 1, M 0, B 0 is a reserved segment value.
        ("0x0000000000000100", "(INVALID_CONTROL_VALUE, 0x0000000000013FFE)"),
    ],
)
def test_wrseg_writes_a_valid_segment_value(shared_tree: Any, source: str, expected: str) -> None:
    tree = shared_tree(["wrseg"])
    scenario = f"""
        val scenario : unit -> (event, bits(64))
        function scenario() = {{
          GS1 = Mk_SEGMENT_value(0x0000000000013FFE);
          R1 = {source};
          let raised : event = try {{ WRSEG(GENERAL(ref R1), SEGMENT(ref GS1)); SINGLE_STEP }}
            catch {{ Event(e, _) => e }};
          (raised, GS1.bits)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("segment", "expected"),
    [
        # A translated window with base 0x10000: R2 takes base + a, FLAGS clear and the observed value is 0.
        ("0x0000000000013FFE", "(0x0000000000012340, 0x0, 0x00)"),
        # A disabled segment covers no byte: R2 keeps its value, V is 1 with Z, N and C 0, and the observed value is 1.
        ("0x0000000000000000", "(0x0000000000000055, 0x1, 0x01)"),
    ],
)
@pytest.mark.parametrize(
    "form",
    [
        "SEGLEA(implicit_location(ref DS, R1), GENERAL(ref R2))",
        "SEGLEA_REGISTER(GENERAL(ref R1), GENERAL(ref R2))",
    ],
)
def test_seglea_gives_the_segment_pre_translation(shared_tree: Any, segment: str, expected: str, form: str) -> None:
    # SEGLEA: on success the destination takes the linear address; a failed bounds check writes no destination, sets V
    # and completes without an event. The REPcc observed value is the B-sized failure result.
    tree = shared_tree(["seglea"])
    scenario = f"""
        val scenario : unit -> (bits(64), bits(4), bits(8))
        function scenario() = {{
          DS = Mk_SEGMENT_value({segment});
          FLAGS = Mk_FLAGS_value(0x000E);
          R1 = 0x0000000000002340;
          R2 = 0x0000000000000055;
          {form};
          (R2, FLAGS.bits[3 .. 0], repeat_observed[7 .. 0])
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        # IE becomes 1; PM, EA, EDEPTH and UO equal the current values.
        ("0x0000000000000031", "(SINGLE_STEP, 0x0031)"),
        # A PM that differs from the current PM.
        ("0x0000000000000021", "(RESERVED_CONTROL_BITS, 0x0011)"),
        # A reserved bit.
        ("0x0000000000008011", "(RESERVED_CONTROL_BITS, 0x0011)"),
    ],
)
def test_wrstatus_updates_ie_ni_tf_and_rf(shared_tree: Any, source: str, expected: str) -> None:
    # WRSTATUS: reserved bits are 0 and PM, EA, EDEPTH and UO equal the current values, or RESERVED_CONTROL_BITS and no
    # change of STATUS.
    tree = shared_tree(["wrstatus"])
    scenario = f"""
        val scenario : unit -> (event, bits(16))
        function scenario() = {{
          STATUS = Mk_STATUS_value(0x0011);
          R1 = {source};
          let raised : event = try {{ WRSTATUS(GENERAL(ref R1)); SINGLE_STEP }} catch {{ Event(e, _) => e }};
          (raised, STATUS.bits)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


# Performance counters, the timebase and the cold reset.


@pytest.mark.parametrize(("enabled", "counted"), [("0b1", "0x0000000000000011"), ("0b0", "0x0000000000000010")])
def test_instret_counts_a_committed_instruction_while_pmc_en_is_1(
    shared_tree: Any, assembler: Assembler, enabled: str, counted: str
) -> None:
    # ADD.Q R1, R2 commits; the ADD.L R1, [R3 + 0] after it faults and does not count: with DS over no offset, its load
    # raises SEGMENT_BOUNDS_VIOLATION.
    tree = shared_tree(["add"])
    scenario = stepped(
        assembler.assemble("ADD.Q R1, R2").data + assembler.assemble("ADD.L R1, [R3 + 0]").data,
        f"""PMC = [Mk_PMC_value(sail_zeros(64)) with EN = {enabled}];
          INSTRET = 0x0000000000000010;
          R3 = 0x0000000000001000;""",
        "{ DS = Mk_SEGMENT_value(sail_zeros(64)); step(); INSTRET }",
        "bits(64)",
    )
    assert tree.evaluate(scenario, "scenario()") == counted


@pytest.mark.parametrize(("enabled", "counted"), [("0b1", "0x0000000000000001"), ("0b0", "0x0000000000000000")])
def test_ptwalk_counts_a_walk_while_pmc_en_is_1(shared_tree: Any, enabled: str, counted: str) -> None:
    # A one-byte load through the paged mapping of 0x800000 starts one walk.
    tree = shared_tree(["wrcr"])
    scenario = (
        PAGED
        + f"""
        val scenario : unit -> bits(64)
        function scenario() = {{
          platform_device_base = sail_zeros(64);
          platform_device_limit = sail_zeros(64);
          paged(0x000000000080000D);
          PMC = [Mk_PMC_value(sail_zeros(64)) with EN = {enabled}];
          PTWALK = sail_zeros(64);
          let _ : bits(8) = read_memory(implicit_location(ref DS, 0x0000000000812340));
          PTWALK
        }}
    """
    )
    assert tree.evaluate(scenario, "scenario()") == counted


def test_the_deadline_timer_expires_when_the_timebase_reaches_the_deadline(shared_tree: Any) -> None:
    # The timer is armed for identity 3 two ticks ahead: the first tick leaves it armed, the second posts 3 and disarms.
    tree = shared_tree(["wrcr"])
    scenario = """
        val scenario : unit -> (bool, bool, bits(1))
        function scenario() = {
          interrupt_pending = [||];
          TIMEBASE = 0xFFFFFFFFFFFFFFFF;
          DEADLINE = 0x0000000000000001;
          DEADLINE_CONTROL = [Mk_DEADLINE_CONTROL_value(sail_zeros(64)) with ARMED = 0b1, IDENTITY = 0x000003];
          timebase_tick();
          let early = identity_in(0x000003, interrupt_pending);
          timebase_tick();
          (early, identity_in(0x000003, interrupt_pending), DEADLINE_CONTROL[ARMED])
        }
    """
    assert tree.evaluate(scenario, "scenario()") == "(false, true, 0b0)"


def test_a_cold_reset_applies_the_cold_reset_state_with_the_platform_values(shared_tree: Any) -> None:
    # Events and Time chapters, Reset sections: PC takes BOOTPC, which the platform supplies, and BOOTCFG takes its
    # platform value; TIMEBASE starts a new epoch at 0, STATUS takes 0x10, the interrupt file and the NMI are cleared
    # and the processor leaves the halted state and shutdown.
    tree = shared_tree(["wrcr"])
    scenario = """
        val scenario : unit -> (bits(64), bits(64), bits(64), bits(16), bool, bool, bool, bool)
        function scenario() = {
          TIMEBASE = 0x0000000000000099;
          STATUS = Mk_STATUS_value(0x0000);
          interrupt_pending = [|0x000003|];
          nmi_posted = true;
          halted = true;
          shutdown = true;
          cold_reset(struct {BOOTPC = 0x0000000000008000, BOOTCFG = 0x0000000000000055});
          (PC, BOOTCFG, TIMEBASE, STATUS.bits, is_empty(interrupt_pending), nmi_posted, halted, shutdown)
        }
    """
    expected = "(0x0000000000008000, 0x0000000000000055, 0x0000000000000000, 0x0010, true, false, false, false)"
    assert tree.evaluate(scenario, "scenario()") == expected


def test_instret_counts_bkpt_which_completes_before_its_event(shared_tree: Any, assembler: Assembler) -> None:
    tree = shared_tree(["bkpt"])
    scenario = stepped(
        assembler.assemble("BKPT").data,
        "PMC = [Mk_PMC_value(sail_zeros(64)) with EN = 0b1]; INSTRET = sail_zeros(64);",
        "INSTRET",
        "bits(64)",
    )
    assert tree.evaluate(scenario, "scenario()") == "0x0000000000000001"


def test_instret_counts_each_committed_iteration(shared_tree: Any, assembler: Assembler) -> None:
    # REP R2, (ADD.Q R1, R2) with R2 = 2: the REP and its two iterations commit, one in each step.
    tree = shared_tree(["repcc", "add"])
    scenario = stepped(
        assembler.assemble("REP R2, (ADD.Q R1, R2)").data,
        """PMC = [Mk_PMC_value(sail_zeros(64)) with EN = 0b1]; INSTRET = sail_zeros(64);
          REPEAT_CONTROL = Mk_REPEAT_CONTROL_value(sail_zeros(64)); R2 = 0x0000000000000002;""",
        "INSTRET",
        "bits(64)",
        steps=3,
    )
    assert tree.evaluate(scenario, "scenario()") == "0x0000000000000003"
