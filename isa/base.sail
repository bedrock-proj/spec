// The settings of the model and the bit-vector functions that all of the model uses.

default Order dec

$include <prelude.sail>
$include <smt.sail>
$include <generic_equality.sail>
// The memory-system effects that change no register or memory value of the logical processor: fences, cache
// maintenance and TLB invalidation.
$include <concurrency_interface/barrier.sail>
$include <concurrency_interface/cache_op.sail>
$include <concurrency_interface/tlbi.sail>

overload operator % = {emod_int}
$[sail_helper "Values"]
val minus_bits : forall 'n. (bits('n), bits('n)) -> bits('n)
function minus_bits(x, y) = sub_bits(x, y)

overload operator - = {minus_bits}

$[sail_helper "Values"]
val negation : bool -> bool
function negation(value) = not_bool(value)

overload not = {negation}

$[sail_helper "Values"]
val euclidean_quotient : forall 'n 'm. (int('n), int('m)) -> int(div('n, 'm))
function euclidean_quotient(dividend, divisor) = ediv_int(dividend, divisor)

overload operator / = {euclidean_quotient}

$[sail_helper "Values"]
val zero_extend : forall 'n 'm, 'm >= 'n. (implicit('m), bits('n)) -> bits('m)
function zero_extend(width, value) = sail_zero_extend(value, width)

$[sail_helper "Values"]
val zeros : forall 'n, 'n >= 0. implicit('n) -> bits('n)
function zeros(width) = sail_zeros(width)

$[sail_helper "Values"]
val integer_bits : forall 'n, 'n >= 0. (implicit('n), int) -> bits('n)
function integer_bits(width, value) = get_slice_int(width, value, 0)

$[sail_helper "Values"]
val as_signed : forall 'n, 'n > 0. bits('n) -> int
function as_signed(value) = signed(value)

$[sail_helper "Values"]
val as_unsigned : forall 'n, 'n >= 0. bits('n) -> int
function as_unsigned(value) = unsigned(value)
