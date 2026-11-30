"""Sail scenarios of the system instructions: their results and events as their descriptions and chapters give."""

from __future__ import annotations

from typing import Any

from sail_scenarios import FETCH_STATE, PAGED, encoded, store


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
