// Registers of the base ISA.

newtype gpr_index = Gpr_index : bits(4)

val gpr_number : gpr_index -> range(0, 15)
function gpr_number(Gpr_index(n)) = unsigned(n)

register GENERAL : vector(16, bits(64))
register SP : bits(64)
register PC : bits(64)

register CS : bits(64)
register DS : bits(64)
register SS : bits(64)
register XS : bits(64)
register GS : vector(5, bits(64))

// A segment register. An SREG field selects DS, SS, XS and GS0 through GS4.
enum segment_register = {SEG_CS, SEG_DS, SEG_SS, SEG_XS, SEG_GS0, SEG_GS1, SEG_GS2, SEG_GS3, SEG_GS4}

val sreg : bits(3) -> segment_register
function sreg(s) = match s {
  0b000 => SEG_DS,
  0b001 => SEG_SS,
  0b010 => SEG_XS,
  0b011 => SEG_GS0,
  0b100 => SEG_GS1,
  0b101 => SEG_GS2,
  0b110 => SEG_GS3,
  0b111 => SEG_GS4,
}

bitfield FLAGS_value : bits(16) = {
  Z : 3,
  N : 2,
  C : 1,
  V : 0,
}

register FLAGS : FLAGS_value

bitfield STATUS_value : bits(16) = {
  UO : 10,
  EDEPTH : 9 .. 6,
  IE : 5,
  PM : 4,
  RF : 3,
  TF : 2,
  NI : 1,
  EA : 0,
}

register STATUS : STATUS_value

register LPC : bits(64)

bitfield LPA_value : bits(64) = {
  A : 63,
  PA : 62 .. 0,
}

register LPA : LPA_value

register DFA : bits(1)

// The temporary state of the instruction in progress: its writes in order, the latest first. Operand evaluation
// and the instruction read through it. The commit applies the writes in order, and an event discards them.
scattered union pending_write
union clause pending_write = Write_GPR : (gpr_index, bits(64))
union clause pending_write = Write_SP : bits(64)
union clause pending_write = Write_PC : bits(64)
union clause pending_write = Write_FLAGS : FLAGS_value
union clause pending_write = Write_segment : (segment_register, bits(64))

register pending_writes : list(pending_write) = [||]

val stage_write : pending_write -> unit
function stage_write(w) = pending_writes = w :: pending_writes

val pending_gpr : (list(pending_write), range(0, 15)) -> option(bits(64))
function pending_gpr(writes, n) = match writes {
  [||] => None(),
  Write_GPR(i, v) :: rest => if gpr_number(i) == n then Some(v) else pending_gpr(rest, n),
  _ :: rest => pending_gpr(rest, n),
}

val read_gpr : gpr_index -> bits(64)
function read_gpr(i) = match pending_gpr(pending_writes, gpr_number(i)) {
  Some(v) => v,
  None() => GENERAL[gpr_number(i)],
}

val write_gpr : (gpr_index, bits(64)) -> unit
function write_gpr(i, v) = stage_write(Write_GPR(i, v))

val pending_sp : list(pending_write) -> option(bits(64))
function pending_sp(writes) = match writes {
  [||] => None(),
  Write_SP(v) :: _ => Some(v),
  _ :: rest => pending_sp(rest),
}

val read_sp : unit -> bits(64)
function read_sp() = match pending_sp(pending_writes) {
  Some(v) => v,
  None() => SP,
}

val write_sp : bits(64) -> unit
function write_sp(v) = stage_write(Write_SP(v))

val pending_pc : list(pending_write) -> option(bits(64))
function pending_pc(writes) = match writes {
  [||] => None(),
  Write_PC(v) :: _ => Some(v),
  _ :: rest => pending_pc(rest),
}

// A control transfer writes the PC that the next instruction starts at.
val write_pc : bits(64) -> unit
function write_pc(v) = stage_write(Write_PC(v))

val pending_flags : list(pending_write) -> option(FLAGS_value)
function pending_flags(writes) = match writes {
  [||] => None(),
  Write_FLAGS(v) :: _ => Some(v),
  _ :: rest => pending_flags(rest),
}

val read_flags : unit -> FLAGS_value
function read_flags() = match pending_flags(pending_writes) {
  Some(v) => v,
  None() => FLAGS,
}

val write_flags : FLAGS_value -> unit
function write_flags(v) = stage_write(Write_FLAGS(v))

val pending_segment : (list(pending_write), segment_register) -> option(bits(64))
function pending_segment(writes, s) = match writes {
  [||] => None(),
  Write_segment(r, v) :: rest => if r == s then Some(v) else pending_segment(rest, s),
  _ :: rest => pending_segment(rest, s),
}

val committed_segment : segment_register -> bits(64)
function committed_segment(s) = match s {
  SEG_CS => CS,
  SEG_DS => DS,
  SEG_SS => SS,
  SEG_XS => XS,
  SEG_GS0 => GS[0],
  SEG_GS1 => GS[1],
  SEG_GS2 => GS[2],
  SEG_GS3 => GS[3],
  SEG_GS4 => GS[4],
}

val read_segment : segment_register -> bits(64)
function read_segment(s) = match pending_segment(pending_writes, s) {
  Some(v) => v,
  None() => committed_segment(s),
}

// The privilege mode of the instruction in progress.
val in_user_mode : unit -> bool
function in_user_mode() = STATUS[PM] == 0b0

val apply_write : pending_write -> unit
scattered function apply_write
function clause apply_write(Write_GPR(i, v)) = GENERAL[gpr_number(i)] = v
function clause apply_write(Write_SP(v)) = SP = v
function clause apply_write(Write_PC(v)) = PC = v
function clause apply_write(Write_FLAGS(v)) = FLAGS = v
function clause apply_write(Write_segment(s, v)) = match s {
  SEG_CS => CS = v,
  SEG_DS => DS = v,
  SEG_SS => SS = v,
  SEG_XS => XS = v,
  SEG_GS0 => GS[0] = v,
  SEG_GS1 => GS[1] = v,
  SEG_GS2 => GS[2] = v,
  SEG_GS3 => GS[3] = v,
  SEG_GS4 => GS[4] = v,
}

// Applies the writes in the order in which the instruction made them.
val apply_writes : list(pending_write) -> unit
function apply_writes(writes) = match writes {
  [||] => (),
  w :: rest => {
    apply_writes(rest);
    apply_write(w)
  },
}
