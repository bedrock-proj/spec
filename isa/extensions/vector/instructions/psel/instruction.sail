val PSEL : (operand(PREDICATE_width), operand(PREDICATE_width), operand(PREDICATE_width)) -> unit
function PSEL(control, src, dst) = {
  let selection = read(control);
  write(dst, packed_predicate((read(src) & selection) | (read(dst) & not(selection))))
}
