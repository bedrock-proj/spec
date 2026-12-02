val VGATHER : forall 'e, 'e in {8, 16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(PREDICATE_width), element_address, operand(VECTOR_width)) -> unit
function VGATHER(size, govern, completion, address, dst) = {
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
    var elements = vector_elements(count, size, read(dst));
    elements[i] = read_element_at(address, size, i);
    write(dst, vector_value(elements));
    completed[i] = true;
    pending[i] = false;
    write(completion, predicate_value(size, completed));
    if any_element(pending) then continue_instruction()
  }
}
