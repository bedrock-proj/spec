// The instructions. Each instruction file adds its constructor, its decode clauses, its privilege and its body.
scattered union instruction

enum privilege = {Unprivileged, Supervisor}

val instruction_privilege : instruction -> privilege
scattered function instruction_privilege

val execute : instruction -> unit
scattered function execute

// The decode of each opcode space, from the bits after the framing.
val decode_extrashort : bits(7) -> option(instruction)
scattered function decode_extrashort

val decode_short : bits(14) -> option(instruction)
scattered function decode_short

val decode_medium : bits(18) -> option(instruction)
scattered function decode_medium

val decode_long : bits(26) -> option(instruction)
scattered function decode_long

val decode_extralong : bits(34) -> option(instruction)
scattered function decode_extralong

val decode_xxlong : bits(42) -> option(instruction)
scattered function decode_xxlong

// Fetches and decodes the instruction at PC. It raises the event of the first condition of the Decode Results
// section that is true.
val decode : unit -> instruction
function decode() = {
  let (space, bits) = fetch_record();
  let found : option(instruction) = match space {
    EXTRASHORT => decode_extrashort(bits[6 .. 0]),
    SHORT => decode_short(bits[13 .. 0]),
    MEDIUM => decode_medium(bits[17 .. 0]),
    LONG => decode_long(bits[25 .. 0]),
    EXTRALONG => decode_extralong(bits[33 .. 0]),
    XXLONG => decode_xxlong(bits[41 .. 0]),
    CUSTOM => None(),
  };
  match found {
    None() => raise(INVALID_OPCODE),
    Some(instruction) => match decode_failure {
      Some((_, kind)) => raise(kind),
      None() => instruction,
    },
  }
}
