// The governing bits of a predicate register value, as the Predicates section of the Data Formats chapter gives: for an
// element size of B bytes, bit iB governs element i.

$[sail_helper "Vector Elements"]
val predicate_elements : forall 'n 'e, 'n >= 1 & 'e in {8, 16, 32, 64}.
  (int('n), int('e), bits(PREDICATE_width)) -> vector('n, bool)
function predicate_elements(count, size, value) = {
  var active : vector('n, bool) = vector_init(false);
  foreach (index from 0 to count - 1) active[index] = slice(value, index * (size / 8), 1) == 0b1;
  active
}

// A committed write of a Pn register sets VECTOR_STATE_MODIFIED.
val written_PREDICATE : unit -> unit
function written_PREDICATE() = VECTOR_STATE_MODIFIED = 0b1
