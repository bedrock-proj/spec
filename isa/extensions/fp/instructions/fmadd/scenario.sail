// FMADD.S F1, F2, F0
let fmadd_s : bits(26) = 0b1111100110 @ 0b0 @ 0b101 @ 0b0001 @ 0b0010 @ 0b0000

val scenario_FMADD : unit -> unit
function scenario_FMADD() = {
  reset_state();
  FLOAT[1] = 0x000000003F800001;
  FLOAT[2] = 0x000000003F7FFFFE;
  FLOAT[0] = 0x00000000BF800000;
  let r = run(long(fmadd_s, [||]));
  check("FMADD.S rounds once", committed(r) & FLOAT[0] == 0x00000000A8800000 & FFLAGS.bits == 0x0000);

  reset_state();
  FLOAT[1] = 0x0000000000000000;
  FLOAT[2] = 0x000000007F800000;
  FLOAT[0] = 0x000000007FC00001;
  let r = run(long(fmadd_s, [||]));
  check("FMADD.S zero times infinity", committed(r) & FLOAT[0] == 0x000000007FC00001 & FFLAGS.bits == 0x0010)
}
