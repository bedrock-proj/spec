// The FEA profile. It shares the forms of EA other than SP and the integer immediate, and it has a floating-point
// immediate whose payload format can differ from the operation format.

enum clause ea_profile = FEA
enum clause ea_form = FORM_FEA_IMM
enum clause ea_payload = Payload_float_S
enum clause ea_payload = Payload_float_D

union clause ea_operand = EA_float_immediate : (operation_size, bits(64))
union clause located = Located_float_immediate : (operation_size, bits(64))

function clause profile_compact(FEA, c) = match c {
  0b0011110 => Some(struct {
    form = FORM_FEA_IMM, memory = no_memory, payload = Payload_float_S, payload_bits = 32, descriptor_bytes = 0,
  }),
  0b0011111 => Some(struct {
    form = FORM_FEA_IMM, memory = no_memory, payload = Payload_float_D, payload_bits = 64, descriptor_bytes = 0,
  }),
  _ => match base_compact(c) {
    Some(compact) => if compact.form == FORM_SP | compact.form == FORM_IMM then None() else Some(compact),
    None() => None(),
  },
}

function clause profile_has_form(FEA, _) = true
function clause profile_update_amounts(FEA, scale) = (scale, 1)

function clause take_ea_payload(Payload_float_S, _, _) = EA_float_immediate(S, take_unsigned(32))
function clause take_ea_payload(Payload_float_D, _, _) = EA_float_immediate(D, take_unsigned(64))

function clause locate_ea(_, EA_float_immediate(format, v), _, _, _) = Located_float_immediate(format, v)

// Operand evaluation converts an immediate of another format to the operation format.
function clause read_fp(Located_float_immediate(format, v), size) =
  if format == size then (v, cause_none)
  else {
    let converted = fp_convert(format, size, v);
    (converted.value, converted.causes)
  }
