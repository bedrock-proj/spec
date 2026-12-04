val scenario_Jcc : unit -> unit
function scenario_Jcc() = {
  // Jcc NE with the displacement -16 at 0x401000.
  reset_state();
  PC = 0x0000000000401000;
  let r = run(short(0b11 @ 0b0011 @ 0xF0));
  check("Jcc NE taken", committed(r) & PC == 0x0000000000400FF0);

  reset_state();
  PC = 0x0000000000401000;
  FLAGS = [FLAGS with Z = 0b1];
  let r = run(short(0b11 @ 0b0011 @ 0xF0));
  check("Jcc NE not taken", committed(r) & PC == 0x0000000000401002);

  // Jcc.L EQ reads the L value of R2 and zero-extends it.
  reset_state();
  set_gpr(2, 0xFFFFFFFF80001000);
  FLAGS = [FLAGS with Z = 0b1];
  let r = run(long(0b11110110011000001 @ 0b0 @ 0b0010 @ 0b0010, [||]));
  check("Jcc.L EQ register target", committed(r) & PC == 0x0000000080001000)
}
