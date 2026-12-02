val VFNEG_IN_PLACE : forall 'e, 'e in {16, 32, 64}. (int('e), operand(PREDICATE_width), operand(VECTOR_width)) -> unit
function VFNEG_IN_PLACE(size, govern, dst) = {
  let count = element_count(size);
  let active = predicate_elements(count, size, read(govern));
  let elements = read_elements(count, size, active, dst);
  var result = elements;
  foreach (i from 0 to count - 1) if active[i] then {
    let sign = if elements[i][size - 1] == bitone then bitzero else bitone;
    result[i] = [elements[i] with (size - 1) = sign]
  };
  write_elements(count, size, active, dst, result)
}

val VFNEG : forall 'e, 'e in {16, 32, 64}.
  (int('e), operand(PREDICATE_width), operand(VECTOR_width), operand(VECTOR_width)) -> unit
function VFNEG(size, govern, src, dst) = {
  let count = element_count(size);
  let active = predicate_elements(count, size, read(govern));
  let elements = read_elements(count, size, active, src);
  var result = elements;
  foreach (i from 0 to count - 1) if active[i] then {
    let sign = if elements[i][size - 1] == bitone then bitzero else bitone;
    result[i] = [elements[i] with (size - 1) = sign]
  };
  write_elements(count, size, active, dst, result)
}
