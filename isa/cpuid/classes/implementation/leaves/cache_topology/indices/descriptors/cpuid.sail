// The descriptors: LEVEL (bits 5 through 2) from 1 through 15, TYPE (bits 1 through 0) a value of its value table, in
// increasing order of level and then type with no two of the same level and type, and a line of 2^LINE_LOG2 bytes
// (LINE_LOG2 in bits 11 through 6) that divides MAINTENANCE_GRANULE_BYTES. The sharing fields are TBD.
val valid_CPUID_CACHE_TOPOLOGY_DESCRIPTORS : list(bits(64)) -> bool
function valid_CPUID_CACHE_TOPOLOGY_DESCRIPTORS(descriptors) = {
  var valid : bool = true;
  var previous : int = 0;
  var rest = descriptors;
  while not(is_empty(rest)) do {
    match rest {
      descriptor :: others => {
        let level = unsigned(descriptor[5 .. 2]);
        let kind = unsigned(descriptor[1 .. 0]);
        let line = unsigned(descriptor[11 .. 6]);
        if level < 1 | kind < 1 | 4 * level + kind <= previous then valid = false;
        if line > 12 | maintenance_granule_bytes % pow2(line) != 0 then valid = false;
        previous = 4 * level + kind;
        rest = others
      },
      [||] => (),
    }
  };
  valid
}
