// The FP extension: its registers, its state, the value of a floating-point operand and the steps of a
// floating-point operation of the Data Formats chapter.

enum clause exception_kind = FLOATING_POINT_EXCEPTION
function clause exception_attributes(FLOATING_POINT_EXCEPTION) =
  struct {selector = 0x000060, frame = ERROR, saved = Saved_instruction}

enum clause operation_size = H
enum clause operation_size = S
enum clause operation_size = D

function clause size_bits(H) = 16
function clause size_bits(S) = 32
function clause size_bits(D) = 64

// The floating-point size sets, by the value of a size field.
val size_sd : bits(1) -> operation_size
function size_sd(z) = if z == 0b0 then S else D

register FLOAT : vector(16, bits(64))


register FFLAGS : FFLAGS_value


register FSTATUS : FSTATUS_value

register FP_STATE_MODIFIED : bits(1)

union clause pending_write = Write_FLOAT : (float_index, bits(64))
union clause pending_write = Write_FFLAGS : FFLAGS_value

val pending_float : (list(pending_write), range(0, 15)) -> option(bits(64))
function pending_float(writes, n) = match writes {
  [||] => None(),
  Write_FLOAT(i, v) :: rest => if float_number(i) == n then Some(v) else pending_float(rest, n),
  _ :: rest => pending_float(rest, n),
}

val pending_fflags : list(pending_write) -> option(FFLAGS_value)
function pending_fflags(writes) = match writes {
  [||] => None(),
  Write_FFLAGS(v) :: _ => Some(v),
  _ :: rest => pending_fflags(rest),
}

val read_fflags : unit -> FFLAGS_value
function read_fflags() = match pending_fflags(pending_writes) {
  Some(v) => v,
  None() => FFLAGS,
}

// A committed write of an F register or FFLAGS sets FP_STATE_MODIFIED.
function clause apply_write(Write_FLOAT(i, v)) = {
  FLOAT[float_number(i)] = v;
  FP_STATE_MODIFIED = 0b1
}
function clause apply_write(Write_FFLAGS(v)) = {
  FFLAGS = v;
  FP_STATE_MODIFIED = 0b1
}

union clause register_location = Location_float : float_index

function clause read_register_location(Location_float(i)) = match pending_float(pending_writes, float_number(i)) {
  Some(v) => v,
  None() => FLOAT[float_number(i)],
}
function clause write_register_location(Location_float(i), v) = stage_write(Write_FLOAT(i, v))

val float_operand : bits(4) -> operand
function float_operand(r) = Operand_register(Location_float(Float_index(r)))

// The widths of the biased exponent field and the trailing significand field of a format.
struct fp_format = {
  w : range(5, 11),
  t : range(10, 52),
}

val format_of : operation_size -> fp_format
function format_of(size) = match size {
  H => struct {w = 5, t = 10},
  S => struct {w = 8, t = 23},
  D => struct {w = 11, t = 52},
  _ => model_error("a floating-point operation of an integer size"),
}

val emax : fp_format -> int
function emax(f) = pow2(f.w - 1) - 1

// The value of an operand: a zero, a finite value sign * significand * 2^exponent, an infinity or a NaN.
union fp_value = {
  FP_zero : bool,
  FP_finite : (bool, int, int),
  FP_infinity : bool,
  FP_nan : (bool, bits(64)),
}

// The exception causes, in the bit order of FFLAGS.
type fp_causes = bits(5)

let cause_none : fp_causes = 0b00000
let cause_nv : fp_causes = 0b10000
let cause_dz : fp_causes = 0b01000
let cause_of : fp_causes = 0b00100
let cause_uf : fp_causes = 0b00010
let cause_nx : fp_causes = 0b00001

