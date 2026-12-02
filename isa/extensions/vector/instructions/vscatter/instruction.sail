val VSCATTER : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(PREDICATE_width), operand(VECTOR_width), element_address) -> unit
function VSCATTER(size, govern, completion, src, address) = {
  let count = element_count(size);
  let governed = predicate_elements(count, size, read(govern));
  var completed = predicate_elements(count, size, read(completion));
  var pending = governed;
  foreach (i from 0 to count - 1) {
    completed[i] = completed[i] & governed[i];
    pending[i] = governed[i] & not(completed[i])
  };
  write(completion, predicate_value(size, completed));
  if any_element(pending) then {
    let i = select_pending_element(pending);
    let elements = vector_elements(count, size, read(src));
    write_element_at(address, size, i, elements[i]);
    completed[i] = true;
    pending[i] = false;
    write(completion, predicate_value(size, completed));
    if any_element(pending) then continue_instruction()
  }
}
