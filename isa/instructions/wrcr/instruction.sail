union clause instruction = WRCR : (gpr_index, bits(16))

function clause instruction_privilege(WRCR(_)) = Supervisor

function clause execute(WRCR(src, dst)) = {
  let value = read_gpr(src);
  if control_register_access(dst) != CR_read_write then raise(INVALID_CONTROL_SELECTOR);
  if (value & control_register_reserved(dst)) != sail_zeros(64) then raise(RESERVED_CONTROL_BITS);
  if not_bool(control_register_values_valid(dst, value)) then raise(INVALID_CONTROL_VALUE);
  control_register_write(dst, value)
}

// WRCR Rn, <imm16>
function clause decode_medium(0b11101101010001 @ s : bits(4)) = Some(WRCR(Gpr_index(s), take_payload(2)))
