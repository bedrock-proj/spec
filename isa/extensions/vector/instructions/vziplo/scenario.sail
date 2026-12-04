// VZIPLO P1, V2, V1 at a size
val vziplo : bits(2) -> list(bits(8))
function vziplo(z) = extralong(0b11111101111010111 @ z @ 0b0 @ 0b0001 @ 0b00010 @ 0b00001, [||])

val scenario_VZIPLO : unit -> unit
function scenario_VZIPLO() = {
  reset_state();
  foreach (i from 0 to 3) {
    VECTOR[1] = set_element(VECTOR[1], L, i, get_slice_int(64, 160 + i, 0));
    VECTOR[2] = set_element(VECTOR[2], L, i, get_slice_int(64, 176 + i, 0))
  };
  PREDICATE[1] = sail_zero_extend(0x111, 256);
  let r = run(vziplo(0b10));
  let v = VECTOR[1];
  check("VZIPLO.L", committed(r) & element(v, L, 0) == 0x00000000000000A0 & element(v, L, 1) == 0x00000000000000B0
    & element(v, L, 2) == 0x00000000000000A1 & element(v, L, 3) == 0x00000000000000A3);

  reset_state();
  VSTATUS = Mk_VSTATUS_value(0x0000);
  let r = run(vziplo(0b11));
  check("VZIPLO.Q with one element", raised(r, RESERVED_INSTRUCTION_ENCODING))
}
