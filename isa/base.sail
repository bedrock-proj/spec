// The settings of the model and the bit-vector functions that all of the model uses.

default Order dec

$include <prelude.sail>
$include <smt.sail>
$include <generic_equality.sail>

overload operator % = {emod_int}
overload operator - = {sub_bits}
overload not = {not_bool}

$[sail_helper "Values"]
val euclidean_quotient : forall 'n 'm. (int('n), int('m)) -> int(div('n, 'm))
function euclidean_quotient(dividend, divisor) = ediv_int(dividend, divisor)

overload operator / = {euclidean_quotient}

$[sail_helper "Values"]
val zero_extend : forall 'n 'm, 'm >= 'n. (implicit('m), bits('n)) -> bits('m)
function zero_extend(width, value) = sail_zero_extend(value, width)
