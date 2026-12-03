// The settings of the model and the bit-vector functions that all of the model uses.

default Order dec

$include <prelude.sail>
$include <smt.sail>
$include <generic_equality.sail>
$include <reverse_endianness.sail>
// The memory-system effects that change no register or memory value of the logical processor: fences, cache
// maintenance and TLB invalidation.
$include <concurrency_interface/barrier.sail>
$include <concurrency_interface/cache_op.sail>
$include <concurrency_interface/tlbi.sail>

$[sail_helper "Values"]
val minus_bits : forall 'n. (bits('n), bits('n)) -> bits('n)
function minus_bits(x, y) = sub_bits(x, y)

$[sail_helper "Values"]
val minus_integer : forall 'n. (bits('n), int) -> bits('n)
function minus_integer(x, y) = sub_bits(x, get_slice_int(length(x), y, 0))

overload operator - = {minus_bits, minus_integer}

$[sail_helper "Values"]
val negation : bool -> bool
function negation(value) = not_bool(value)

$[sail_helper "Values"]
val complement : forall 'n. bits('n) -> bits('n)
function complement(value) = not_vec(value)

overload not = {negation, complement}

$[sail_helper "Values"]
val exclusive_or : forall 'n. (bits('n), bits('n)) -> bits('n)
function exclusive_or(x, y) = xor_vec(x, y)

overload operator ^ = {exclusive_or}

$[sail_helper "Values"]
val shift_left : forall 'n. (bits('n), int) -> bits('n)
function shift_left(value, count) = sail_shiftleft(value, count)

$[sail_helper "Values"]
val shift_right : forall 'n. (bits('n), int) -> bits('n)
function shift_right(value, count) = sail_shiftright(value, count)

$[sail_helper "Values"]
val shift_right_arithmetic : forall 'n. (bits('n), int) -> bits('n)
function shift_right_arithmetic(value, count) = sail_arith_shiftright(value, count)

$[sail_helper "Values"]
val euclidean_quotient : forall 'n 'm. (int('n), int('m)) -> int(div('n, 'm))
function euclidean_quotient(dividend, divisor) = ediv_int(dividend, divisor)

overload operator / = {euclidean_quotient}

$[sail_helper "Values"]
val euclidean_remainder : forall 'n 'm. (int('n), int('m)) -> int(mod('n, 'm))
function euclidean_remainder(dividend, divisor) = emod_int(dividend, divisor)

overload operator % = {euclidean_remainder}

$[sail_helper "Values"]
val byte_count : forall 'n, 'n >= 0. int('n) -> {'b, 8 * 'b == 'n. int('b)}
function byte_count(width) = {
  let bytes = width / 8;
  assert(8 * bytes == width);
  bytes
}

$[sail_helper "Values"]
val zero_extend : forall 'n 'm, 'm >= 'n. (implicit('m), bits('n)) -> bits('m)
function zero_extend(width, value) = sail_zero_extend(value, width)

$[sail_helper "Values"]
val sign_extend : forall 'n 'm, 'm >= 'n > 0. (implicit('m), bits('n)) -> bits('m)
function sign_extend(width, value) = sail_sign_extend(value, width)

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
val as_unsigned : forall 'n, 'n >= 0. bits('n) -> range(0, 2 ^ 'n - 1)
function as_unsigned(value) = unsigned(value)

$[sail_helper "Values"]
val leading_zeros : forall 'n, 'n >= 1. bits('n) -> int
function leading_zeros(value) = count_leading_zeros(value)

$[sail_helper "Values"]
val trailing_zeros : forall 'n, 'n >= 1. bits('n) -> int
function trailing_zeros(value) = count_trailing_zeros(value)

$[sail_helper "Values"]
val reverse_bytes : forall 'n, 'n in {16, 32, 64}. bits('n) -> bits('n)
function reverse_bytes(value) = reverse_endianness(value)
