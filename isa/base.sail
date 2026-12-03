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

// Effect of SHL, SHR and SAR: for each count k below n, the unsigned result of SHL is the value times 2^k modulo 2^n,
// the unsigned result of SHR is the value divided by 2^k and rounded down, and the signed result of SAR is the value
// divided by 2^k and rounded toward negative infinity.
private val shifts_follow_rules : forall 'n, 'n in {8, 16, 32, 64}. bits('n) -> bool
function shifts_follow_rules(value) = {
  let n = length(value);
  var holds : bool = true;
  foreach (k from 0 to (n - 1)) {
    holds = holds
      & (unsigned(shift_left(value, k)) == emod_int(unsigned(value) * pow2(k), pow2(n)))
      & (unsigned(shift_right(value, k)) == ediv_int(unsigned(value), pow2(k)))
      & (signed(shift_right_arithmetic(value, k)) == ediv_int(signed(value), pow2(k)))
  };
  holds
}

// Q is left out: the SMT target of Sail 0.20.2 reports an integer overflow for it that the interpreter does not have.
$[property ":query (~E assertion & A return & ~E match_failure & ~E overflow) | ~A assumption"]
private val prop_shift_results : (bits(8), bits(16), bits(32)) -> bool
function prop_shift_results(b, w, l) = shifts_follow_rules(b) & shifts_follow_rules(w) & shifts_follow_rules(l)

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

// Extension and Truncation section of the Data Formats chapter: zero- and sign-extension keep the unsigned and the
// signed value.
$[property ":query (~E assertion & A return & ~E match_failure & ~E overflow) | ~A assumption"]
private val prop_extension_values : (bits(8), bits(16), bits(32)) -> bool
function prop_extension_values(b, w, l) =
  unsigned(zero_extend(64, b)) == unsigned(b) & signed(sign_extend(64, b)) == signed(b)
  & unsigned(zero_extend(64, w)) == unsigned(w) & signed(sign_extend(64, w)) == signed(w)
  & unsigned(zero_extend(64, l)) == unsigned(l) & signed(sign_extend(64, l)) == signed(l)
  & signed(sign_extend(16, b)) == signed(b)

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

// Effect of CLZ and CTZ: the count is n for 0, and otherwise the bits above bit n - 1 - count are 0 and that bit is 1
// for CLZ, and the bits below bit count are 0 and that bit is 1 for CTZ.
private val zero_counts_follow_rules : forall 'n, 'n in {8, 16, 32, 64}. bits('n) -> bool
function zero_counts_follow_rules(value) = {
  let n = length(value);
  let lz = leading_zeros(value);
  let tz = trailing_zeros(value);
  if value == sail_zeros(n) then (lz == n) & (tz == n)
  else (0 <= lz) & (lz < n) & (shift_right(value, n - lz) == sail_zeros(n))
    & (shift_right(value, n - 1 - lz)[0] == bitone)
    & (0 <= tz) & (tz < n) & (shift_left(value, n - tz) == sail_zeros(n)) & (shift_right(value, tz)[0] == bitone)
}

$[property ":query (~E assertion & A return & ~E match_failure & ~E overflow) | ~A assumption"]
private val prop_zero_counts : (bits(8), bits(16), bits(32), bits(64)) -> bool
function prop_zero_counts(b, w, l, q) =
  zero_counts_follow_rules(b) & zero_counts_follow_rules(w) & zero_counts_follow_rules(l) & zero_counts_follow_rules(q)

$[sail_helper "Values"]
val reverse_bytes : forall 'n, 'n in {16, 32, 64}. bits('n) -> bits('n)
function reverse_bytes(value) = reverse_endianness(value)

// Effect of REVBYTE: byte k of the result is byte N - 1 - k of the value of N bytes.
$[property ":query (~E assertion & A return & ~E match_failure & ~E overflow) | ~A assumption"]
private val prop_reverse_bytes_order : (bits(16), bits(32), bits(64)) -> bool
function prop_reverse_bytes_order(w, l, q) = {
  let rw = reverse_bytes(w);
  let rl = reverse_bytes(l);
  let rq = reverse_bytes(q);
  var holds : bool = true;
  foreach (k from 0 to 1) holds = holds & (slice(rw, 8 * k, 8) == slice(w, 8 * (1 - k), 8));
  foreach (k from 0 to 3) holds = holds & (slice(rl, 8 * k, 8) == slice(l, 8 * (3 - k), 8));
  foreach (k from 0 to 7) holds = holds & (slice(rq, 8 * k, 8) == slice(q, 8 * (7 - k), 8));
  holds
}
