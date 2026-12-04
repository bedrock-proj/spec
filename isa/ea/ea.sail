// Effective addresses: the forms of a profile, the decode of a compact field and an extended descriptor, and the
// address calculation. An extension adds its profile and the forms of its own.

scattered enum ea_profile
enum clause ea_profile = EA

scattered enum ea_form
enum clause ea_form = FORM_GPR
enum clause ea_form = FORM_GPRDISP
enum clause ea_form = FORM_SPDISP
enum clause ea_form = FORM_PCDISP
enum clause ea_form = FORM_SP
enum clause ea_form = FORM_ABS
enum clause ea_form = FORM_IMM
enum clause ea_form = FORM_EXT
enum clause ea_form = FORM_SEGBASE
enum clause ea_form = FORM_SEGZERO
enum clause ea_form = FORM_BASEPOSTINC
enum clause ea_form = FORM_BASEPREDEC
enum clause ea_form = FORM_SEGIDXPOSTINC
enum clause ea_form = FORM_SEGIDXPREDEC
enum clause ea_form = FORM_SEGIDX
enum clause ea_form = FORM_SEGBASEPOSTINC
enum clause ea_form = FORM_SEGBASEPREDEC
enum clause ea_form = FORM_SEGZEROIDXPOSTINC
enum clause ea_form = FORM_SEGZEROIDXPREDEC
enum clause ea_form = FORM_SEGZEROIDX
enum clause ea_form = FORM_SPIDXPOSTINC
enum clause ea_form = FORM_SPIDXPREDEC
enum clause ea_form = FORM_SPIDX
enum clause ea_form = FORM_PCIDXPOSTINC
enum clause ea_form = FORM_PCIDXPREDEC
enum clause ea_form = FORM_PCIDX

enum ea_update = {No_update, Post_increment, Pre_decrement}

union ea_base = {
  Base_zero : unit,
  Base_gpr : gpr_index,
  Base_sp : unit,
  Base_pc : unit,
}

struct ea_memory = {
  segment : option(segment_register),
  base : ea_base,
  base_update : ea_update,
  index : option(gpr_index),
  index_update : ea_update,
  displacement : bits(64),
}

// A decoded EA operand. An extension adds the immediate of its profile.
scattered union ea_operand
union clause ea_operand = EA_memory : ea_memory
union clause ea_operand = EA_immediate : bits(64)

// What a compact value selects. The payload follows the descriptors of the instruction. An extension adds the
// payload of its immediate.
scattered enum ea_payload
enum clause ea_payload = Payload_none
enum clause ea_payload = Payload_displacement
enum clause ea_payload = Payload_immediate

struct ea_compact = {
  form : ea_form,
  memory : ea_memory,
  payload : ea_payload,
  payload_bits : range(0, 64),
  descriptor_bytes : range(0, 2),
}

let no_memory : ea_memory = struct {
  segment = None(),
  base = Base_zero(),
  base_update = No_update,
  index = None(),
  index_update = No_update,
  displacement = sail_zeros(64),
}

val payload_size_bits : bits(2) -> range(8, 64)
function payload_size_bits(d) = match d {
  0b00 => 8,
  0b01 => 16,
  0b10 => 32,
  0b11 => 64,
}

// The compact encodings of the base profile.
val base_compact : bits(7) -> option(ea_compact)
function base_compact(c) = match c {
  0b000 @ r : bits(4) => Some(struct {
    form = FORM_GPR, memory = {no_memory with base = Base_gpr(Gpr_index(r))}, payload = Payload_none,
    payload_bits = 0, descriptor_bytes = 0,
  }),
  0b1 @ r : bits(4) @ d : bits(2) => Some(struct {
    form = FORM_GPRDISP, memory = {no_memory with base = Base_gpr(Gpr_index(r))}, payload = Payload_displacement,
    payload_bits = payload_size_bits(d), descriptor_bytes = 0,
  }),
  0b00100 @ d : bits(2) => Some(struct {
    form = FORM_SPDISP, memory = {no_memory with base = Base_sp()}, payload = Payload_displacement,
    payload_bits = payload_size_bits(d), descriptor_bytes = 0,
  }),
  0b00101 @ d : bits(2) => Some(struct {
    form = FORM_PCDISP, memory = {no_memory with base = Base_pc()}, payload = Payload_displacement,
    payload_bits = payload_size_bits(d), descriptor_bytes = 0,
  }),
  0b0011000 => Some(struct {
    form = FORM_SP, memory = {no_memory with base = Base_sp()}, payload = Payload_none,
    payload_bits = 0, descriptor_bytes = 0,
  }),
  0b001101 @ d : bits(1) => Some(struct {
    form = FORM_ABS, memory = no_memory, payload = Payload_displacement,
    payload_bits = payload_size_bits(0b1 @ d), descriptor_bytes = 0,
  }),
  0b00111 @ d : bits(2) => Some(struct {
    form = FORM_IMM, memory = no_memory, payload = Payload_immediate,
    payload_bits = payload_size_bits(d), descriptor_bytes = 0,
  }),
  0b01100 @ d : bits(2) => Some(struct {
    form = FORM_EXT, memory = no_memory, payload = Payload_displacement,
    payload_bits = payload_size_bits(d), descriptor_bytes = 1,
  }),
  0b0110100 => Some(struct {
    form = FORM_EXT, memory = no_memory, payload = Payload_none, payload_bits = 0, descriptor_bytes = 1,
  }),
  0b01110 @ d : bits(2) => Some(struct {
    form = FORM_EXT, memory = no_memory, payload = Payload_displacement,
    payload_bits = payload_size_bits(d), descriptor_bytes = 2,
  }),
  0b0111100 => Some(struct {
    form = FORM_EXT, memory = no_memory, payload = Payload_none, payload_bits = 0, descriptor_bytes = 2,
  }),
  _ => None(),
}

