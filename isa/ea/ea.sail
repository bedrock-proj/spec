// The autoupdate amounts of the base: the scale, which is the interpretation width in bytes, and 1.

val ea_amount_scale : int -> int
function ea_amount_scale(scale) = scale

val ea_amount_one : int -> int
function ea_amount_one(_) = 1

// The value of an immediate form: its payload at the width of its use.
val ea_immediate : forall 'n, 'n >= 0. (implicit('n), effective_address) -> operand('n)
function ea_immediate(width, ea) = Immediate(sail_mask(width, ea.payload))

// Compact Encodings section of the Effective Addresses chapter: in every compact encoding with a payload, the field d in
// bits 1 through 0 gives the size of the payload.
$[property ":query (~E assertion & A return & ~E match_failure & ~E overflow) | ~A assumption"]
private val prop_compact_payload_size : bits(7) -> bool
function prop_compact_payload_size(compact) =
  try {
    let (_, size) = EA_layout(compact);
    let field_size : int = match compact[1 .. 0] { 0b00 => 8, 0b01 => 16, 0b10 => 32, 0b11 => 64 };
    size == 0 | size == field_size
  } catch {
    _ => true
  }
