union clause instruction = CMPXCHG : (operation_size, memory_order, gpr_index, gpr_index, operand)

function clause instruction_privilege(CMPXCHG(_)) = Unprivileged

function clause execute(CMPXCHG(size, order, expected, desired, memory)) = {
  let 'b = size_bytes(size);
  let x = Located_register(Location_gpr(expected));
  let original = read(x, b);
  let new_value = read(Located_register(Location_gpr(desired)), b);
  let observed : bits(8 * 'b) = match locate(memory, Atomic_access, b, 0x02) {
    Located_memory(m) => atomic_compare_swap(m, b, order, original, new_value),
    _ => model_error("a CMPXCHG memory operand that is not memory"),
  };
  write(x, b, observed);
  write_flags([Mk_FLAGS_value(sail_zeros(16)) with Z = bool_bit(observed == original)])
}

// CMPXCHG.{B|W|L|Q}/order Rn, Rn, <ea>
function clause decode_extralong(0b11111100010100 @ z : bits(2) @ o : bits(3) @ x : bits(4) @ d : bits(4) @ e : bits(7)) = {
  let order : memory_order = match memory_order_code(o) {
    Some(order) => order,
    None() => {
      require_field(false);
      RELAXED
    },
  };
  let memory = decode_ea(EA, e, [|FORM_IMM|]);
  Some(CMPXCHG(size_bwlq(z), order, Gpr_index(x), Gpr_index(d), Operand_ea(EA, memory)))
}
