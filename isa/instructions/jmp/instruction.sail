val JMP : forall 'n, 'n in {32, 64}. (int('n), operand('n)) -> unit
function JMP(size, target) = {
  match target {
    Relative(displacement) => set_next_pc(PC + displacement),
    _ => {
      set_next_pc(zero_extend(read(target)));
      indirect_transfer()
    },
  }
}
