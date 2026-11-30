val FMOVcc_REGISTER : (CONDITION_CODE, operand(64), operand(64)) -> unit
function FMOVcc_REGISTER(cc, src, dst) = {
  if condition_holds(cc) then write(dst, read(src))
}

val FMOVcc : forall 'n, 'n in {32, 64}. (int('n), CONDITION_CODE, operand('n), operand('n)) -> unit
function FMOVcc(size, cc, src, dst) = {
  if condition_holds(cc) then write_fp(dst, fp_copy(read(src))) else fp_discard_operand_causes()
}
