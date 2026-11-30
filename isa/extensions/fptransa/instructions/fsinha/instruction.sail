val FSINHA : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n)) -> unit
function FSINHA(size, src, dst) = {
  let x = read(src);
  let result : fp_rounded('n) =
    if fp_is_nan(x) then fp_propagated_nan(x)
    else if fp_is_infinite(x) | fp_is_zero(x) then fp_unchanged(x)
    else fptransa_rounded(8, x);
  write(dst, fp_signal(result))
}
