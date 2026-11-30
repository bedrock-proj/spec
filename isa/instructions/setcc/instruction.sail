val SETcc : (CONDITION_CODE, operand(64)) -> unit
function SETcc(cc, dst) = {
  write(dst, if condition_holds(cc) then integer_bits(1) else zeros())
}
