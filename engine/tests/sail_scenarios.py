"""Sail scenario helpers that the Sail model tests share: the bytes and record of an encoding, stores to physical
memory, the state that a fetch, a step, an event entry or a paged access needs, and the Sail reference of a tree.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from bedrock.document.sail import sail_reference


def reference_of(tree: Any, tmp_path: Path) -> Any:
    return sail_reference(tree.load(), tree.root, tmp_path / "sail")


def instruction_record(framing: str, opcode: str, payload: bytes = b"") -> str:
    """The instruction record of an encoding: framing and opcode bits from bit 7 of byte 0, then the payload bytes,
    byte i in bits 8i + 7 .. 8i of a 136-bit value.
    """
    bits = framing + opcode
    data = int(bits, 2).to_bytes(len(bits) // 8, "big") + payload
    return f"0x{sum(byte << 8 * index for index, byte in enumerate(data)):034X}"


# An implementation with every extension of the directory.
ALL_EXTENSIONS = "CPUID_EXTENSION_DIRECTORY_FEATURES = Mk_CPUID_EXTENSION_DIRECTORY_FEATURES_value(0x000000000000003F);"


ENTRY_STATE = """
    val ready : unit -> unit
    function ready() = {
      pabits = 40;
      platform_device_base = sail_zeros(64);
      platform_device_limit = sail_zeros(64);
      PTCR = Mk_PTCR_value(sail_zeros(64));
      ECR = [Mk_ECR_value(sail_zeros(64)) with V = 0b1];
      EPC = 0x0000000000001000;
      ECS = Mk_SEGMENT_value(0x0000000000003FFE);
      EDS = Mk_SEGMENT_value(0x0000000000003FFE);
      EXS = Mk_SEGMENT_value(0x0000000000003FFE);
      XS = Mk_SEGMENT_value(0x0000000000003FFE);
      SS = Mk_SEGMENT_value(0x0000000000003FFE);
      SSS = Mk_SEGMENT_value(0x0000000000003FFE);
      FSS = Mk_SEGMENT_value(0x0000000000003FFE);
      SSP = 0x0000000000080000;
      FSP = 0x0000000000090000;
      DFA = 0b0;
      shutdown = false
    }
"""


FETCH_STATE = """
    val fetch_ready : unit -> unit
    function fetch_ready() = {
      pabits = 40;
      platform_device_base = sail_zeros(64);
      platform_device_limit = sail_zeros(64);
      PTCR = Mk_PTCR_value(sail_zeros(64));
      CS = Mk_SEGMENT_value(0x0000000000003FFE);
      STATUS = [Mk_STATUS_value(0x0000) with PM = 0b1];
      CPUID_EXTENSION_DIRECTORY_FEATURES = Mk_CPUID_EXTENSION_DIRECTORY_FEATURES_value(0x000000000000003F)
    }
"""


def encoded(framing: str, opcode: str, payload: bytes = b"") -> bytes:
    """The bytes of an encoding in memory order: framing and opcode bits from bit 7 of byte 0, then the payload."""
    bits = framing + opcode
    return int(bits, 2).to_bytes(len(bits) // 8, "big") + payload


def store(address: int, data: bytes) -> str:
    """Sail that writes data to physical memory at address."""
    value = int.from_bytes(data, "little")
    return f"let _ = emulator_write(64, 0x{address:016X}, {len(data)}, 0x{value:0{2 * len(data)}X});"


def execute_in_mode(instruction: bytes, mode: str, setup: str, read: str) -> str:
    """A scenario that makes setup, fetches the instruction at 0x3000, executes it with STATUS.PM = mode, and gives the
    event or SINGLE_STEP, and read.
    """
    return (
        FETCH_STATE
        + f"""
        val scenario : unit -> (event, bits(64))
        function scenario() = {{
          fetch_ready();
          {setup}
          {store(0x3000, instruction)}
          PC = 0x0000000000003000;
          let instruction = fetch_instruction();
          STATUS = [STATUS with PM = {mode}];
          let raised : event = try {{ execute(instruction); SINGLE_STEP }} catch {{ Event(e) => e }};
          (raised, {read})
        }}
    """
    )


# A paged state: the L3 root table at 0x100000 points to the L2 table at 0x104000, whose entry 1 maps 0x800000 with the
# leaf of the scenario (Paging example).
PAGED = """
    val paged : bits(64) -> unit
    function paged(leaf) = {
      pabits = 40;
      maintenance_granule_bytes = 64;
      STATUS = Mk_STATUS_value(0x0010);
      DS = Mk_SEGMENT_value(0x0000000000003FFE);
      descriptor_write(1048576, 0x000000000010403F);
      descriptor_write(1064968, leaf);
      PTCR = Mk_PTCR_value(0x0000000000100005);
      let _ = emulator_write(64, 0x0000000000812340, 8, 0x0102030405060708)
    }
"""


STEP_STATE = """
    val step_ready : unit -> unit
    function step_ready() = {
      ICAP = Mk_ICAP_value(sail_zeros(64));
      interrupt_pending = [||];
      interrupt_enabled = [||];
      nmi_posted = false;
      LKH = sail_zeros(64);
      LKL = sail_zeros(64);
      LANDING_PENDING = 0b0;
      REPEAT_CONTROL = Mk_REPEAT_CONTROL_value(sail_zeros(64));
      CS = Mk_SEGMENT_value(0x0000000000003FFE);
      UCTL = Mk_UCTL_value(sail_zeros(64))
    }
"""