// Reads an encoding of a format. DAZ replaces a subnormal operand with a zero of the same sign.
val fp_decode : (fp_format, bits(64)) -> fp_value
function fp_decode(f, v) = {
  let x = unsigned(v);
  let negative = fmod_int(tdiv_int(x, pow2(f.w + f.t)), 2) == 1;
  let e = fmod_int(tdiv_int(x, pow2(f.t)), pow2(f.w));
  let t = fmod_int(x, pow2(f.t));
  let bias = emax(f);
  if e == pow2(f.w) - 1 then {
    if t == 0 then FP_infinity(negative)
    else FP_nan(fmod_int(tdiv_int(t, pow2(f.t - 1)), 2) == 1, v)
  } else if e == 0 then {
    if t == 0 | FSTATUS[DAZ] == 0b1 then FP_zero(negative)
    else FP_finite(negative, t, 1 - bias - f.t)
  } else FP_finite(negative, pow2(f.t) + t, e - bias - f.t)
}

val fp_encode : (fp_format, bool, int, int) -> bits(64)
function fp_encode(f, negative, e, t) = {
  let s = if negative then 1 else 0;
  get_slice_int(64, s * pow2(f.w + f.t) + e * pow2(f.t) + t, 0)
}

val fp_default_nan : fp_format -> bits(64)
function fp_default_nan(f) = fp_encode(f, false, pow2(f.w) - 1, pow2(f.t - 1))

val fp_zero : (fp_format, bool) -> bits(64)
function fp_zero(f, negative) = fp_encode(f, negative, 0, 0)

val fp_infinity : (fp_format, bool) -> bits(64)
function fp_infinity(f, negative) = fp_encode(f, negative, pow2(f.w) - 1, 0)

// Quiets a NaN encoding: it sets bit t - 1 of T and keeps the sign and the payload.
val fp_quiet : (fp_format, bits(64)) -> bits(64)
function fp_quiet(f, v) = v | sail_shiftleft(0x0000000000000001, f.t - 1)

// A result and the causes that the operation generates.
struct fp_result = {
  value : bits(64),
  causes : fp_causes,
}

val bit_length : int -> int
function bit_length(x) = {
  var n : int = 0;
  var v : int = x;
  while v > 0 do {
    v = tdiv_int(v, 2);
    n = n + 1
  };
  n
}

// The magnitude m / 2^shift rounded to an integer by the rounding direction, and whether it is inexact.
val round_magnitude : (int, int, bool, bits(2)) -> (int, bool)
function round_magnitude(m, shift, negative, rm) =
  if shift <= 0 then (m * pow2(0 - shift), false)
  else {
    let q = tdiv_int(m, pow2(shift));
    let r = m - q * pow2(shift);
    let half = pow2(shift - 1);
    let up : bool = match rm {
      0b00 => r > half | (r == half & fmod_int(q, 2) == 1),
      0b01 => false,
      0b10 => negative & r > 0,
      _ => not_bool(negative) & r > 0,
    };
    (if up then q + 1 else q, r != 0)
  }

// Rounds the nonzero finite value sign * m * 2^exponent once to the format, by the rounding direction. It finds
// overflow and tininess from the value rounded with an unbounded exponent range, and FTZ replaces a tiny result
// with a zero of the same sign.
val fp_round : (fp_format, bool, int, int, bits(2)) -> fp_result
function fp_round(f, negative, m, exponent, rm) = {
  let p = f.t + 1;
  let shift = bit_length(m) - p;
  let (q0, inexact0) = round_magnitude(m, shift, negative, rm);
  let (q, e_unbounded) : (int, int) = if q0 == pow2(p) then (pow2(p - 1), exponent + shift + 1) else (q0, exponent + shift);
  let e_real = e_unbounded + p - 1;
  let bias = emax(f);
  let e_min = 1 - bias;
  if e_real > bias then {
    let to_infinity : bool = match rm {
      0b00 => true,
      0b01 => false,
      0b10 => negative,
      _ => not_bool(negative),
    };
    let value = if to_infinity then fp_infinity(f, negative) else fp_encode(f, negative, pow2(f.w) - 2, pow2(f.t) - 1);
    struct {value, causes = cause_of | cause_nx}
  } else if e_real < e_min then {
    let (qs, inexact) = round_magnitude(m, (e_min - p + 1) - exponent, negative, rm);
    if FSTATUS[FTZ] == 0b1 then struct {value = fp_zero(f, negative), causes = cause_uf | cause_nx}
    else {
      let value = if qs >= pow2(f.t) then fp_encode(f, negative, 1, qs - pow2(f.t)) else fp_encode(f, negative, 0, qs);
      let underflow = inexact | FSTATUS[UF_EN] == 0b1;
      struct {
        value,
        causes = (if underflow then cause_uf else cause_none) | (if inexact then cause_nx else cause_none),
      }
    }
  } else struct {
    value = fp_encode(f, negative, e_real + bias, q - pow2(f.t)),
    causes = if inexact0 then cause_nx else cause_none,
  }
}

