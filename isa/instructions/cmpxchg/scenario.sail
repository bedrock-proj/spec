// CMPXCHG.Q/RELAXED R1, R2, [R3]
let cmpxchg_q : bits(34) = 0b11111100010100 @ 0b11 @ 0b000 @ 0b0001 @ 0b0010 @ 0b0000011

val scenario_CMPXCHG : unit -> unit
function scenario_CMPXCHG() = {
  reset_state();
  physical_write(0x0000000000002000, 8, 0x0000000000000005);
  set_gpr(1, 0x0000000000000005);
  set_gpr(2, 0x0000000000000009);
  set_gpr(3, 0x0000000000002000);
  let r = run(extralong(cmpxchg_q, [||]));
  check("CMPXCHG equal", committed(r) & physical_read(0x0000000000002000, 8) == 0x0000000000000009
    & gpr(1) == 0x0000000000000005 & FLAGS[Z] == 0b1);

  reset_state();
  physical_write(0x0000000000002000, 8, 0x0000000000000007);
  set_gpr(1, 0x0000000000000005);
  set_gpr(2, 0x0000000000000009);
  set_gpr(3, 0x0000000000002000);
  let r = run(extralong(cmpxchg_q, [||]));
  check("CMPXCHG different", committed(r) & physical_read(0x0000000000002000, 8) == 0x0000000000000007
    & gpr(1) == 0x0000000000000007 & FLAGS[Z] == 0b0);

  reset_state();
  set_gpr(1, 0x0000000000000005);
  set_gpr(3, 0x0000000000002004);
  let r = run(extralong(cmpxchg_q, [||]));
  check("CMPXCHG misaligned", raised(r, ALIGNMENT_FAULT) & gpr(1) == 0x0000000000000005);

  // The field value of order comes before the compact selector in the decode order.
  reset_state();
  let r = run(extralong(0b11111100010100 @ 0b11 @ 0b101 @ 0b0001 @ 0b0010 @ 0b0011001, [||]));
  check("CMPXCHG decode order", raised(r, RESERVED_INSTRUCTION_ENCODING))
}
