val FSINCOSA : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand('n), operand('n)) -> unit
function FSINCOSA(size, src, sin, cos) = {
  let x = read(src);
  let (sine, cosine) : (fp_rounded('n), fp_rounded('n)) =
    if fp_is_nan(x) then (fp_propagated_nan(x), fp_propagated_nan(x))
    else if fp_is_infinite(x) | fp_magnitude(x) > quarter_pi() then (fp_invalid(size), fp_invalid(size))
    else if fp_is_zero(x) then (fp_unchanged(x), fptransa_exact(size, false, 1.0))
    else {
      let (sine, cosine) = fptransa_approximation_pair(4, x);
      (fp_inexact_result(sine), fp_inexact_result(cosine))
    };
  let (sine_value, cosine_value) = fptransa_signal_pair(sine, cosine);
  write(sin, sine_value);
  write(cos, cosine_value)
}
