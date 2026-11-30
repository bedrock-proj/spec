// Integer operations on the values of the sizes, as the Integers and Bit Fields sections of the Data Formats chapter and
// the Flags of an Integer Result section of the Flags and Condition Codes chapter give.

val flag_bit : bool -> bits(1)
function flag_bit(set) = if set then 0b1 else 0b0

// The result value of an integer addition or subtraction of n bits and the flags that it computes from the exact
// result.
struct integer_result('n : Int) = {
  value : bits('n),
  Z : bits(1),
  N : bits(1),
  C : bits(1),
  V : bits(1),
}

val integer_flags : forall 'n, 'n in {8, 16, 32, 64}. (int('n), int, int, bool) -> integer_result('n)
function integer_flags(width, exact_unsigned, exact_signed, carry) = {
  let value : bits('n) = get_slice_int(width, exact_unsigned, 0);
  struct {
    value = value,
    Z = flag_bit(value == sail_zeros(width)),
    N = [value[width - 1]],
    C = flag_bit(carry),
    V = flag_bit(exact_signed < 0 - pow2(width - 1) | exact_signed > pow2(width - 1) - 1),
  }
}

$[sail_helper "Integer Arithmetic"]
val integer_add : forall 'n, 'n in {8, 16, 32, 64}. (bits('n), bits('n), bits(1)) -> integer_result('n)
function integer_add(x, y, carry) = {
  let sum = unsigned(x) + unsigned(y) + unsigned(carry);
  integer_flags(length(x), sum, signed(x) + signed(y) + unsigned(carry), sum >= pow2(length(x)))
}

$[sail_helper "Integer Arithmetic"]
val integer_subtract : forall 'n, 'n in {8, 16, 32, 64}. (bits('n), bits('n), bits(1)) -> integer_result('n)
function integer_subtract(x, y, borrow) = {
  let difference = unsigned(x) - unsigned(y) - unsigned(borrow);
  integer_flags(length(x), difference, signed(x) - signed(y) - unsigned(borrow), difference < 0)
}

$[sail_helper "Integer Arithmetic"]
val integer_and : forall 'n, 'n in {8, 16, 32, 64}. (bits('n), bits('n)) -> integer_result('n)
function integer_and(x, y) = {
  let conjunction = and_vec(x, y);
  integer_flags(length(x), unsigned(conjunction), signed(conjunction), false)
}

// The least value of a signed integer of n bits.
$[sail_helper "Integer Arithmetic"]
val signed_minimum : forall 'n, 'n in {8, 16, 32, 64}. int('n) -> int
function signed_minimum(width) = 0 - pow2(width - 1)

// The quotient of dividend and divisor, truncated toward zero.
$[sail_helper "Integer Arithmetic"]
val truncated_quotient : (int, int) -> int
function truncated_quotient(dividend, divisor) = tdiv_int(dividend, divisor)

// The value of the bit field V[position + width - 1 .. position], zero-extended or sign-extended to the size of V.
$[sail_helper "Bit Fields"]
val bitfield_unsigned : forall 'n, 'n in {8, 16, 32, 64}. (bits('n), int, int) -> bits('n)
function bitfield_unsigned(value, position, width) = {
  assert(width >= 1 & position >= 0 & position + width <= length(value));
  get_slice_int(length(value), (unsigned(value) / pow2(position)) % pow2(width), 0)
}

$[sail_helper "Bit Fields"]
val bitfield_signed : forall 'n, 'n in {8, 16, 32, 64}. (bits('n), int, int) -> bits('n)
function bitfield_signed(value, position, width) = {
  let field = unsigned(bitfield_unsigned(value, position, width));
  get_slice_int(length(value), if field >= pow2(width - 1) then field - pow2(width) else field, 0)
}

// V with V[position + width - 1 .. position] replaced by the low width bits of source.
$[sail_helper "Bit Fields"]
val bitfield_insert : forall 'n, 'n in {8, 16, 32, 64}. (bits('n), int, int, bits('n)) -> bits('n)
function bitfield_insert(value, position, width, source) = {
  assert(width >= 1 & position >= 0 & position + width <= length(value));
  let kept = unsigned(value) - unsigned(bitfield_unsigned(value, position, width)) * pow2(position);
  get_slice_int(length(value), kept + (unsigned(source) % pow2(width)) * pow2(position), 0)
}
