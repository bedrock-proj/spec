// Floating-point operations on the formats of the FP sizes. An operation decodes each operand to its class and its
// exact real value, selects a NaN result or a special result, computes the exact result, rounds it once and then
// signals its causes, in the steps of the Floating-Point Operations section of the Data Formats chapter.

$include <real.sail>

enum fp_class = {FP_ZERO, FP_FINITE, FP_INFINITY, FP_QUIET_NAN, FP_SIGNALING_NAN}

// An operand: its class, its sign and, for a finite value, its magnitude.
struct fp_operand = {
  class_of : fp_class,
  negative : bool,
  magnitude : real,
}

struct fp_causes = {
  NV : bool,
  DZ : bool,
  OF : bool,
  UF : bool,
  NX : bool,
}

let no_causes : fp_causes = struct {NV = false, DZ = false, OF = false, UF = false, NX = false}

// The causes of the conversion of an FEA immediate source of the executing instruction. The operation joins them with
// its own causes and tests and commits them together (FEA Profile section).
register fp_operand_causes : fp_causes = no_causes

val fp_join : (fp_causes, fp_causes) -> fp_causes
function fp_join(first, second) =
  struct {
    NV = first.NV | second.NV,
    DZ = first.DZ | second.DZ,
    OF = first.OF | second.OF,
    UF = first.UF | second.UF,
    NX = first.NX | second.NX,
  }

