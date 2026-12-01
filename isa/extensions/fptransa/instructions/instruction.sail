// The approximate transcendental instructions: the result that the implementation gives inside the domain of an
// accuracy contract (FPTRANSA Common Model chapter).

$[sail_helper "Approximations"]
val quarter_pi : unit -> real
function quarter_pi() =
  to_real(7853981633974483096156608458198757210493) / to_real(10000000000000000000000000000000000000000)

// The results that the implementation gives inside the contract domains, each with its contract ID. A scenario sets
// them; the low bits of a result are the result in the format of the operation.
register fptransa_results : list((int, bits(64))) = [||]

val fptransa_result_of : (int, list((int, bits(64)))) -> bits(64)
function fptransa_result_of(contract, results) = match results {
  [||] => {
    assert(false, "the implementation gives a result for each contract");
    sail_zeros(64)
  },
  (id, result) :: rest => if id == contract then result else fptransa_result_of(contract, rest),
}

$[sail_helper "Approximations"]
val fptransa_approximation : forall 'n, 'n in {32, 64}. (int, bits('n)) -> bits('n)
function fptransa_approximation(contract, source) = {
  let result = fptransa_result_of(contract, fptransa_results)[length(source) - 1 .. 0];
  assert(not(fp_is_nan(result) | fp_is_infinite(result)), "a result inside a contract domain is finite");
  result
}

val fptransa_results_for : (int, list((int, bits(64)))) -> list(bits(64))
function fptransa_results_for(contract, results) = match results {
  [||] => [||],
  (id, result) :: rest =>
    if id == contract then result :: fptransa_results_for(contract, rest) else fptransa_results_for(contract, rest),
}

$[sail_helper "Approximations"]
val fptransa_approximation_pair : forall 'n, 'n in {32, 64}. (int, bits('n)) -> (bits('n), bits('n))
function fptransa_approximation_pair(contract, source) = match fptransa_results_for(contract, fptransa_results) {
  first :: second :: _ => {
    let width = length(source);
    let one : bits('n) = first[width - 1 .. 0];
    let other : bits('n) = second[width - 1 .. 0];
    assert(not(fp_is_nan(one) | fp_is_infinite(one) | fp_is_nan(other) | fp_is_infinite(other)),
      "the results inside a contract domain are finite");
    (one, other)
  },
  _ => {
    assert(false, "the implementation gives two results for a paired contract");
    (sail_zeros(length(source)), sail_zeros(length(source)))
  },
}

$[sail_helper "Approximations"]
val fptransa_rounded_rational : forall 'n, 'n in {32, 64}. (int, bits('n), option(real)) -> fp_rounded('n)
function fptransa_rounded_rational(contract, source, reference) = {
  let width = length(source);
  let result = fptransa_result_of(contract, fptransa_results)[width - 1 .. 0];
  assert(not(fp_is_nan(result)), "a result inside a contract domain is not a NaN");
  if fp_is_infinite(result) then fp_round(width, result[width - 1] == bitone, power_of_two(bias(width) + 1))
  else {
    let decoded = fp_decode(result);
    let exact : bool = match reference {
      Some(value) => decoded.class_of == FP_FINITE & signed_value(decoded) == value,
      None() => false,
    };
    let tiny = decoded.class_of == FP_FINITE & decoded.magnitude < power_of_two(1 - bias(width));
    if not(exact) then fp_inexact_result(result)
    else if tiny & FSTATUS[FTZ] == 0b1 then
      struct {value = fp_encode(width, decoded.negative, 0, 0), causes = {no_causes with UF = true, NX = true}}
    else struct {value = result, causes = {no_causes with UF = fp_underflow(tiny, false)}}
  }
}

$[sail_helper "Approximations"]
val fptransa_rounded : forall 'n, 'n in {32, 64}. (int, bits('n)) -> fp_rounded('n)
function fptransa_rounded(contract, source) = fptransa_rounded_rational(contract, source, None())

$[sail_helper "Approximations"]
val fptransa_exact : forall 'n, 'n in {32, 64}. (int('n), bool, real) -> fp_rounded('n)
function fptransa_exact(width, negative, magnitude) =
  fp_exact(width, if negative then to_real(0) - magnitude else magnitude, negative)

$[sail_helper "Approximations"]
val fptransa_infinity : forall 'n, 'n in {32, 64}. (int('n), bool) -> fp_rounded('n)
function fptransa_infinity(width, negative) =
  struct {value = fp_encode(width, negative, 2 * bias(width) + 1, 0), causes = no_causes}

$[sail_helper "Approximations"]
val fptransa_pole : forall 'n, 'n in {32, 64}. (int('n), bool) -> fp_rounded('n)
function fptransa_pole(width, negative) = {fptransa_infinity(width, negative) with causes = {no_causes with DZ = true}}

$[sail_helper "Approximations"]
val write_fp_pair : forall 'n, 'n in {32, 64}. (operand('n), fp_rounded('n), operand('n), fp_rounded('n)) -> unit
function write_fp_pair(first_operand, first, second_operand, second) = {
  let causes = fp_tested_causes(fp_join(first.causes, second.causes));
  write(first_operand, first.value);
  write(second_operand, second.value);
  fp_accrued_causes(causes)
}

// base raised to the integer power k, as a rational number.
val rational_power : (int, int) -> real
function rational_power(base, k) = {
  var power : int = 1;
  foreach (i from 1 to abs_int(k)) power = power * base;
  if k >= 0 then to_real(power) else to_real(1) / to_real(power)
}

$[sail_helper "Approximations"]
val exact_power : forall 'n, 'n in {32, 64}. (int, bits('n)) -> option(real)
function exact_power(base, x) = {
  let magnitude = fp_magnitude(x);
  let whole = floor(magnitude);
  if to_real(whole) != magnitude | whole > 1100 then None()
  else Some(rational_power(base, if x[length(x) - 1] == bitone then 0 - whole else whole))
}

$[sail_helper "Approximations"]
val exact_logarithm : forall 'n, 'n in {32, 64}. (int, bits('n)) -> option(real)
function exact_logarithm(base, x) = {
  let magnitude = fp_magnitude(x);
  var k : int = 0;
  var power : real = to_real(1);
  if magnitude >= to_real(1) then {
    while power < magnitude & k < 1100 do {
      power = power * to_real(base);
      k = k + 1
    }
  } else {
    while power > magnitude & k > 0 - 1100 do {
      power = power / to_real(base);
      k = k - 1
    }
  };
  if power == magnitude then Some(to_real(k)) else None()
}
