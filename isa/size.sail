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

// Flags of an Integer Result section of the Flags and Condition Codes chapter: the result value of an addition is the
// sum modulo 2^n, and V is 1 exactly when the operands have the same sign bit and the result value does not.
private val addition_follows_sign_rule : forall 'n, 'n in {8, 16, 32, 64}. (bits('n), bits('n), bits(1)) -> bool
function addition_follows_sign_rule(x, y, carry) = {
  let result = integer_add(x, y, carry);
  let sum = add_bits(add_bits(x, y), zero_extend(length(x), carry));
  let top = length(x) - 1;
  result.value == sum & (result.V == 0b1) == (x[top] == y[top] & sum[top] != x[top])
}

// Q is left out: the SMT target of Sail 0.20.2 reports an integer overflow for it that the interpreter does not have.
$[property ":query (~E assertion & A return & ~E match_failure & ~E overflow) | ~A assumption"]
private val prop_addition_sign_rule : (bits(8), bits(8), bits(16), bits(16), bits(32), bits(32), bits(1)) -> bool
function prop_addition_sign_rule(b1, b2, w1, w2, l1, l2, carry) =
  addition_follows_sign_rule(b1, b2, carry) & addition_follows_sign_rule(w1, w2, carry)
  & addition_follows_sign_rule(l1, l2, carry)

$[sail_helper "Integer Arithmetic"]
val integer_subtract : forall 'n, 'n in {8, 16, 32, 64}. (bits('n), bits('n), bits(1)) -> integer_result('n)
function integer_subtract(x, y, borrow) = {
  let difference = unsigned(x) - unsigned(y) - unsigned(borrow);
  integer_flags(length(x), difference, signed(x) - signed(y) - unsigned(borrow), difference < 0)
}

// Conditions section of the Flags and Condition Codes chapter: after a subtraction of rhs from lhs, each unsigned and
// signed condition gives the relation of lhs to rhs, and EQ and NE give equality.
private val subtraction_gives_relations : forall 'n, 'n in {8, 16, 32, 64}. (bits('n), bits('n)) -> bool
function subtraction_gives_relations(lhs, rhs) = {
  let r = integer_subtract(lhs, rhs, 0b0);
  condition_test(CONDITION_CODE_EQ, r.Z, r.N, r.C, r.V) == (lhs == rhs)
  & condition_test(CONDITION_CODE_NE, r.Z, r.N, r.C, r.V) == (lhs != rhs)
  & condition_test(CONDITION_CODE_ULT, r.Z, r.N, r.C, r.V) == (unsigned(lhs) < unsigned(rhs))
  & condition_test(CONDITION_CODE_UGE, r.Z, r.N, r.C, r.V) == (unsigned(lhs) >= unsigned(rhs))
  & condition_test(CONDITION_CODE_ULE, r.Z, r.N, r.C, r.V) == (unsigned(lhs) <= unsigned(rhs))
  & condition_test(CONDITION_CODE_UGT, r.Z, r.N, r.C, r.V) == (unsigned(lhs) > unsigned(rhs))
  & condition_test(CONDITION_CODE_LT, r.Z, r.N, r.C, r.V) == (signed(lhs) < signed(rhs))
  & condition_test(CONDITION_CODE_GE, r.Z, r.N, r.C, r.V) == (signed(lhs) >= signed(rhs))
  & condition_test(CONDITION_CODE_LE, r.Z, r.N, r.C, r.V) == (signed(lhs) <= signed(rhs))
  & condition_test(CONDITION_CODE_GT, r.Z, r.N, r.C, r.V) == (signed(lhs) > signed(rhs))
}

// Q is left out: the SMT target of Sail 0.20.2 reports an integer overflow for it that the interpreter does not have.
$[property ":query (~E assertion & A return & ~E match_failure & ~E overflow) | ~A assumption"]
private val prop_subtraction_relations : (bits(8), bits(8), bits(16), bits(16), bits(32), bits(32)) -> bool
function prop_subtraction_relations(b1, b2, w1, w2, l1, l2) =
  subtraction_gives_relations(b1, b2) & subtraction_gives_relations(w1, w2) & subtraction_gives_relations(l1, l2)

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

// Bit Fields section of the Data Formats chapter: a signed extraction sign-extends the value of the bit field, so its
// low w bits are the field and each other bit is the sign bit V[p + w - 1].
$[property ":query (~E assertion & A return & ~E match_failure & ~E overflow) | ~A assumption"]
private val prop_bitfield_signed_extraction : (bits(16), bits(4), bits(4)) -> bool
function prop_bitfield_signed_extraction(value, p, w) = {
  let position = unsigned(p);
  let width = unsigned(w) + 1;
  if position + width > 16 then true else {
    let extracted = bitfield_signed(value, position, width);
    let low = get_slice_int(16, pow2(width) - 1, 0);
    let high : bits(16) = if shift_right(value, position + width - 1)[0] == bitone then not_vec(low) else sail_zeros(16);
    and_vec(extracted, low) == bitfield_unsigned(value, position, width) & and_vec(extracted, not_vec(low)) == high
  }
}

// V with V[position + width - 1 .. position] replaced by the low width bits of source.
$[sail_helper "Bit Fields"]
val bitfield_insert : forall 'n, 'n in {8, 16, 32, 64}. (bits('n), int, int, bits('n)) -> bits('n)
function bitfield_insert(value, position, width, source) = {
  assert(width >= 1 & position >= 0 & position + width <= length(value));
  let kept = unsigned(value) - unsigned(bitfield_unsigned(value, position, width)) * pow2(position);
  get_slice_int(length(value), kept + (unsigned(source) % pow2(width)) * pow2(position), 0)
}

// Bit Fields section of the Data Formats chapter: an insertion replaces the bit field with the low w bits of the source
// and keeps the other bits.
$[property ":query (~E assertion & A return & ~E match_failure & ~E overflow) | ~A assumption"]
private val prop_bitfield_insertion : (bits(16), bits(16), bits(4), bits(4)) -> bool
function prop_bitfield_insertion(value, source, p, w) = {
  let position = unsigned(p);
  let width = unsigned(w) + 1;
  if position + width > 16 then true else {
    let result = bitfield_insert(value, position, width, source);
    let field = get_slice_int(16, (pow2(width) - 1) * pow2(position), 0);
    bitfield_unsigned(result, position, width) == get_slice_int(16, unsigned(source) % pow2(width), 0)
    & and_vec(result, not_vec(field)) == and_vec(value, not_vec(field))
  }
}
