union clause instruction = VZIPLO : (operation_size, predicate_index, vector_index, vector_index)

function clause instruction_privilege(VZIPLO(_)) = Unprivileged

function clause execute(VZIPLO(size, govern, src, dst)) = {
  let count = element_count(size);
  if count < 2 then raise(RESERVED_INSTRUCTION_ENCODING);
  let old_dst = read_vector(dst);
  let old_src = read_vector(src);
  var result : vector_bits = old_dst;
  foreach (k from 0 to tdiv_int(count, 2) - 1) {
    result = set_element(result, size, 2 * k, element(old_dst, size, k));
    result = set_element(result, size, 2 * k + 1, element(old_src, size, k))
  };
  write_elements(dst, size, read_predicate(govern), result)
}

// VZIPLO.{B|W|L|Q} Pn, Vn, Vn
function clause decode_extralong(0b11111101111010111 @ z : bits(2) @ 0b0 @ p : bits(4) @ v : bits(5) @ w : bits(5)) = {
  require_feature(available_vector);
  Some(VZIPLO(size_bwlq(z), Predicate_index(p), Vector_index(v), Vector_index(w)))
}
