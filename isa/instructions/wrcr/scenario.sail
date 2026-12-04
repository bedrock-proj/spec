val wrcr : (bits(4), bits(16)) -> list(bits(8))
function wrcr(s, selector) = medium(0b11101101010001 @ s, [|selector[7 .. 0], selector[15 .. 8]|])

val scenario_WRCR : unit -> unit
function scenario_WRCR() = {
  reset_state();
  set_gpr(1, 0x0000000000070001);
  let r = run(wrcr(0b0001, 0x0001));
  check("WRCR ASCR", committed(r) & ASCR.bits == 0x0000000000070001);

  reset_state();
  let r = run(wrcr(0b0001, 0x0003));
  check("WRCR unassigned selector", raised(r, INVALID_CONTROL_SELECTOR));

  reset_state();
  set_gpr(1, 0x8000000000000000);
  let r = run(wrcr(0b0001, 0x0000));
  check("WRCR PTCR reserved bit", raised(r, RESERVED_CONTROL_BITS));

  reset_state();
  set_gpr(1, 0x0000000000000001);
  let r = run(wrcr(0b0001, 0x0000));
  check("WRCR PTCR TT value", raised(r, INVALID_CONTROL_VALUE) & PTCR.bits == 0x0000000000000000);

  reset_state();
  STATUS = Mk_STATUS_value(0x0000);
  set_gpr(1, 0x0000000000070001);
  let r = run(wrcr(0b0001, 0x0001));
  check("WRCR in user mode", raised(r, PRIVILEGE_VIOLATION) & ASCR.bits == 0x0000000000000000)
}
