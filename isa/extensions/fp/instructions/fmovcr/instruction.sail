val FMOVCR : forall 'n, 'n in {32, 64}. (int('n), FMOVCR_CONSTANT, operand('n)) -> unit
function FMOVCR(size, fconst_id, dst) = {
  write(dst, FMOVCR_CONSTANT_encoding(fconst_id, size))
}
