// FADD.S F1, F0
let fadd_s : bits(18) = 0b101000 @ 0b0 @ 0b010 @ 0b0001 @ 0b0000

val fadd_case : (bits(64), bits(64), bits(16)) -> step_result
function fadd_case(dst, src, fstatus) = {
  reset_state();
  FSTATUS = Mk_FSTATUS_value(fstatus);
  FLOAT[0] = dst;
  FLOAT[1] = src;
  run(medium(fadd_s, [||]))
}

val scenario_FADD : unit -> unit
function scenario_FADD() = {
  let r = fadd_case(0x000000003F800000, 0x00000000BF800000, 0x0000);
  check("FADD.S 1 + -1", committed(r) & FLOAT[0] == 0x0000000000000000);

  let r = fadd_case(0x000000003F800000, 0x00000000BF800000, 0x0040);
  check("FADD.S 1 + -1 toward negative", committed(r) & FLOAT[0] == 0x0000000080000000);

  let r = fadd_case(0x000000003F800000, 0x0000000033800000, 0x0000);
  check("FADD.S 1 + 2^-24", committed(r) & FLOAT[0] == 0x000000003F800000 & FFLAGS.bits == 0x0001);

  let r = fadd_case(0x000000007F800000, 0x00000000FF800000, 0x0000);
  check("FADD.S inf + -inf", committed(r) & FLOAT[0] == 0x000000007FC00000 & FFLAGS.bits == 0x0010);

  let r = fadd_case(0x000000007F800000, 0x00000000FF800000, 0x0010);
  check("FADD.S inf + -inf with NV_EN", raised(r, FLOATING_POINT_EXCEPTION) & FLOAT[0] == 0x000000007F800000)
}
