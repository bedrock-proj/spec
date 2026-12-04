enum memory_order = {RELAXED, ACQUIRE, RELEASE, ACQREL, SEQCST}

// A code that the memory-order table does not give is reserved.
val memory_order_code : bits(3) -> option(memory_order)
function memory_order_code(o) = match o {
  0b000 => Some(RELAXED),
  0b001 => Some(ACQUIRE),
  0b010 => Some(RELEASE),
  0b011 => Some(ACQREL),
  0b100 => Some(SEQCST),
  _ => None(),
}