val first_nan : list(fp_value) -> option(bits(64))
function first_nan(operands) = match operands {
  [||] => None(),
  FP_nan(_, v) :: _ => Some(v),
  _ :: rest => first_nan(rest),
}

val any_signaling : list(fp_value) -> bool
function any_signaling(operands) = match operands {
  [||] => false,
  FP_nan(quiet, _) :: rest => not_bool(quiet) | any_signaling(rest),
  _ :: rest => any_signaling(rest),
}

// The NaN result of an operation with a NaN operand: the first NaN operand in operand order, quieted, or the
// default NaN when DN is 1. A signaling NaN operand generates NV.
val fp_nan_result : (fp_format, list(fp_value), fp_causes) -> option(fp_result)
function fp_nan_result(f, operands, causes) = match first_nan(operands) {
  None() => None(),
  Some(v) => Some(struct {
    value = if FSTATUS[DN] == 0b1 then fp_default_nan(f) else fp_quiet(f, v),
    causes = causes | (if any_signaling(operands) then cause_nv else cause_none),
  }),
}

val fp_sign_of_zero_sum : (bool, bool) -> bool
function fp_sign_of_zero_sum(a, b) = if a == b then a else FSTATUS[RM] == 0b10

// An exact finite or zero term: sign, significand and exponent.
val fp_term : fp_value -> (bool, int, int)
function fp_term(v) = match v {
  FP_zero(negative) => (negative, 0, 0),
  FP_finite(negative, m, e) => (negative, m, e),
  _ => model_error("a term that is not finite"),
}

// The sum of two exact terms, rounded once. An exact zero sum takes the sign of the zero-sum rule.
val fp_sum_terms : (fp_format, (bool, int, int), (bool, int, int)) -> fp_result
function fp_sum_terms(f, (na, ma, ea), (nb, mb, eb)) = {
  let e = if ea < eb then ea else eb;
  let a = (if na then 0 - ma else ma) * pow2(ea - e);
  let b = (if nb then 0 - mb else mb) * pow2(eb - e);
  let sum = a + b;
  if sum == 0 then struct {value = fp_zero(f, fp_sign_of_zero_sum(na, nb)), causes = cause_none}
  else fp_round(f, sum < 0, if sum < 0 then 0 - sum else sum, e, FSTATUS[RM])
}

// dst + src, with dst first in operand order.
val fp_add : (operation_size, bits(64), bits(64)) -> fp_result
function fp_add(size, dst, src) = {
  let f = format_of(size);
  let a = fp_decode(f, dst);
  let b = fp_decode(f, src);
  match fp_nan_result(f, [|a, b|], cause_none) {
    Some(r) => r,
    None() => match (a, b) {
      (FP_infinity(na), FP_infinity(nb)) =>
        if na == nb then struct {value = fp_infinity(f, na), causes = cause_none}
        else struct {value = fp_default_nan(f), causes = cause_nv},
      (FP_infinity(n), _) => struct {value = fp_infinity(f, n), causes = cause_none},
      (_, FP_infinity(n)) => struct {value = fp_infinity(f, n), causes = cause_none},
      _ => fp_sum_terms(f, fp_term(a), fp_term(b)),
    },
  }
}

