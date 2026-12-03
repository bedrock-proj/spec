"""The Sail of the base memory instructions: fences, atomics, ordered moves, pair stores, user-domain moves and cache
maintenance, against what their descriptions and the Memory Model chapter give.
"""

from __future__ import annotations

from typing import Any

import pytest
from sail_scenarios import PAGED

# Leaves of the PAGED mapping of 0x800000 (PFN 0x200, P 1): AM in bits 4..2, U in bit 5.
_RW_USER = "0x000000000080002D"
_RW_SUPERVISOR = "0x000000000080000D"
_R_SUPERVISOR = "0x0000000000800001"
_W_SUPERVISOR = "0x0000000000800005"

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
        ("flshdcache", "isa/instructions/FLSHDCACHE", "maintain_cache(CACHE_FLUSH_DATA, address)"),
        ("wrbkdcache", "isa/instructions/WRBKDCACHE", "maintain_cache(CACHE_WRITE_BACK_DATA, address)"),
        ("invicache", "isa/instructions/INVICACHE", "maintain_cache(CACHE_INVALIDATE_INSTRUCTION, address)"),
        ("synccache", "isa/instructions/SYNCCACHE", "maintain_cache(CACHE_SYNCHRONIZE, address)"),
    ],
)
def test_a_fence_or_a_cache_maintenance_is_one_named_event(shared_tree: Any, member: str, path: str, body: str) -> None:
    # memory-system-effects (U-244): the body of a fence and of a cache maintenance is one event.
    tree = shared_tree([member])
    assert tree.reference().operations[path].body == body


@pytest.mark.parametrize("call", ["AFENCE()", "WFENCE()", "SPECFENCE()"])
def test_a_fence_changes_no_register_flag_or_memory_value(shared_tree: Any, call: str) -> None:
    tree = shared_tree(["afence", "wfence", "specfence"])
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
    ("leaf", "expected"),
    [
        # U-242: the other cache maintenances check a one-byte load; a read-only leaf passes, a write-only one fails.
        (_R_SUPERVISOR, "(SINGLE_STEP, 0x0000000000812340)"),
        (_W_SUPERVISOR, "(PAGE_PERMISSION_VIOLATION, 0x0000000000000000)"),
        ("0x0000000000000000", "(PAGE_NOT_PRESENT, 0x0000000000000000)"),
    ],
)
@pytest.mark.parametrize(
    ("member", "call", "operation"),
    [
        ("flshdcache", "FLSHDCACHE", "CACHE_FLUSH_DATA"),
        ("wrbkdcache", "WRBKDCACHE", "CACHE_WRITE_BACK_DATA"),
        ("invicache", "INVICACHE", "CACHE_INVALIDATE_INSTRUCTION"),
        ("synccache", "SYNCCACHE", "CACHE_SYNCHRONIZE"),
    ],
)
def test_a_cache_maintenance_other_than_invdcache_checks_a_load_of_one_byte(
    shared_tree: Any, member: str, call: str, operation: str, leaf: str, expected: str
) -> None:
    # Cache-Maintenance Blocks: the block of 0x812345 with a 64-byte granule is 0x812340; the bytes do not change.
    tree = shared_tree([member])
    scenario = (
        PAGED
        + f"""
        val scenario : unit -> (event, bits(64))
        function scenario() = {{
          paged({leaf});
          let location : address = implicit_location(ref DS, 0x0000000000812345);
          let raised : event = try {{ {call}(location); SINGLE_STEP }} catch {{ Event(e, _) => e }};
          let block : bits(64) = try {{ cache_block({operation}, location, user_domain()).block }} catch {{
            Event(_, _) => sail_zeros(64)
          }};
          assert(emulator_read(64, 0x0000000000812340, 8) == 0x0102030405060708);
          (raised, block)
        }}
    """
    )
    assert tree.evaluate(scenario, "scenario()") == expected


