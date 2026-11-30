val BPNONE : (operand(PREDICATE_width), operand(64)) -> unit
function BPNONE(src, target) = {
  if packed_predicate(read(src)) == zeros() then match target {
    Relative(displacement) => set_next_pc(PC + displacement),
    _ => {
      set_next_pc(read(target));
      indirect_transfer()
    },
  }
}
