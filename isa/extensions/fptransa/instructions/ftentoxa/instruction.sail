val FTENTOXA : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n)) -> unit
function FTENTOXA(size, src, dst) = {
  let x = read(src);
  let result : fp_rounded('n) =
    if fp_is_nan(x) then fp_propagated_nan(x)
    else if fp_is_infinite(x) & x[size - 1] == bitzero then fptransa_infinity(size, false)
    else if fp_is_infinite(x) then fptransa_exact(size, false, 0.0)
    else if fp_is_zero(x) then fptransa_exact(size, false, 1.0)
    else fptransa_rounded_rational(15, x, exact_power(10, x));
  write(dst, fp_signal(result))
}
