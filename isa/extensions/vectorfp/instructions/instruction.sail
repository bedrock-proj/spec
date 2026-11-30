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