// The width t of the trailing significand field of each IEEE 754 binary interchange format of an FP size.
val trailing_significand_bits : forall 'n, 'n in {16, 32, 64}. int('n) -> int
function trailing_significand_bits(width) = if width == 16 then 10 else if width == 32 then 23 else 52

val bias : forall 'n, 'n in {16, 32, 64}. int('n) -> int
function bias(width) = pow2(width - trailing_significand_bits(width) - 2) - 1

val power_of_two : int -> real
function power_of_two(exponent) =
  if exponent >= 0 then to_real(pow2(exponent)) else to_real(1) / to_real(pow2(0 - exponent))

val fp_decode : forall 'n, 'n in {16, 32, 64}. bits('n) -> fp_operand
function fp_decode(value) = {
  let width = length(value);
  let t = trailing_significand_bits(width);
  let special_exponent = 2 * bias(width) + 1;
  let trailing = unsigned(value) % pow2(t);
  let biased_exponent = (unsigned(value) / pow2(t)) % (special_exponent + 1);
  let negative = value[width - 1] == bitone;
  if biased_exponent == special_exponent then {
    let class_of : fp_class =
      if trailing == 0 then FP_INFINITY
      else if trailing / pow2(t - 1) == 1 then FP_QUIET_NAN
      else FP_SIGNALING_NAN;
    struct {class_of = class_of, negative = negative, magnitude = to_real(0)}
  } else if biased_exponent == 0 & (trailing == 0 | FSTATUS[DAZ] == 0b1) then
    struct {class_of = FP_ZERO, negative = negative, magnitude = to_real(0)}
  else if biased_exponent == 0 then
    struct {class_of = FP_FINITE, negative = negative, magnitude = to_real(trailing) * power_of_two(1 - bias(width) - t)}
  else
    struct {
      class_of = FP_FINITE,
      negative = negative,
      magnitude = to_real(pow2(t) + trailing) * power_of_two(biased_exponent - bias(width) - t),
    }
}

val fp_encode : forall 'n, 'n in {16, 32, 64}. (int('n), bool, int, int) -> bits('n)
function fp_encode(width, negative, biased_exponent, trailing) = {
  let sign = if negative then 1 else 0;
  get_slice_int(width, (sign * pow2(width - 1)) + (biased_exponent * pow2(trailing_significand_bits(width))) + trailing, 0)
}

// The default NaN of the format of width.
val fp_default_nan : forall 'n, 'n in {16, 32, 64}. int('n) -> bits('n)
function fp_default_nan(width) =
  fp_encode(width, false, 2 * bias(width) + 1, pow2(trailing_significand_bits(width) - 1))

val is_nan : fp_operand -> bool
function is_nan(operand) = operand.class_of == FP_QUIET_NAN | operand.class_of == FP_SIGNALING_NAN

// The NaN result of the NaN Results rules: the first NaN operand quieted, else the default NaN; with FSTATUS.DN 1,
// the default NaN. The sources are [first, ..., last] in operand order; in the decreasing order of the model, the
// first source has the highest index.
val fp_nan_result : forall 'k 'n, 'k >= 1 & 'n in {16, 32, 64}. vector('k, bits('n)) -> bits('n)
function fp_nan_result(sources) = {
  let width = length(sources[0]);
  let quiet_bit = trailing_significand_bits(width) - 1;
  var result : bits('n) = fp_default_nan(width);
  if FSTATUS[DN] == 0b0 then {
    var found : bool = false;
    foreach (index from length(sources) - 1 downto 0) {
      if not(found) & is_nan(fp_decode(sources[index])) then {
        result = sources[index] | get_slice_int(width, pow2(quiet_bit), 0);
        found = true
      }
    };
  };
  result
}

val signaling_nan : fp_operand -> bool
function signaling_nan(operand) = operand.class_of == FP_SIGNALING_NAN

// An integer significand rounded from a real one in the direction of FSTATUS.RM.
val round_significand : (bool, real) -> int
function round_significand(negative, significand) = {
  let whole = floor(significand);
  let rest = significand - to_real(whole);
  let half = to_real(1) / to_real(2);
  match FSTATUS_RM_bits(FSTATUS[RM]) {
    FSTATUS_RM_NEAREST_EVEN => if rest > half | (rest == half & whole % 2 == 1) then whole + 1 else whole,
    FSTATUS_RM_TOWARD_ZERO => whole,
    FSTATUS_RM_TOWARD_NEGATIVE => if negative & rest != to_real(0) then whole + 1 else whole,
    FSTATUS_RM_TOWARD_POSITIVE => if not(negative) & rest != to_real(0) then whole + 1 else whole,
  }
}

struct fp_rounded('n : Int) = {
  value : bits('n),
  causes : fp_causes,
}

// A nonzero exact result rounded once to the format: overflow from the rounding with an unbounded exponent range,
// tininess after rounding, and FSTATUS.FTZ, which gives a zero of the same sign for every tiny result (U-207).
val fp_round : forall 'n, 'n in {16, 32, 64}. (int('n), bool, real) -> fp_rounded('n)
function fp_round(width, negative, magnitude) = {
  let t = trailing_significand_bits(width);
  let e_min = 1 - bias(width);
  let e_max = bias(width);
  var exponent : int = 0;
  while magnitude >= power_of_two(exponent + 1) do exponent = exponent + 1;
  while magnitude < power_of_two(exponent) do exponent = exponent - 1;
  let unbounded = to_real(round_significand(negative, magnitude / power_of_two(exponent - t)))
    * power_of_two(exponent - t);
  let largest = to_real(pow2(t + 1) - 1) * power_of_two(e_max - t);
  if unbounded > largest then {
    let to_infinity : bool = match FSTATUS_RM_bits(FSTATUS[RM]) {
      FSTATUS_RM_NEAREST_EVEN => true,
      FSTATUS_RM_TOWARD_ZERO => false,
      FSTATUS_RM_TOWARD_NEGATIVE => negative,
      FSTATUS_RM_TOWARD_POSITIVE => not(negative),
    };
    let value : bits('n) =
      if to_infinity then fp_encode(width, negative, 2 * e_max + 1, 0)
      else fp_encode(width, negative, 2 * e_max, pow2(t) - 1);
    struct {value = value, causes = {no_causes with OF = true, NX = true}}
  } else {
    let scale = if exponent < e_min then e_min else exponent;
    let quantum = power_of_two(scale - t);
    var significand = round_significand(negative, magnitude / quantum);
    let inexact = to_real(significand) * quantum != magnitude;
    let tiny = unbounded < power_of_two(e_min);
    var biased = scale + bias(width);
    if significand == pow2(t + 1) then {
      significand = pow2(t);
      biased = biased + 1
    };
    if significand < pow2(t) then biased = 0;
    let trailing = significand % pow2(t);
    if tiny & FSTATUS[FTZ] == 0b1 then
      struct {value = fp_encode(width, negative, 0, 0), causes = {no_causes with UF = true, NX = true}}
    else
      struct {value = fp_encode(width, negative, biased, trailing), causes = {no_causes with UF = tiny & inexact, NX = inexact}}
  }
}

// The exception rules: an enabled generated cause raises FLOATING_POINT_EXCEPTION, and otherwise the causes accrue
// in FFLAGS. The causes join the causes of the conversion of an FEA immediate source.
val fp_signal_causes : fp_causes -> unit
function fp_signal_causes(generated) = {
  let causes = fp_join(generated, fp_operand_causes);
  fp_operand_causes = no_causes;
  if (causes.NV & FSTATUS[NV_EN] == 0b1) | (causes.DZ & FSTATUS[DZ_EN] == 0b1) | (causes.OF & FSTATUS[OF_EN] == 0b1)
     | (causes.UF & FSTATUS[UF_EN] == 0b1) | (causes.NX & FSTATUS[NX_EN] == 0b1)
  then raise_event(FLOATING_POINT_EXCEPTION);
  if causes.NV then FFLAGS[NV] = 0b1;
  if causes.DZ then FFLAGS[DZ] = 0b1;
  if causes.OF then FFLAGS[OF] = 0b1;
  if causes.UF then FFLAGS[UF] = 0b1;
  if causes.NX then FFLAGS[NX] = 0b1;
  if causes.NV | causes.DZ | causes.OF | causes.UF | causes.NX then FP_STATE_MODIFIED = 0b1
}

$[sail_helper "Floating-Point Results"]
val fp_signal : forall 'n, 'n in {16, 32, 64}. fp_rounded('n) -> bits('n)
function fp_signal(rounded) = {
  fp_signal_causes(rounded.causes);
  rounded.value
}

// The signed real value of a finite operand.
val signed_value : fp_operand -> real
function signed_value(operand) = if operand.negative then to_real(0) - operand.magnitude else operand.magnitude

// The result of an exact numeric result: a zero with the sign that the operation gives, or the rounded value.
val fp_exact : forall 'n, 'n in {16, 32, 64}. (int('n), real, bool) -> fp_rounded('n)
function fp_exact(width, exact, zero_negative) =
  if exact == to_real(0) then struct {value = fp_encode(width, zero_negative, 0, 0), causes = no_causes}
  else fp_round(width, exact < to_real(0), abs_real(exact))

// The NaN of a conversion of the NaN source to the format of width: the default NaN with FSTATUS.DN 1, and otherwise the
// source quieted, with its sign and its payload aligned at the most significant bit of the trailing significand field.
val fp_converted_nan : forall 'm 'n, 'm in {16, 32, 64} & 'n in {16, 32, 64}. (int('n), bits('m)) -> bits('n)
function fp_converted_nan(width, source) = {
  let quiet_bit = trailing_significand_bits(width) - 1;
  let source_bits = trailing_significand_bits(length(source));
  let payload = unsigned(source) % pow2(source_bits);
  let aligned =
    if source_bits <= trailing_significand_bits(width) then payload * pow2(trailing_significand_bits(width) - source_bits)
    else payload / pow2(source_bits - trailing_significand_bits(width));
  if FSTATUS[DN] == 0b1 then fp_default_nan(width)
  else {
    let quiet = if (aligned / pow2(quiet_bit)) % 2 == 1 then aligned else aligned + pow2(quiet_bit);
    fp_encode(width, fp_decode(source).negative, 2 * bias(width) + 1, quiet)
  }
}

// A floating-point source converted to the format of width and rounded once, as the Floating-Point Conversions section
// gives.
val fp_converted : forall 'm 'n, 'm in {16, 32, 64} & 'n in {16, 32, 64}. (int('n), bits('m)) -> fp_rounded('n)
function fp_converted(width, source) = {
  let x = fp_decode(source);
  let causes = {no_causes with NV = signaling_nan(x)};
  match x.class_of {
    FP_QUIET_NAN => struct {value = fp_converted_nan(width, source), causes = causes},
    FP_SIGNALING_NAN => struct {value = fp_converted_nan(width, source), causes = causes},
    FP_INFINITY => struct {value = fp_encode(width, x.negative, 2 * bias(width) + 1, 0), causes = causes},
    FP_ZERO => struct {value = fp_encode(width, x.negative, 0, 0), causes = causes},
    FP_FINITE => fp_round(width, x.negative, x.magnitude),
  }
}

// The sign of an exact zero sum of two values of these signs: their sign when they agree, and otherwise negative only
// in the direction TOWARD_NEGATIVE.
val zero_sum_negative : (bool, bool) -> bool
function zero_sum_negative(first, second) =
  if first == second then first else FSTATUS_RM_bits(FSTATUS[RM]) == FSTATUS_RM_TOWARD_NEGATIVE

// The rounded sum of two values and its causes, before the exception rules.
val fp_sum : forall 'n, 'n in {16, 32, 64}. (bits('n), bits('n)) -> fp_rounded('n)
function fp_sum(first, second) = {
  let width = length(first);
  let x = fp_decode(first);
  let y = fp_decode(second);
  let invalid = x.class_of == FP_INFINITY & y.class_of == FP_INFINITY & x.negative != y.negative;
  let causes = {no_causes with NV = signaling_nan(x) | signaling_nan(y) | invalid};
  if is_nan(x) | is_nan(y) | invalid then struct {value = fp_nan_result([first, second]), causes = causes}
  else if x.class_of == FP_INFINITY then struct {value = first, causes = causes}
  else if y.class_of == FP_INFINITY then struct {value = second, causes = causes}
  else fp_exact(width, signed_value(x) + signed_value(y), zero_sum_negative(x.negative, y.negative))
}


$[sail_helper "Floating-Point Arithmetic"]
val fp_add : forall 'n, 'n in {32, 64}. (bits('n), bits('n)) -> bits('n)
function fp_add(first, second) = fp_signal(fp_sum(first, second))

$[sail_helper "Floating-Point Arithmetic"]
val fp_multiply_add : forall 'n, 'n in {32, 64}. (bits('n), bits('n), bits('n)) -> bits('n)
function fp_multiply_add(addend, first, second) = {
  let width = length(first);
  let x = fp_decode(first);
  let y = fp_decode(second);
  let z = fp_decode(addend);
  let product_negative = x.negative != y.negative;
  let product_invalid = (x.class_of == FP_ZERO & y.class_of == FP_INFINITY)
    | (x.class_of == FP_INFINITY & y.class_of == FP_ZERO);
  let product_infinite = x.class_of == FP_INFINITY | y.class_of == FP_INFINITY;
  let invalid = product_invalid
    | (product_infinite & z.class_of == FP_INFINITY & z.negative != product_negative & not(is_nan(x) | is_nan(y)));
  let causes = {no_causes with NV = signaling_nan(x) | signaling_nan(y) | signaling_nan(z) | invalid};
  let rounded : fp_rounded('n) =
    if is_nan(x) | is_nan(y) | is_nan(z) | invalid then
      struct {value = fp_nan_result([addend, first, second]), causes = causes}
    else if product_infinite then struct {value = fp_encode(width, product_negative, 2 * bias(width) + 1, 0), causes = causes}
    else if z.class_of == FP_INFINITY then struct {value = addend, causes = causes}
    else
      fp_exact(
        width,
        signed_value(x) * signed_value(y) + signed_value(z),
        zero_sum_negative(product_negative, z.negative),
      );
  fp_signal(rounded)
}

// The value of an operand that an operation gives as its result: a zero of its sign when it is a zero after
// FSTATUS.DAZ, and otherwise its encoding.
val fp_operand_value : forall 'n, 'n in {16, 32, 64}. (bits('n), fp_operand) -> bits('n)
function fp_operand_value(value, operand) =
  if operand.class_of == FP_ZERO then fp_encode(length(value), operand.negative, 0, 0) else value

// Whether x is less than y; neither is a NaN.
val fp_less : (fp_operand, fp_operand) -> bool
function fp_less(x, y) =
  if x.class_of == FP_INFINITY then x.negative & not(y.class_of == FP_INFINITY & y.negative)
  else if y.class_of == FP_INFINITY then not(y.negative)
  else signed_value(x) < signed_value(y)

// The IEEE 754 comparison relation of a value to another.
enum fp_relation = {FP_GREATER, FP_EQUAL, FP_LESS, FP_UNORDERED}

$[sail_helper "Floating-Point Comparison"]
val fp_compare : forall 'n, 'n in {32, 64}. (bits('n), bits('n)) -> fp_relation
function fp_compare(first, second) = {
  let x = fp_decode(first);
  let y = fp_decode(second);
  fp_signal_causes({no_causes with NV = signaling_nan(x) | signaling_nan(y)});
  if is_nan(x) | is_nan(y) then FP_UNORDERED
  else if fp_less(x, y) then FP_LESS
  else if fp_less(y, x) then FP_GREATER
  else FP_EQUAL
}

$[sail_helper "Floating-Point Arithmetic"]
val fp_minimum : forall 'n, 'n in {32, 64}. (bits('n), bits('n)) -> bits('n)
function fp_minimum(first, second) = {
  let x = fp_decode(first);
  let y = fp_decode(second);
  let causes = {no_causes with NV = signaling_nan(x) | signaling_nan(y)};
  let value : bits('n) =
    if is_nan(x) & is_nan(y) then fp_nan_result([first, second])
    else if is_nan(x) then fp_operand_value(second, y)
    else if is_nan(y) | fp_less(x, y) then fp_operand_value(first, x)
    else if fp_less(y, x) then fp_operand_value(second, y)
    else if x.negative then fp_operand_value(first, x)
    else fp_operand_value(second, y);
  fp_signal(struct {value = value, causes = causes})
}

$[sail_helper "Floating-Point Arithmetic"]
val fp_round_integral : forall 'n, 'n in {32, 64}. bits('n) -> bits('n)
function fp_round_integral(source) = {
  let x = fp_decode(source);
  let rounded : fp_rounded('n) =
    if is_nan(x) then struct {value = fp_nan_result([source]), causes = {no_causes with NV = signaling_nan(x)}}
    else if x.class_of == FP_FINITE then {
      let integral = round_significand(x.negative, x.magnitude);
      let exact = to_real(integral) == x.magnitude;
      if integral == 0 then struct {value = fp_encode(length(source), x.negative, 0, 0), causes = {no_causes with NX = not(exact)}}
      else {
        let value = fp_round(length(source), x.negative, to_real(integral));
        {value with causes = {value.causes with NX = not(exact)}}
      }
    } else struct {value = fp_operand_value(source, x), causes = no_causes};
  fp_signal(rounded)
}

$[sail_helper "Floating-Point Arithmetic"]
val fp_absolute : forall 'n, 'n in {32, 64}. bits('n) -> bits('n)
function fp_absolute(value) = fp_signal(struct {value = [value with (length(value) - 1) = bitzero], causes = no_causes})

$[sail_helper "Floating-Point Conversion"]
val fp_convert : forall 'm 'n, 'm in {16, 32, 64} & 'n in {16, 32, 64}. (int('n), bits('m)) -> bits('n)
function fp_convert(width, source) = fp_signal(fp_converted(width, source))

$[sail_helper "Floating-Point Conversion"]
val fp_from_integer : forall 'n, 'n in {16, 32, 64}. (int('n), int) -> bits('n)
function fp_from_integer(width, value) = fp_signal(fp_exact(width, to_real(value), false))

$[sail_helper "Floating-Point Conversion"]
val fp_to_signed : forall 'm 'n, 'm in {16, 32, 64} & 'n in {8, 16, 32, 64}. (int('n), bits('m)) -> bits('n)
function fp_to_signed(width, source) = {
  let x = fp_decode(source);
  let least = 0 - pow2(width - 1);
  let greatest = pow2(width - 1) - 1;
  let truncated : int =
    if x.class_of != FP_FINITE then 0 else if x.negative then 0 - floor(x.magnitude) else floor(x.magnitude);
  let invalid = {no_causes with NV = true};
  let (value, causes) : (int, fp_causes) =
    if is_nan(x) then (0, invalid)
    else if (x.class_of == FP_INFINITY & x.negative) | truncated < least then (least, invalid)
    else if x.class_of == FP_INFINITY | truncated > greatest then (greatest, invalid)
    else (truncated, {no_causes with NX = to_real(truncated) != signed_value(x)});
  fp_signal_causes(causes);
  get_slice_int(width, value, 0)
}

$[sail_helper "Floating-Point Results"]
val fp_is_nan : forall 'n, 'n in {16, 32, 64}. bits('n) -> bool
function fp_is_nan(value) = is_nan(fp_decode(value))

$[sail_helper "Floating-Point Results"]
val fp_is_infinite : forall 'n, 'n in {16, 32, 64}. bits('n) -> bool
function fp_is_infinite(value) = fp_decode(value).class_of == FP_INFINITY

$[sail_helper "Floating-Point Results"]
val fp_is_zero : forall 'n, 'n in {16, 32, 64}. bits('n) -> bool
function fp_is_zero(value) = fp_decode(value).class_of == FP_ZERO

$[sail_helper "Floating-Point Results"]
val fp_magnitude : forall 'n, 'n in {16, 32, 64}. bits('n) -> real
function fp_magnitude(value) = fp_decode(value).magnitude

$[sail_helper "Floating-Point Results"]
val fp_propagated_nan : forall 'n, 'n in {16, 32, 64}. bits('n) -> fp_rounded('n)
function fp_propagated_nan(value) =
  struct {value = fp_nan_result([value]), causes = {no_causes with NV = signaling_nan(fp_decode(value))}}

$[sail_helper "Floating-Point Results"]
val fp_invalid : forall 'n, 'n in {16, 32, 64}. int('n) -> fp_rounded('n)
function fp_invalid(width) = struct {value = fp_default_nan(width), causes = {no_causes with NV = true}}

$[sail_helper "Floating-Point Results"]
val fp_unchanged : forall 'n, 'n in {16, 32, 64}. bits('n) -> fp_rounded('n)
function fp_unchanged(value) = struct {value = fp_operand_value(value, fp_decode(value)), causes = no_causes}

$[sail_helper "Floating-Point Results"]
val fp_inexact_result : forall 'n, 'n in {16, 32, 64}. bits('n) -> fp_rounded('n)
function fp_inexact_result(value) = {
  let result = fp_decode(value);
  let tiny = result.class_of == FP_FINITE & result.magnitude < power_of_two(1 - bias(length(value)));
  if tiny & FSTATUS[FTZ] == 0b1 then
    struct {value = fp_encode(length(value), result.negative, 0, 0), causes = {no_causes with UF = true, NX = true}}
  else struct {value = value, causes = {no_causes with UF = tiny, NX = true}}
}

// The class bitmap of an encoding: the one bit of its class, from its fields S, E and T without FSTATUS.DAZ. Bits 0
// through 7 are negative infinity, normal, subnormal and zero, then positive zero, subnormal, normal and infinity; bit 8
// is a signaling NaN and bit 9 a quiet NaN.
$[sail_helper "Floating-Point Results"]
val fp_class_bitmap : forall 'n, 'n in {16, 32, 64}. bits('n) -> bits(10)
function fp_class_bitmap(value) = {
  let width = length(value);
  let t = trailing_significand_bits(width);
  let special_exponent = 2 * bias(width) + 1;
  let trailing = unsigned(value) % pow2(t);
  let biased = (unsigned(value) / pow2(t)) % (special_exponent + 1);
  let negative = value[width - 1] == bitone;
  let position : int =
    if biased == special_exponent then {
      if trailing == 0 then { if negative then 0 else 7 } else if trailing / pow2(t - 1) == 1 then 9 else 8
    } else if biased == 0 then {
      if trailing == 0 then { if negative then 3 else 4 } else if negative then 2 else 5
    } else if negative then 1
    else 6;
  get_slice_int(10, pow2(position), 0)
}

// The integer square root of a nonnegative integer: the greatest integer whose square is not greater than it.
val integer_square_root : int -> int
function integer_square_root(value) = {
  var low : int = 0;
  var high : int = value + 1;
  while high - low > 1 do {
    let middle = (low + high) / 2;
    if middle * middle <= value then low = middle else high = middle
  };
  low
}

// The integer significand m and the exponent q of a finite value that is not zero after FSTATUS.DAZ, with a
// magnitude of m * 2^q.
val fp_finite_parts : forall 'n, 'n in {16, 32, 64}. bits('n) -> (int, int)
function fp_finite_parts(value) = {
  let width = length(value);
  let t = trailing_significand_bits(width);
  let trailing = unsigned(value) % pow2(t);
  let biased = (unsigned(value) / pow2(t)) % (2 * bias(width) + 2);
  if biased == 0 then (trailing, 1 - bias(width) - t) else (pow2(t) + trailing, biased - bias(width) - t)
}

// The square root of a value, rounded once, and its causes, before the exception rules. An inexact integer root
// rounds as root + 1/2, which no rounding boundary of the format separates from the exact root.
val fp_square_root : forall 'n, 'n in {16, 32, 64}. bits('n) -> fp_rounded('n)
function fp_square_root(value) = {
  let width = length(value);
  let x = fp_decode(value);
  if is_nan(x) then struct {value = fp_nan_result([value]), causes = {no_causes with NV = signaling_nan(x)}}
  else if x.class_of == FP_ZERO then struct {value = fp_operand_value(value, x), causes = no_causes}
  else if x.negative then struct {value = fp_default_nan(width), causes = {no_causes with NV = true}}
  else if x.class_of == FP_INFINITY then struct {value = value, causes = no_causes}
  else {
    let (significand, exponent) = fp_finite_parts(value);
    let (even, half) : (int, int) =
      if exponent % 2 == 0 then (significand, exponent / 2) else (2 * significand, (exponent - 1) / 2);
    let extra = trailing_significand_bits(width) + 3;
    let scaled = even * pow2(2 * extra);
    let root = integer_square_root(scaled);
    let bound = if root * root == scaled then to_real(root) else to_real(2 * root + 1) / to_real(2);
    fp_round(width, false, bound * power_of_two(half - extra))
  }
}
