val VTOP : (operand(64), operand(64)) -> unit
function VTOP(src, dst) = {
  match query_translation(read(src)) {
    Some(physical) => {
      write(dst, physical);
      write_flags_VTOP(0b1)
    },
    None() => {
      write(dst, zeros());
      write_flags_VTOP(0b0)
    },
  }
}