// The extended descriptors of the base profile, by the descriptor length.
val base_descriptor : (range(1, 2), bits(16)) -> option((ea_form, ea_memory))
function base_descriptor(n, d) = {
  if n == 1 then match d[7 .. 0] {
    0b0 @ s : bits(3) @ b : bits(4) =>
      Some((FORM_SEGBASE, {no_memory with segment = Some(sreg(s)), base = Base_gpr(Gpr_index(b))})),
    0b1 @ s : bits(3) @ 0b0011 => Some((FORM_SEGZERO, {no_memory with segment = Some(sreg(s))})),
    0b1 @ b : bits(4) @ 0b100 =>
      Some((FORM_BASEPOSTINC, {no_memory with base = Base_gpr(Gpr_index(b)), base_update = Post_increment})),
    0b1 @ b : bits(4) @ 0b101 =>
      Some((FORM_BASEPREDEC, {no_memory with base = Base_gpr(Gpr_index(b)), base_update = Pre_decrement})),
    _ => None(),
  } else match d {
    0b1 @ s : bits(3) @ 0b0000 @ b : bits(4) @ i : bits(4) => Some((FORM_SEGIDXPOSTINC,
      {no_memory with segment = Some(sreg(s)), base = Base_gpr(Gpr_index(b)), index = Some(Gpr_index(i)), index_update = Post_increment})),
    0b1 @ s : bits(3) @ 0b0001 @ b : bits(4) @ i : bits(4) => Some((FORM_SEGIDXPREDEC,
      {no_memory with segment = Some(sreg(s)), base = Base_gpr(Gpr_index(b)), index = Some(Gpr_index(i)), index_update = Pre_decrement})),
    0b1 @ s : bits(3) @ 0b0010 @ b : bits(4) @ i : bits(4) => Some((FORM_SEGIDX,
      {no_memory with segment = Some(sreg(s)), base = Base_gpr(Gpr_index(b)), index = Some(Gpr_index(i))})),
    0b1 @ s : bits(3) @ 0b1000 @ b : bits(4) @ 0b0000 => Some((FORM_SEGBASEPOSTINC,
      {no_memory with segment = Some(sreg(s)), base = Base_gpr(Gpr_index(b)), base_update = Post_increment})),
    0b1 @ s : bits(3) @ 0b1000 @ b : bits(4) @ 0b0001 => Some((FORM_SEGBASEPREDEC,
      {no_memory with segment = Some(sreg(s)), base = Base_gpr(Gpr_index(b)), base_update = Pre_decrement})),
    0b1 @ s : bits(3) @ 0b10010000 @ i : bits(4) => Some((FORM_SEGZEROIDXPOSTINC,
      {no_memory with segment = Some(sreg(s)), index = Some(Gpr_index(i)), index_update = Post_increment})),
    0b1 @ s : bits(3) @ 0b10010001 @ i : bits(4) => Some((FORM_SEGZEROIDXPREDEC,
      {no_memory with segment = Some(sreg(s)), index = Some(Gpr_index(i)), index_update = Pre_decrement})),
    0b1 @ s : bits(3) @ 0b10010010 @ i : bits(4) => Some((FORM_SEGZEROIDX,
      {no_memory with segment = Some(sreg(s)), index = Some(Gpr_index(i))})),
    0b100010100000 @ i : bits(4) => Some((FORM_SPIDXPOSTINC,
      {no_memory with base = Base_sp(), index = Some(Gpr_index(i)), index_update = Post_increment})),
    0b100010100001 @ i : bits(4) => Some((FORM_SPIDXPREDEC,
      {no_memory with base = Base_sp(), index = Some(Gpr_index(i)), index_update = Pre_decrement})),
    0b100010100010 @ i : bits(4) => Some((FORM_SPIDX, {no_memory with base = Base_sp(), index = Some(Gpr_index(i))})),
    0b100010110000 @ i : bits(4) => Some((FORM_PCIDXPOSTINC,
      {no_memory with base = Base_pc(), index = Some(Gpr_index(i)), index_update = Post_increment})),
    0b100010110001 @ i : bits(4) => Some((FORM_PCIDXPREDEC,
      {no_memory with base = Base_pc(), index = Some(Gpr_index(i)), index_update = Pre_decrement})),
    0b100010110010 @ i : bits(4) => Some((FORM_PCIDX, {no_memory with base = Base_pc(), index = Some(Gpr_index(i))})),
    _ => None(),
  }
}

