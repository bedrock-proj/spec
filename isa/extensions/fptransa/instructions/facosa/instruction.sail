val FACOSA : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n)) -> unit
function FACOSA(size, src, dst) = {
  let x = read(src);
  let result : fp_rounded('n) =
    if fp_is_nan(x) then fp_propagated_nan(x)
    else if fp_is_infinite(x) | fp_magnitude(x) > 1.0 then fp_invalid(size)
    else if x[size - 1] == bitzero & fp_magnitude(x) == 1.0 then fptransa_exact(size, false, 0.0)
    else fp_inexact_result(fptransa_approximation(6, x));
  write(dst, fp_signal(result))
}