// lhs * rhs + dst with unbounded range and precision, rounded once. The operand order is dst, lhs, rhs.
val fp_multiply_add : (operation_size, bits(64), bits(64), bits(64)) -> fp_result
function fp_multiply_add(size, lhs, rhs, dst) = {
  let f = format_of(size);
  let l = fp_decode(f, lhs);
  let r = fp_decode(f, rhs);
  let d = fp_decode(f, dst);
  let invalid_product : bool = match (l, r) {
    (FP_zero(_), FP_infinity(_)) => true,
    (FP_infinity(_), FP_zero(_)) => true,
    _ => false,
  };
  let product_causes = if invalid_product then cause_nv else cause_none;
  match fp_nan_result(f, [|d, l, r|], product_causes) {
    Some(result) => result,
    None() => if invalid_product then struct {value = fp_default_nan(f), causes = cause_nv} else {
      let product_infinite : option(bool) = match (l, r) {
        (FP_infinity(a), FP_infinity(b)) => Some(a != b),
        (FP_infinity(a), FP_finite(b, _, _)) => Some(a != b),
        (FP_finite(a, _, _), FP_infinity(b)) => Some(a != b),
        _ => None(),
      };
      match (product_infinite, d) {
        (Some(np), FP_infinity(nd)) =>
          if np == nd then struct {value = fp_infinity(f, np), causes = cause_none}
          else struct {value = fp_default_nan(f), causes = cause_nv},
        (Some(np), _) => struct {value = fp_infinity(f, np), causes = cause_none},
        (None(), FP_infinity(nd)) => struct {value = fp_infinity(f, nd), causes = cause_none},
        (None(), _) => {
          let (nl, ml, el) = fp_term(l);
          let (nr, mr, er) = fp_term(r);
          fp_sum_terms(f, (nl != nr, ml * mr, el + er), fp_term(d))
        },
      }
    },
  }
}

// Converts an encoding of one format to another by the conversion rules: a NaN keeps its sign and the payload
// aligned at its most significant bit, and a finite value rounds once.
val fp_convert : (operation_size, operation_size, bits(64)) -> fp_result
function fp_convert(source, target, v) = {
  let ff = format_of(source);
  let ft = format_of(target);
  match fp_decode(ff, v) {
    FP_zero(n) => struct {value = fp_zero(ft, n), causes = cause_none},
    FP_infinity(n) => struct {value = fp_infinity(ft, n), causes = cause_none},
    FP_finite(n, m, e) => fp_round(ft, n, m, e, FSTATUS[RM]),
    FP_nan(quiet, raw) => {
      let x = unsigned(raw);
      let negative = fmod_int(tdiv_int(x, pow2(ff.w + ff.t)), 2) == 1;
      let payload = fmod_int(x, pow2(ff.t));
      let moved = if ft.t >= ff.t then payload * pow2(ft.t - ff.t) else tdiv_int(payload, pow2(ff.t - ft.t));
      let value = fp_encode(ft, negative, pow2(ft.w) - 1, moved);
      struct {
        value = if FSTATUS[DN] == 0b1 then fp_default_nan(ft) else fp_quiet(ft, value),
        causes = if quiet then cause_none else cause_nv,
      }
    },
  }
}

// The value of a floating-point operand in the operation format, and the causes of its conversion.
val read_fp : (located, operation_size) -> (bits(64), fp_causes)
scattered function read_fp
function clause read_fp(Located_register(r), size) = {
  let 'b = size_bytes(size);
  (sail_zero_extend(read(Located_register(r), b), 64), cause_none)
}
function clause read_fp(Located_memory(m), size) = {
  let 'b = size_bytes(size);
  (sail_zero_extend(memory_read(m, b), 64), cause_none)
}

// Writes a floating-point result. The causes of the operation and of an FEA immediate conversion are tested once
// against their enable bits. An enabled cause raises FLOATING_POINT_EXCEPTION, and the instruction writes neither
// the destination nor FFLAGS. Otherwise it writes the destination and then sets the flag of each cause.
val write_fp : (located, operation_size, fp_result, fp_causes) -> unit
function write_fp(dst, size, result, conversion) = {
  let causes = result.causes | conversion;
  let enabled = causes & FSTATUS.bits[4 .. 0];
  if enabled != cause_none then
    raise_with(FLOATING_POINT_EXCEPTION, {no_payload with error_code = sail_zero_extend(enabled, 64)});
  let 'b = size_bytes(size);
  write(dst, b, truncate(result.value, 8 * b));
  stage_write(Write_FFLAGS(Mk_FFLAGS_value(read_fflags().bits | sail_zero_extend(causes, 16))))
}
