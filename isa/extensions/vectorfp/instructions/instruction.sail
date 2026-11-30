// The vector floating-point operations: each active element has its own result and causes, and the instruction tests
// the causes of all active elements together, as the Vector Floating-Point Elements section of the Data Formats
// chapter gives.

$[sail_helper "Vector Floating-Point"]
val element_square_roots : forall 'n 'e, 'n >= 1 & 'e in {16, 32, 64}.
  (vector('n, bool), vector('n, bits('e))) -> vector('n, bits('e))
function element_square_roots(active, sources) = {
  var results = sources;
  var causes = no_causes;
  foreach (index from 0 to length(sources) - 1)
    if active[index] then {
      let root = fp_square_root(sources[index]);
      results[index] = root.value;
      causes = fp_join(causes, root.causes)
    };
  fp_signal_causes(causes);
  results
}

$[sail_helper "Vector Floating-Point"]
val ordered_sum : forall 'n 'e, 'n >= 1 & 'e in {16, 32, 64}. (vector('n, bool), vector('n, bits('e))) -> bits('e)
function ordered_sum(active, elements) = {
  var sum : bits('e) = fp_encode(length(elements[0]), true, 0, 0);
  var causes = no_causes;
  foreach (index from 0 to length(elements) - 1)
    if active[index] then {
      let added = fp_sum(sum, elements[index]);
      sum = added.value;
      causes = fp_join(causes, added.causes)
    };
  fp_signal_causes(causes);
  sum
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
  (int('d), int('m), vector('n, bool), vector('n, bits('c)), vector('n, bits('c))) -> vector('n, bits('c))
function float_conversions(width, source_width, active, sources, destinations) = {
  var results = destinations;
  var causes = no_causes;
  foreach (index from 0 to length(sources) - 1)
    if active[index] then {
      let source : bits('m) = truncate(sources[index], source_width);
      let converted = fp_converted(width, source);
      results[index] = set_slice_bits(length(destinations[index]), width, destinations[index], 0, converted.value);
      causes = fp_join(causes, converted.causes)
    };
  fp_signal_causes(causes);
  results
}

$[sail_helper "Vector Floating-Point"]
val integer_conversions : forall 'n 'c 'm 'd,
  'n >= 1 & 'c in {16, 32, 64} & 'm in {8, 16, 32, 64} & 'd in {16, 32, 64} & 'm <= 'c & 'd <= 'c.
  (int('d), int('m), bool, vector('n, bool), vector('n, bits('c)), vector('n, bits('c))) -> vector('n, bits('c))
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
  fp_signal_causes(causes);
  results
}