@pytest.mark.parametrize(
    ("member", "old", "value", "stored"),
    [
        ("FETCHSUB", "0x05", "0x03", "0x02"),
        ("FETCHSUB", "0x00", "0x01", "0xFF"),
        ("FETCHAND", "0x0F", "0x3C", "0x0C"),
        ("FETCHANDN", "0x0F", "0x3C", "0x03"),
        ("FETCHOR", "0x0F", "0x30", "0x3F"),
        ("FETCHXOR", "0x0F", "0x3C", "0x33"),
        ("FETCHXCHG", "0x0F", "0x30", "0x30"),
        # The B value 0x80 is -128 signed and 128 unsigned.
        ("FETCHMAXS", "0x80", "0x01", "0x01"),
        ("FETCHMAXU", "0x80", "0x01", "0x80"),
        ("FETCHMINS", "0x80", "0x01", "0x80"),
        ("FETCHMINU", "0x80", "0x01", "0x01"),
    ],
)
def test_an_atomic_fetch_returns_the_old_value_and_stores_its_result(
    shared_tree: Any, member: str, old: str, value: str, stored: str
) -> None:
    # The value register receives the old B memory value zero-extended; the byte above it does not change.
    tree = shared_tree([member.lower()])
    scenario = f"""
        val scenario : unit -> (bits(16), bits(64))
        function scenario() = {{
          {_FLAT}
          let _ = emulator_write(64, 0x0000000000002000, 2, 0xAA{old[2:]});
          R1 = 0xFFFFFFFFFFFFFF{value[2:]};
          {member}(8, MEMORY_ORDER_SEQCST, GENERAL(ref R1), implicit_location(ref DS, 0x0000000000002000));
          (emulator_read(64, 0x0000000000002000, 2), R1)
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == f"(0xAA{stored[2:]}, 0x00000000000000{old[2:]})"


@pytest.mark.parametrize(
    ("leaf", "offset", "expected"),
    [
        (_RW_SUPERVISOR, "0x0000000000812340", "(SINGLE_STEP, 0x0000000000000009, 0x0000000000000005)"),
        # An atomic operation needs read and write permission and natural alignment; a failed check changes neither
        # memory nor the value register.
        (_R_SUPERVISOR, "0x0000000000812340", "(PAGE_PERMISSION_VIOLATION, 0x0000000000000005, 0x0000000000000009)"),
        (_RW_SUPERVISOR, "0x0000000000812342", "(ALIGNMENT_FAULT, 0x0000000000000005, 0x0000000000000009)"),
    ],
)
def test_fetchxchg_stores_the_value_only_after_the_checks_of_the_atomic_access(
    shared_tree: Any, leaf: str, offset: str, expected: str
) -> None:
    tree = shared_tree(["fetchxchg"])
    scenario = (
        PAGED
        + f"""
        val scenario : unit -> (event, bits(64), bits(64))
        function scenario() = {{
          paged({leaf});
          let _ = emulator_write(64, 0x0000000000812340, 8, 0x0000000000000005);
          R1 = 0x0000000000000009;
          let raised : event = try {{
            FETCHXCHG(32, MEMORY_ORDER_RELAXED, GENERAL(ref R1), implicit_location(ref DS, {offset}));
            SINGLE_STEP
          }} catch {{ Event(found, _) => found }};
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
                     implicit_location(ref DS, {offset}));
            SINGLE_STEP
          }} catch {{ Event(found, _) => found }};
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
    shared_tree: Any, expected_high: str, offset: str, result: str
) -> None:
    tree = shared_tree(["cmpxchgp"])
    assert tree.evaluate(_cmpxchgp(expected_high, offset), "scenario()") == result


