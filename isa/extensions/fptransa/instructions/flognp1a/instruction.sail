val FLOGNP1A : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n)) -> unit
function FLOGNP1A(size, src, dst) = {
  let x = read(src);
  let negative = x[size - 1] == bitone;
  let result : fp_rounded('n) =
    if fp_is_nan(x) then fp_propagated_nan(x)
    else if negative & not(fp_is_infinite(x)) & fp_magnitude(x) == 1.0 then fptransa_pole(size, true)
    else if negative & (fp_is_infinite(x) | fp_magnitude(x) > 1.0) then fp_invalid(size)
    else if fp_is_infinite(x) then fptransa_infinity(size, false)
    else if fp_is_zero(x) then fp_unchanged(x)
    else fp_inexact_result(fptransa_approximation(17, x));
  write(dst, fp_signal(result))
}
