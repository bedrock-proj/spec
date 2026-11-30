val RET : unit -> unit
function RET() = {
  if LPA[A] == 0b1 then {
    SP = SP + (if LPA[PA] == sail_zeros(63) then 0x0000000000000008 else 0x0000000000000010);
    set_next_pc(LPC);
    LPC = sail_zeros(64);
    LPA = Mk_LPA_value(sail_zeros(64))
  } else {
    let record = read_NEAR_RETURN();
    release_NEAR_RETURN();
    set_next_pc(record.PC)
  }
}
