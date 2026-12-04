bitfield PTCR_value : bits(64) = {
  ROOT_PAGE : 55 .. 14,
  TT : 3 .. 1,
  PE : 0,
}

register PTCR : PTCR_value

// The paging formats, by the value of PTCR.TT. The other values of TT are reserved.
enum paging_format = {LA45, LA56}

val tt_format : bits(3) -> option(paging_format)
function tt_format(tt) = match tt {
  0b010 => Some(LA45),
  0b011 => Some(LA56),
  _ => None(),
}

val format_is_supported : paging_format -> bool
function format_is_supported(f) = match f {
  LA45 => translation_format_la45,
  LA56 => translation_format_la56,
}

function clause control_register_access(0x0000) = CR_read_write
function clause control_register_reserved(0x0000) = 0xFF00000000003FF0
function clause control_register_values_valid(0x0000, value) = is_some(tt_format(Mk_PTCR_value(value)[TT]))

function clause control_register_write(0x0000, value) = {
  let v = Mk_PTCR_value(value);
  if v[PE] == 0b1 then {
    let supported : bool = match tt_format(v[TT]) {
      Some(f) => format_is_supported(f),
      None() => false,
    };
    if not_bool(supported) | unsigned(v[ROOT_PAGE]) * 16384 >= pow2(pabits) then raise(INVALID_CONTROL_VALUE)
  };
  stage_write(Write_control_register(0x0000, value))
}

function clause commit_control_register(0x0000, value) = PTCR = Mk_PTCR_value(value)
