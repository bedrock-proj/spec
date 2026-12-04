val scenario_ADD : unit -> unit
function scenario_ADD() = {
  // ADD.B with the immediate 0x90 adds to the B value 0x78 of R1 and zero-extends the sum 0x08.
  reset_state();
  set_gpr(1, 0x1234567812345678);
  let r = run(medium(0b01001 @ 0b00 @ 0b0001 @ 0b0011100, [|0x90|]));
  check("ADD.B imm8s to R1", committed(r) & gpr(1) == 0x0000000000000008);

  // ADD.Q with the signed 16-bit immediate 0xFFF8 adds -8 to SP.
  reset_state();
  SP = 0x0000000000008000;
  let r = run(medium(0b111011110000000000, [|0xF8, 0xFF|]));
  check("ADD.Q imm16s to SP", committed(r) & SP == 0x0000000000007FF8);

  // A store outside the DS window raises SEGMENT_BOUNDS_VIOLATION, and the postincrement of R2 does not commit.
  reset_state();
  DS = 0x0000000000001400;
  set_gpr(2, 0x0000000000005000);
  let r = run(medium(0b00001 @ 0b11 @ 0b0001 @ 0b0110100, [|0b10010100|]));
  check("ADD.Q to [R2++] outside DS", raised(r, SEGMENT_BOUNDS_VIOLATION) & gpr(2) == 0x0000000000005000);

  // An encoded length shorter than the required length raises TRUNCATED_INSTRUCTION.
  reset_state();
  SP = 0x0000000000008000;
  let r = run(medium(0b111011110000000001, [||]));
  check("ADD.Q imm32s truncated", raised(r, TRUNCATED_INSTRUCTION) & SP == 0x0000000000008000)
}
