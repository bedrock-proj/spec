val scenario_CALL : unit -> unit
function scenario_CALL() = {
  // CALL R3 at 0x401000 writes the continuation 0x401003 below SP.
  reset_state();
  PC = 0x0000000000401000;
  SP = 0x0000000000007FF0;
  set_gpr(3, 0x0000000000402000);
  let r = run(medium(0b11101101000010 @ 0b0011, [||]));
  check("CALL R3", committed(r) & PC == 0x0000000000402000 & SP == 0x0000000000007FE8
    & physical_read(0x0000000000007FE8, 8) == 0x0000000000401003);

  // A resident continuation makes CALL raise INVALID_CONTROL_TRANSITION before it accesses the stack.
  reset_state();
  SP = 0x0000000000007FF0;
  LPA = [LPA with A = 0b1];
  set_gpr(3, 0x0000000000402000);
  let r = run(medium(0b11101101000010 @ 0b0011, [||]));
  check("CALL with LPA.A", raised(r, INVALID_CONTROL_TRANSITION) & SP == 0x0000000000007FF0)
}
