val Jcc : forall 'n, 'n in {32, 64}. (int('n), CONDITION_CODE, operand('n)) -> unit
function Jcc(size, cc, target) = {
  if condition_holds(cc) then match target {
    Relative(displacement) => set_next_pc(PC + displacement),
    _ => {
      set_next_pc(zero_extend(read(target)));
      indirect_transfer()
    },
  }
}
