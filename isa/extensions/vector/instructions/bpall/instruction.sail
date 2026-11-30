val BPALL : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(64)) -> unit
function BPALL(size, src, target) = {
  let count = element_count(size);
  let elements = predicate_elements(count, size, read(src));
  var all : bool = true;
  foreach (i from 0 to count - 1) if not(elements[i]) then all = false;
  if all then match target {
    Relative(displacement) => set_next_pc(PC + displacement),
    _ => {
      set_next_pc(read(target));
      indirect_transfer()
    },
  }
}
