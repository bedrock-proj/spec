val RET : unit -> unit
function RET() = {
  if LPA[A] == 0b1 then {
    SP = SP + (if LPA[PA] == zeros() then 0x0000000000000008 else 0x0000000000000010);
    set_next_pc(LPC);
    LPC = zeros();
    LPA[A] = 0b0;
    LPA[PA] = zeros()
  } else {
    let record = read_NEAR_RETURN();
    release_NEAR_RETURN();
    set_next_pc(record.PC)
  }
}
