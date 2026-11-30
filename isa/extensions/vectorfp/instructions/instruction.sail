// The vector floating-point operations: each active element has its own result and causes, and the instruction tests
// the causes of all active elements together, as the Vector Floating-Point Elements section of the Data Formats
// chapter gives.

// The results of the active elements of a vector floating-point operation and their joined causes.
struct fp_elements('n : Int, 'e : Int) = {
  values : vector('n, bits('e)),
  causes : fp_causes,
}

$[sail_helper "Vector Floating-Point"]
val write_fp_elements : forall 'n 'e, 'n >= 1 & 'e in {16, 32, 64}.
  (int('n), int('e), vector('n, bool), operand(VECTOR_width), fp_elements('n, 'e)) -> unit
function write_fp_elements(count, size, active, destination, results) = {
  let causes = fp_tested_causes(results.causes);
  write_elements(count, size, active, destination, results.values);
  fp_accrued_causes(causes)
}

$[sail_helper "Vector Floating-Point"]
val element_square_roots : forall 'n 'e, 'n >= 1 & 'e in {16, 32, 64}.
  (vector('n, bool), vector('n, bits('e))) -> fp_elements('n, 'e)
function element_square_roots(active, sources) = {
  var results = sources;
  var causes = no_causes;
  foreach (index from 0 to length(sources) - 1)
    if active[index] then {
      let root = fp_sqrt(sources[index]);
      results[index] = root.value;
      causes = fp_join(causes, root.causes)
    };
  struct {values = results, causes = causes}
}

$[sail_helper "Vector Floating-Point"]
val ordered_sum : forall 'n 'e, 'n >= 1 & 'e in {16, 32, 64}. (vector('n, bool), vector('n, bits('e))) -> fp_rounded('e)
function ordered_sum(active, elements) = {
  var sum : bits('e) = fp_encode(length(elements[0]), true, 0, 0);
  var causes = no_causes;
  foreach (index from 0 to length(elements) - 1)
    if active[index] then {
      let added = fp_add(sum, elements[index]);
      sum = added.value;
      causes = fp_join(causes, added.causes)
    };
  struct {value = sum, causes = causes}
}

// The sign of each selected element of magnitudes replaced by the sign of the element of signs. The result is defined
// bit by bit: it applies none of the steps of a floating-point operation and generates no cause.
$[sail_helper "Vector Floating-Point"]
val element_copied_signs : forall 'n 'e, 'n >= 1 & 'e in {16, 32, 64}.
  (vector('n, bool), vector('n, bits('e)), vector('n, bits('e))) -> vector('n, bits('e))
function element_copied_signs(active, magnitudes, signs) = {
  var results = magnitudes;
  foreach (index from 0 to length(magnitudes) - 1)
    if active[index] then {
      let top = length(magnitudes[index]) - 1;
      results[index] = [magnitudes[index] with top = signs[index][top]]
    };
  results
}

// The container of a conversion element: the larger of the source width and the result width.
$[sail_helper "Vector Floating-Point"]
val conversion_container : forall 'm 'd, 'm in {8, 16, 32, 64} & 'd in {16, 32, 64}.
  (int('m), int('d)) -> {'c, 'c in {16, 32, 64} & 'c >= 'm & 'c >= 'd. int('c)}
function conversion_container(source_width, width) = if source_width >= width then source_width else width

$[sail_helper "Vector Floating-Point"]
val float_conversions : forall 'n 'c 'm 'd,
  'n >= 1 & 'c in {16, 32, 64} & 'm in {16, 32, 64} & 'd in {16, 32, 64} & 'm <= 'c & 'd <= 'c.
  (int('d), int('m), vector('n, bool), vector('n, bits('c)), vector('n, bits('c))) -> fp_elements('n, 'c)
function float_conversions(width, source_width, active, sources, destinations) = {
  var results = destinations;
  var causes = no_causes;
  foreach (index from 0 to length(sources) - 1)
    if active[index] then {
      let source : bits('m) = truncate(sources[index], source_width);
      let converted = fp_convert(width, source);
      results[index] = set_slice_bits(length(destinations[index]), width, destinations[index], 0, converted.value);
      causes = fp_join(causes, converted.causes)
    };
  struct {values = results, causes = causes}
}

$[sail_helper "Vector Floating-Point"]
val integer_conversions : forall 'n 'c 'm 'd,
  'n >= 1 & 'c in {16, 32, 64} & 'm in {8, 16, 32, 64} & 'd in {16, 32, 64} & 'm <= 'c & 'd <= 'c.
  (int('d), int('m), bool, vector('n, bool), vector('n, bits('c)), vector('n, bits('c))) -> fp_elements('n, 'c)
function integer_conversions(width, source_width, is_signed, active, sources, destinations) = {
  var results = destinations;
  var causes = no_causes;
  foreach (index from 0 to length(sources) - 1)
    if active[index] then {
      let source : bits('m) = truncate(sources[index], source_width);
      let value : int = if is_signed then as_signed(source) else as_unsigned(source);
      let converted = fp_exact(width, to_real(value), false);
      results[index] = set_slice_bits(length(destinations[index]), width, destinations[index], 0, converted.value);
      causes = fp_join(causes, converted.causes)
    };
  struct {values = results, causes = causes}
}

// The lesser of each selected pair of elements, first before second in operand order, by the rules of FMIN.
$[sail_helper "Vector Floating-Point"]
val element_minimums : forall 'n 'e, 'n >= 1 & 'e in {16, 32, 64}.
  (vector('n, bool), vector('n, bits('e)), vector('n, bits('e))) -> fp_elements('n, 'e)
function element_minimums(active, firsts, seconds) = {
  var results = firsts;
  var causes = no_causes;
  foreach (index from 0 to length(firsts) - 1)
    if active[index] then {
      let selected = fp_minimum(firsts[index], seconds[index]);
      results[index] = selected.value;
      causes = fp_join(causes, selected.causes)
    };
  struct {values = results, causes = causes}
}

// The greater of each selected pair of elements, first before second in operand order, by the rules of FMAX.
$[sail_helper "Vector Floating-Point"]
val element_maximums : forall 'n 'e, 'n >= 1 & 'e in {16, 32, 64}.
  (vector('n, bool), vector('n, bits('e)), vector('n, bits('e))) -> fp_elements('n, 'e)
function element_maximums(active, firsts, seconds) = {
  var results = firsts;
  var causes = no_causes;
  foreach (index from 0 to length(firsts) - 1)
    if active[index] then {
      let selected = fp_maximum(firsts[index], seconds[index]);
      results[index] = selected.value;
      causes = fp_join(causes, selected.causes)
    };
  struct {values = results, causes = causes}
}

$[sail_helper "Vector Floating-Point"]
val element_quotients : forall 'n 'e, 'n >= 1 & 'e in {16, 32, 64}.
  (vector('n, bool), vector('n, bits('e)), vector('n, bits('e))) -> fp_elements('n, 'e)
function element_quotients(active, dividends, divisors) = {
  var results = dividends;
  var causes = no_causes;
  foreach (index from 0 to length(dividends) - 1)
    if active[index] then {
      let quotient = fp_divide(dividends[index], divisors[index]);
      results[index] = quotient.value;
      causes = fp_join(causes, quotient.causes)
    };
  struct {values = results, causes = causes}
}

// The fused (+/- first * second) +/- addend of each selected element, rounded once, as fp_fused gives.
$[sail_helper "Vector Floating-Point"]
val element_fused : forall 'n 'e, 'n >= 1 & 'e in {16, 32, 64}.
  (vector('n, bool), vector('n, bits('e)), vector('n, bits('e)), vector('n, bits('e)), bool, bool) ->
  fp_elements('n, 'e)
function element_fused(active, addends, firsts, seconds, negate_product, negate_addend) = {
  var results = addends;
  var causes = no_causes;
  foreach (index from 0 to length(addends) - 1)
    if active[index] then {
      let fused = fp_fused(addends[index], firsts[index], seconds[index], negate_product, negate_addend);
      results[index] = fused.value;
      causes = fp_join(causes, fused.causes)
    };
  struct {values = results, causes = causes}
}

// Each selected element rounded to an integral value in the direction mode. An inexact result generates no NX.
$[sail_helper "Vector Floating-Point"]
val element_integrals : forall 'n 'e, 'n >= 1 & 'e in {16, 32, 64}.
  (FSTATUS_RM, vector('n, bool), vector('n, bits('e))) -> fp_elements('n, 'e)
function element_integrals(mode, active, sources) = {
  var results = sources;
  var causes = no_causes;
  foreach (index from 0 to length(sources) - 1)
    if active[index] then {
      let integral = fp_round_integral_toward(mode, sources[index]);
      results[index] = integral.value;
      causes = fp_join(causes, integral.causes)
    };
  struct {values = results, causes = causes}
}

// The class bitmap of each selected element, zero-extended to the element width. It generates no cause.
$[sail_helper "Vector Floating-Point"]
val element_class_bitmaps : forall 'n 'e, 'n >= 1 & 'e in {16, 32, 64}.
  (vector('n, bool), vector('n, bits('e))) -> vector('n, bits('e))
function element_class_bitmaps(active, sources) = {
  var results = sources;
  foreach (index from 0 to length(sources) - 1)
    if active[index] then results[index] = zero_extend(length(sources[index]), fp_class_bitmap(sources[index]));
  results
}

// The selected elements reduced in element order by the rules of FMIN: the reduction starts with the first selected
// element and takes the lesser of the result so far and each selected element, that first element included. With no
// selected element the result is positive infinity.
$[sail_helper "Vector Floating-Point"]
val ordered_minimum : forall 'n 'e, 'n >= 1 & 'e in {16, 32, 64}. (vector('n, bool), vector('n, bits('e))) -> fp_rounded('e)
function ordered_minimum(active, elements) = {
  var result : bits('e) = fp_infinity(length(elements[0]), false);
  var started : bool = false;
  var causes = no_causes;
  foreach (index from 0 to length(elements) - 1)
    if active[index] then {
      if not(started) then {
        result = elements[index];
        started = true
      };
      let selected = fp_minimum(result, elements[index]);
      result = selected.value;
      causes = fp_join(causes, selected.causes)
    };
  struct {value = result, causes = causes}
}

// The selected elements reduced in element order by the rules of FMAX, as ordered_minimum reduces them by FMIN. With
// no selected element the result is negative infinity.
$[sail_helper "Vector Floating-Point"]
val ordered_maximum : forall 'n 'e, 'n >= 1 & 'e in {16, 32, 64}. (vector('n, bool), vector('n, bits('e))) -> fp_rounded('e)
function ordered_maximum(active, elements) = {
  var result : bits('e) = fp_infinity(length(elements[0]), true);
  var started : bool = false;
  var causes = no_causes;
  foreach (index from 0 to length(elements) - 1)
    if active[index] then {
      if not(started) then {
        result = elements[index];
        started = true
      };
      let selected = fp_maximum(result, elements[index]);
      result = selected.value;
      causes = fp_join(causes, selected.causes)
    };
  struct {value = result, causes = causes}
}

// Each selected source element of source_width bits converted toward zero to an integer of width bits, signed or
// unsigned, in the low bits of its destination container. The other bits of the container keep their values.
$[sail_helper "Vector Floating-Point"]
val to_integer_conversions : forall 'n 'c 'm 'd,
  'n >= 1 & 'c in {16, 32, 64} & 'm in {16, 32, 64} & 'd in {32, 64} & 'm <= 'c & 'd <= 'c.
  (int('d), int('m), bool, vector('n, bool), vector('n, bits('c)), vector('n, bits('c))) -> fp_elements('n, 'c)
function to_integer_conversions(width, source_width, is_signed, active, sources, destinations) = {
  var results = destinations;
  var causes = no_causes;
  foreach (index from 0 to length(sources) - 1)
    if active[index] then {
      let source : bits('m) = truncate(sources[index], source_width);
      let converted : fp_rounded('d) = fp_truncated_integer(width, is_signed, source);
      results[index] = set_slice_bits(length(destinations[index]), width, destinations[index], 0, converted.value);
      causes = fp_join(causes, converted.causes)
    };
  struct {values = results, causes = causes}
}