// The compact encodings of a profile.
val profile_compact : (ea_profile, bits(7)) -> option(ea_compact)
scattered function profile_compact
function clause profile_compact(EA, c) = base_compact(c)

// Whether a profile has an extended form.
val profile_has_form : (ea_profile, ea_form) -> bool
scattered function profile_has_form
function clause profile_has_form(EA, _) = true

// The autoupdate amounts of a profile for the interpretation width of the operand: the base amount and the index
// amount.
val profile_update_amounts : (ea_profile, int) -> (int, int)
scattered function profile_update_amounts
function clause profile_update_amounts(EA, scale) = (scale, 1)

val form_is_excluded : (ea_form, list(ea_form)) -> bool
function form_is_excluded(form, excluded) = match excluded {
  [||] => false,
  f :: rest => f == form | form_is_excluded(form, rest),
}

// The decode of an EA compact field, before the payloads. It records the field check of an excluded form and the
// compact-selector check of a value that no form takes.
val decode_compact : (ea_profile, bits(7), list(ea_form)) -> ea_compact
function decode_compact(profile, c, excluded) = match profile_compact(profile, c) {
  Some(compact) => {
    require_field(not_bool(form_is_excluded(compact.form, excluded)));
    compact
  },
  None() => {
    decode_fail(Check_compact_selector, INVALID_ADDRESSING_FORM);
    struct {form = FORM_GPR, memory = no_memory, payload = Payload_none, payload_bits = 0, descriptor_bytes = 0}
  },
}

// The extended descriptor of a compact value that selects one, in the first group of payloads.
val take_ea_descriptor : (ea_profile, ea_compact, list(ea_form)) -> ea_memory
function take_ea_descriptor(profile, compact, excluded) =
  if compact.descriptor_bytes == 0 then compact.memory
  else {
    let n : range(1, 2) = if compact.descriptor_bytes == 1 then 1 else 2;
    let d = take_descriptor(n);
    match base_descriptor(n, d) {
      Some((form, memory)) => {
        if not_bool(profile_has_form(profile, form)) then decode_fail(Check_descriptor, INVALID_ADDRESSING_FORM)
        else if form_is_excluded(form, excluded) then decode_fail(Check_descriptor, RESERVED_INSTRUCTION_ENCODING);
        memory
      },
      None() => {
        decode_fail(Check_descriptor, INVALID_ADDRESSING_FORM);
        no_memory
      },
    }
  }

// The EA payload of a decoded compact value, in the second group of payloads.
val take_ea_payload : (ea_payload, ea_compact, ea_memory) -> ea_operand
scattered function take_ea_payload
function clause take_ea_payload(Payload_none, _, memory) = EA_memory(memory)
function clause take_ea_payload(Payload_displacement, compact, memory) =
  EA_memory({memory with displacement = take_signed(compact.payload_bits)})
function clause take_ea_payload(Payload_immediate, compact, _) = EA_immediate(take_signed(compact.payload_bits))

// An EA operand with one compact field: its descriptor, then its payload.
val decode_ea : (ea_profile, bits(7), list(ea_form)) -> ea_operand
function decode_ea(profile, c, excluded) = {
  let compact = decode_compact(profile, c, excluded);
  let memory = take_ea_descriptor(profile, compact, excluded);
  take_ea_payload(compact.payload, compact, memory)
}

// One term of an address. A postincrement uses the temporary value and then increments it. A predecrement
// decrements the temporary value and then uses it.
val register_term : (ea_base, ea_update, int) -> bits(64)
function register_term(base, update, step) = {
  let current : bits(64) = match base {
    Base_zero() => sail_zeros(64),
    Base_gpr(r) => read_gpr(r),
    Base_sp() => read_sp(),
    Base_pc() => PC,
  };
  let updated : bits(64) = match update {
    No_update => current,
    Post_increment => wrap64(unsigned(current) + step),
    Pre_decrement => wrap64(unsigned(current) - step),
  };
  if update != No_update then match base {
    Base_gpr(r) => write_gpr(r, updated),
    Base_sp() => write_sp(updated),
    _ => model_error("an autoupdate of a register that no form updates"),
  };
  if update == Pre_decrement then updated else current
}

// The effective address and the segment of a memory form. It evaluates the base term, then the index term, then the
// displacement. The scale is the interpretation width in bytes.
val ea_address : (ea_profile, ea_memory, int) -> (bits(64), segment_register)
function ea_address(profile, m, scale) = {
  let (base_step, index_step) = profile_update_amounts(profile, scale);
  let base = register_term(m.base, m.base_update, base_step);
  let index : int = match m.index {
    Some(i) => unsigned(register_term(Base_gpr(i), m.index_update, index_step)) * scale,
    None() => 0,
  };
  let segment : segment_register = match (m.segment, m.base) {
    (Some(s), _) => s,
    (None(), Base_sp()) => SEG_SS,
    (None(), Base_pc()) => SEG_CS,
    _ => SEG_DS,
  };
  (wrap64(unsigned(base) + index + unsigned(m.displacement)), segment)
}
