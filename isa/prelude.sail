default Order dec

$include <prelude.sail>
$include <option.sail>
$include <string.sail>
$include <generic_equality.sail>
$include <hex_bits.sail>

val zeros : forall 'n, 'n >= 0. implicit('n) -> bits('n)
function zeros(n) = sail_zeros(n)

val ones : forall 'n, 'n >= 0. implicit('n) -> bits('n)
function ones(n) = sail_ones(n)

val zero_extend : forall 'n 'm, 'm >= 'n. (implicit('m), bits('n)) -> bits('m)
function zero_extend(m, v) = sail_zero_extend(v, m)

val sign_extend : forall 'n 'm, 'm >= 'n & 'n > 0. (implicit('m), bits('n)) -> bits('m)
function sign_extend(m, v) = sail_sign_extend(v, m)

val low_bits : forall 'n 'm, 'm >= 'n & 'n >= 0. (implicit('n), bits('m)) -> bits('n)
function low_bits(n, v) = truncate(v, n)

val bool_bit : bool -> bits(1)
function bool_bit(b) = if b then 0b1 else 0b0

val bit_bool : bits(1) -> bool
function bit_bool(b) = b == 0b1

// The value of a bit string modulo 2^64, as an unsigned 64-bit value.
val wrap64 : int -> bits(64)
function wrap64(x) = get_slice_int(64, x, 0)