@pytest.mark.parametrize(
    ("offset", "expected"),
    [
        # The even register goes to bits 63..0, at the lower address.
        ("0x0000000000002000", "(SINGLE_STEP, 0x1111111111111111, 0x2222222222222222)"),
        # A misaligned pair store raises ALIGNMENT_FAULT and writes no byte.
        ("0x0000000000002008", "(ALIGNMENT_FAULT, 0x0000000000000000, 0x0000000000000000)"),
    ],
)
def test_stp_stores_the_pair_as_one_aligned_16_byte_value(shared_tree: Any, offset: str, expected: str) -> None:
    tree = shared_tree(["stp"])
    scenario = f"""
        val scenario : unit -> (event, bits(64), bits(64))
        function scenario() = {{
          {_FLAT}
          let _ = emulator_write(64, 0x0000000000002000, 8, 0x0000000000000000);
          let _ = emulator_write(64, 0x0000000000002008, 8, 0x0000000000000000);
          let _ = emulator_write(64, 0x0000000000002010, 8, 0x0000000000000000);
          R2 = 0x1111111111111111;
          R3 = 0x2222222222222222;
          let raised : event = try {{
            STP(GENERAL_PAIR((ref R2, ref R3)), implicit_location(ref DS, {offset}));
            SINGLE_STEP
          }} catch {{ Event(found, _) => found }};
          (raised, emulator_read(64, {offset}, 8), emulator_read(64, {offset} + 0x0000000000000008, 8))
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == expected


def test_movacq_zero_extends_the_loaded_value_and_movrel_stores_at_the_size(shared_tree: Any) -> None:
    tree = shared_tree(["movacq", "movrel"])
    scenario = f"""
        val scenario : unit -> (bits(64), bits(64))
        function scenario() = {{
          {_FLAT}
          let _ = emulator_write(64, 0x0000000000002000, 8, 0x1122334455668899);
          R1 = 0xFFFFFFFFFFFFFFFF;
          MOVACQ(16, implicit_location(ref DS, 0x0000000000002000), GENERAL(ref R1));
          R2 = 0xAAAAAAAAAAAAABCD;
          MOVREL(16, GENERAL(ref R2), implicit_location(ref DS, 0x0000000000002002));
          (R1, emulator_read(64, 0x0000000000002000, 8))
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == "(0x0000000000008899, 0x11223344ABCD8899)"


_XCHG = (
    PAGED
    + """
    val exchange : (bits(64), int) -> (event, bits(64), bits(64))
    function exchange(leaf, form) = {
      paged(leaf);
      let location : address = implicit_location(ref DS, 0x0000000000812340);
      R1 = 0x00000000000000AA;
      R2 = 0x00000000000000BB;
      let raised : event = try {
        if form == 0 then XCHG(64, GENERAL(ref R1), GENERAL(ref R2))
        else if form == 1 then XCHG(64, GENERAL(ref R1), Memory(location))
        else XCHG(64, Memory(location), GENERAL(ref R1));
        SINGLE_STEP
      } catch { Event(found, _) => found };
      (raised, R1, if form == 0 then R2 else emulator_read(64, 0x0000000000812340, 8))
    }
"""
)


@pytest.mark.parametrize(
    ("leaf", "form", "expected"),
    [
        (_RW_SUPERVISOR, 0, "(SINGLE_STEP, 0x00000000000000BB, 0x00000000000000AA)"),
        (_RW_SUPERVISOR, 1, "(SINGLE_STEP, 0x0102030405060708, 0x00000000000000AA)"),
        (_RW_SUPERVISOR, 2, "(SINGLE_STEP, 0x0102030405060708, 0x00000000000000AA)"),
        # The load passes and the store fails on a read-only leaf: XCHG commits neither destination, in either order of
        # its operands.
        (_R_SUPERVISOR, 1, "(PAGE_PERMISSION_VIOLATION, 0x00000000000000AA, 0x0102030405060708)"),
        (_R_SUPERVISOR, 2, "(PAGE_PERMISSION_VIOLATION, 0x00000000000000AA, 0x0102030405060708)"),
    ],
)
def test_xchg_exchanges_its_operands_and_commits_both_destinations_together(
    shared_tree: Any, leaf: str, form: int, expected: str
) -> None:
    tree = shared_tree(["xchg"])
    assert tree.evaluate(_XCHG, f"exchange({leaf}, {form})") == expected


_USER_MOVE = (
    PAGED
    + """
    val move : (bits(64), int) -> (event, bits(64), bits(64))
    function move(leaf, instruction) = {
      paged(leaf);
      let user : address = implicit_location(ref DS, 0x0000000000812340);
      let current : address = implicit_location(ref DS, 0x0000000000812348);
      let _ = emulator_write(64, 0x0000000000812348, 8, 0x1111111111111111);
      R1 = 0x2222222222222222;
      let raised : event = try {
        if instruction == 0 then MOVCU(64, GENERAL(ref R1), Memory(user))
        else if instruction == 1 then MOVUC(64, Memory(user), GENERAL(ref R1))
        else if instruction == 2 then MOVUU(64, Memory(current), Memory(user))
        else MOVUC(64, Memory(current), Memory(user));
        SINGLE_STEP
      } catch { Event(found, _) => found };
      (raised, R1, emulator_read(64, 0x0000000000812340, 8))
    }
"""
)


@pytest.mark.parametrize(
    ("leaf", "instruction", "expected"),
    [
        (_RW_USER, 0, "(SINGLE_STEP, 0x2222222222222222, 0x2222222222222222)"),
        (_RW_USER, 1, "(SINGLE_STEP, 0x0102030405060708, 0x0102030405060708)"),
        (_RW_USER, 2, "(SINGLE_STEP, 0x2222222222222222, 0x1111111111111111)"),
        # A supervisor-only leaf denies each access in the user domain, also from supervisor mode.
        (_RW_SUPERVISOR, 0, "(PAGE_PERMISSION_VIOLATION, 0x2222222222222222, 0x0102030405060708)"),
        (_RW_SUPERVISOR, 1, "(PAGE_PERMISSION_VIOLATION, 0x2222222222222222, 0x0102030405060708)"),
        (_RW_SUPERVISOR, 2, "(PAGE_PERMISSION_VIOLATION, 0x2222222222222222, 0x0102030405060708)"),
    ],
)
def test_a_user_access_move_accesses_its_user_operand_in_the_user_domain(
    shared_tree: Any, leaf: str, instruction: int, expected: str
) -> None:
    # The PAGED state is in supervisor mode; both locations are in the mapped page.
    tree = shared_tree(["movcu", "movuc", "movuu"])
    assert tree.evaluate(_USER_MOVE, f"move({leaf}, {instruction})") == expected


def test_movuc_writes_its_destination_in_the_current_domain(shared_tree: Any) -> None:
    # MOVUC reads its source in the user domain; its memory destination is in the current domain, which a
    # supervisor-only leaf permits in supervisor mode.
    tree = shared_tree(["movcu", "movuc", "movuu"])
    scenario = (
        PAGED
        + f"""
        val scenario : unit -> (event, bits(64))
        function scenario() = {{
          paged({_RW_SUPERVISOR});
          let location : address = implicit_location(ref DS, 0x0000000000812340);
          R1 = 0x3333333333333333;
          let raised : event = try {{ MOVUC(64, GENERAL(ref R1), Memory(location)); SINGLE_STEP }} catch {{
            Event(found, _) => found
          }};
          (raised, emulator_read(64, 0x0000000000812340, 8))
        }}
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "(SINGLE_STEP, 0x3333333333333333)"


_RX_USER = "0x0000000000800031"
_RX_SUPERVISOR = "0x0000000000800011"

_DOMAIN_ACCESS = (
    PAGED
    + """
    val access : (bits(64), bits(1), int) -> (event, bits(1))
    function access(leaf, mode, kind) = {
      paged(leaf);
      CS = Mk_SEGMENT_value(0x0000000000003FFE);
      STATUS = [STATUS with PM = mode];
      let location : address = implicit_location(ref DS, 0x0000000000812340);
      R1 = 0x0000000000000011;
      try {
        if kind == 0 then MOV(64, Memory(location), GENERAL(ref R1))
        else if kind == 1 then MOV(64, GENERAL(ref R1), Memory(location))
        else if kind == 2 then FETCHXCHG(64, MEMORY_ORDER_RELAXED, GENERAL(ref R1), location)
        else if kind == 3 then SYNCCACHE(location)
        else { let _ = fetch_record(0x0000000000812340); () };
        (SINGLE_STEP, 0b0)
      } catch { Event(raised, payload) => (raised, Mk_PAGE_ERROR_CODE(payload.ERROR_CODE)[USER_DOMAIN]) }
    }
"""
)


@pytest.mark.parametrize(
    ("leaf", "mode", "kind", "expected"),
    [
        # U-280: an access in the supervisor domain needs effective permissions without user-domain permission: a load,
        # a store, an atomic, a cache maintenance and an instruction fetch.
        (_RW_USER, "0b1", 0, "(PAGE_PERMISSION_VIOLATION, 0b0)"),
        (_RW_USER, "0b1", 1, "(PAGE_PERMISSION_VIOLATION, 0b0)"),
        (_RW_USER, "0b1", 2, "(PAGE_PERMISSION_VIOLATION, 0b0)"),
        (_RW_USER, "0b1", 3, "(PAGE_PERMISSION_VIOLATION, 0b0)"),
        (_RX_USER, "0b1", 4, "(PAGE_PERMISSION_VIOLATION, 0b0)"),
        (_RW_SUPERVISOR, "0b1", 0, "(SINGLE_STEP, 0b0)"),
        (_RW_SUPERVISOR, "0b1", 1, "(SINGLE_STEP, 0b0)"),
        (_RW_SUPERVISOR, "0b1", 2, "(SINGLE_STEP, 0b0)"),
        (_RW_SUPERVISOR, "0b1", 3, "(SINGLE_STEP, 0b0)"),
        (_RX_SUPERVISOR, "0b1", 4, "(SINGLE_STEP, 0b0)"),
        # An access in the user domain needs user-domain permission.
        (_RW_USER, "0b0", 0, "(SINGLE_STEP, 0b0)"),
        (_RW_SUPERVISOR, "0b0", 0, "(PAGE_PERMISSION_VIOLATION, 0b1)"),
    ],
)
def test_each_domain_needs_its_own_user_domain_permission(
    shared_tree: Any, leaf: str, mode: str, kind: int, expected: str
) -> None:
    tree = shared_tree(["mov", "fetchxchg", "synccache"])
    assert tree.evaluate(_DOMAIN_ACCESS, f"access({leaf}, {mode}, {kind})") == expected


_USER_DOMAIN_INSTRUCTION = (
    PAGED
    + """
    val run : (bits(64), int) -> (event, bits(1), bits(64))
    function run(leaf, instruction) = {
      paged(leaf);
      wait_monitor = if instruction == 3 then Some(0x0000000000812340) else None();
      let location : address = implicit_location(ref DS, 0x0000000000812340);
      R1 = 0x0102030405060708;
      R2 = 0x1111111111111111;
      let (raised, domain) : (event, bits(1)) = try {
        if instruction == 0 then UCMPXCHG(64, MEMORY_ORDER_SEQCST, GENERAL(ref R1), GENERAL(ref R2), location)
        else if instruction == 1 then UFETCHADD(64, MEMORY_ORDER_SEQCST, GENERAL(ref R2), location)
        else if instruction == 2 then UWAIT(64, GENERAL(ref R1), location)
        else if instruction == 3 then UWAKE(location)
        else USYNCCACHE(location);
        (SINGLE_STEP, 0b0)
      } catch { Event(found, payload) => (found, Mk_PAGE_ERROR_CODE(payload.ERROR_CODE)[USER_DOMAIN]) };
      let monitor : bits(64) = match wait_monitor { Some(physical) => physical, None() => sail_zeros(64) };
      let memory : bits(64) = emulator_read(64, 0x0000000000812340, 8);
      (raised, domain, if instruction == 2 | instruction == 3 then monitor else memory)
    }
"""
)


@pytest.mark.parametrize(
    ("leaf", "instruction", "expected"),
    [
        # U-280: in supervisor mode, each user-domain instruction makes the operation of its counterpart on a page with
        # user-domain permission. UCMPXCHG stores desired, UFETCHADD stores the sum, UWAIT arms the monitor, UWAKE
        # disarms it, and USYNCCACHE changes no byte.
        (_RW_USER, 0, "(SINGLE_STEP, 0b0, 0x1111111111111111)"),
        (_RW_USER, 1, "(SINGLE_STEP, 0b0, 0x1213141516171819)"),
        (_RW_USER, 2, "(SINGLE_STEP, 0b0, 0x0000000000812340)"),
        (_RW_USER, 3, "(SINGLE_STEP, 0b0, 0x0000000000000000)"),
        (_RW_USER, 4, "(SINGLE_STEP, 0b0, 0x0102030405060708)"),
        # A page without user-domain permission denies the access in the user domain, and nothing changes.
        (_RW_SUPERVISOR, 0, "(PAGE_PERMISSION_VIOLATION, 0b1, 0x0102030405060708)"),
        (_RW_SUPERVISOR, 1, "(PAGE_PERMISSION_VIOLATION, 0b1, 0x0102030405060708)"),
        (_RW_SUPERVISOR, 2, "(PAGE_PERMISSION_VIOLATION, 0b1, 0x0000000000000000)"),
        (_RW_SUPERVISOR, 3, "(PAGE_PERMISSION_VIOLATION, 0b1, 0x0000000000812340)"),
        (_RW_SUPERVISOR, 4, "(PAGE_PERMISSION_VIOLATION, 0b1, 0x0102030405060708)"),
    ],
)
def test_a_user_domain_instruction_makes_its_counterparts_operation_in_the_user_domain(
    shared_tree: Any, leaf: str, instruction: int, expected: str
) -> None:
    tree = shared_tree(["ucmpxchg", "ufetchadd", "uwait", "uwake", "usynccache"])
    assert tree.evaluate(_USER_DOMAIN_INSTRUCTION, f"run({leaf}, {instruction})") == expected


@pytest.mark.parametrize(
    ("member", "path", "body"),
    [
        ("prefetchnt", "isa/instructions/PREFETCHNT", "prefetch(PREFETCH_NON_TEMPORAL, src)"),
        ("movnt", "isa/instructions/MOVNT", "non_temporal(dst);\nwrite(dst, read(src))"),
    ],
)
def test_a_hint_is_a_named_implementation_function(shared_tree: Any, member: str, path: str, body: str) -> None:
    # U-249: a hint is a named implementation function with an empty body.
    tree = shared_tree([member])
    assert tree.reference().operations[path].body == body


def test_prefetchnt_makes_no_access_and_raises_no_event(shared_tree: Any) -> None:
    # The hint makes no access: an address of no present leaf raises no event, and no register or memory value changes.
    tree = shared_tree(["prefetchnt"])
    scenario = (
        PAGED
        + """
        val scenario : unit -> (event, bool)
        function scenario() = {
          paged(0x0000000000000000);
          R1 = 0x0000000000000011;
          let raised : event = try {
            PREFETCHNT(implicit_location(ref DS, 0x0000000000812345));
            SINGLE_STEP
          } catch { Event(found, _) => found };
          (raised, R1 == 0x0000000000000011 & emulator_read(64, 0x0000000000812340, 8) == 0x0102030405060708)
        }
    """
    )
    assert tree.evaluate(scenario, "scenario()") == "(SINGLE_STEP, true)"


@pytest.mark.parametrize(
    ("leaf", "expected"),
    [
        # MOVNT stores the low W of the register; the bytes around it keep their values.
        (_RW_SUPERVISOR, "(SINGLE_STEP, 0x010203040506ABCD)"),
        # The store makes the checks of an ordinary store: a read-only leaf writes no byte.
        (_R_SUPERVISOR, "(PAGE_PERMISSION_VIOLATION, 0x0102030405060708)"),
    ],
)
def test_movnt_stores_the_register_at_the_size_as_an_ordinary_store(shared_tree: Any, leaf: str, expected: str) -> None:
    tree = shared_tree(["movnt"])
    scenario = (
        PAGED
        + f"""
        val scenario : unit -> (event, bits(64))
        function scenario() = {{
          paged({leaf});
          R1 = 0xFFFFFFFFFFFFABCD;
          let raised : event = try {{
            MOVNT(16, GENERAL(ref R1), Memory(implicit_location(ref DS, 0x0000000000812340)));
            SINGLE_STEP
          }} catch {{ Event(found, _) => found }};
          (raised, emulator_read(64, 0x0000000000812340, 8))
        }}
    """
    )
    assert tree.evaluate(scenario, "scenario()") == expected


# MMIO: without paging, 0x9000 is a device address.
_MMIO = """
          pabits = 40;
          PTCR = Mk_PTCR_value(sail_zeros(64));
          platform_device_base = 0x0000000000009000;
          platform_device_limit = 0x000000000000A000;
          STATUS = [Mk_STATUS_value(0x0000) with PM = 0b1];
          DS = Mk_SEGMENT_value(0x0000000000003FFE);
          let _ = emulator_write(64, 0x0000000000009000, 8, 0x1111111111111111);
"""


def test_an_mmio_access_of_a_repeat_iteration_is_rejected(shared_tree: Any) -> None:
    # The store of an iteration raises UNSUPPORTED_MMIO_OPERATION and the device keeps its value.
    tree = shared_tree(["wrcr"])
    scenario = f"""
        val scenario : unit -> (event, bits(64))
        function scenario() = {{
          {_MMIO}
          REPEAT_CONTROL = [Mk_REPEAT_CONTROL_value(sail_zeros(64)) with ACTIVE = 0b1];
          let raised : event = try {{
            write_memory(implicit_location(ref DS, 0x0000000000009000), 0x2222222222222222);
            SINGLE_STEP
          }} catch {{ Event(e, _) => e }};
          (raised, emulator_read(64, 0x0000000000009000, 8))
        }}
    """
    assert tree.evaluate(scenario, "scenario()") == "(UNSUPPORTED_MMIO_OPERATION, 0x1111111111111111)"


def test_xchg_rejects_an_mmio_second_operand(shared_tree: Any) -> None:
    # Form 1: XCHG.Q R1, [0x9000]. XCHG reads and writes the memory operand, so MMIO does not allow it (U-257).
    tree = shared_tree(["xchg"])
    scenario = f"""
        val scenario : unit -> (event, bits(64), bits(64))
        function scenario() = {{
          {_MMIO}
          R1 = 0x0000000000000033;
          let raised : event = try {{
            XCHG(64, GENERAL(ref R1), Memory(implicit_location(ref DS, 0x0000000000009000)));
            SINGLE_STEP
          }} catch {{ Event(e, _) => e }};
          (raised, R1, emulator_read(64, 0x0000000000009000, 8))
        }}
    """
    expected = "(UNSUPPORTED_MMIO_OPERATION, 0x0000000000000033, 0x1111111111111111)"
    assert tree.evaluate(scenario, "scenario()") == expected
