val FLOG10A : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n)) -> unit
function FLOG10A(size, src, dst) = {
  let x = read(src);
  let result : fp_rounded('n) =
    if fp_is_nan(x) then fp_propagated_nan(x)
    else if fp_is_zero(x) then fptransa_pole(size, true)
    else if x[size - 1] == bitone then fp_invalid(size)
    else if fp_is_infinite(x) then fptransa_infinity(size, false)
    else if fp_magnitude(x) == 1.0 then fptransa_exact(size, false, 0.0)
    else fptransa_rounded_rational(19, x, exact_logarithm(10, x));
  write(dst, fp_signal(result))
}
