// The control registers. Each register adds clauses for its selector. step.sail gives the clauses of a selector
// that no register has.

enum control_register_access = {CR_absent, CR_read_only, CR_read_write}

// Whether WRCR has a writable register at the selector, in the current state.
val control_register_access : bits(16) -> control_register_access
scattered function control_register_access

// The reserved bits of the register.
val control_register_reserved : bits(16) -> bits(64)
scattered function control_register_reserved

// Whether each field that names a value table holds a value of its table.
val control_register_values_valid : (bits(16), bits(64)) -> bool
scattered function control_register_values_valid

// The other checks of the register, and the staging of the write and its effects.
val control_register_write : (bits(16), bits(64)) -> unit
scattered function control_register_write

union clause pending_write = Write_control_register : (bits(16), bits(64))

val commit_control_register : (bits(16), bits(64)) -> unit
scattered function commit_control_register

function clause apply_write(Write_control_register(selector, value)) = commit_control_register(selector, value)

// A register that accepts a complete valid segment value.
val write_segment_control_register : (bits(16), bits(64)) -> unit
function write_segment_control_register(selector, value) = {
  if not_bool(segment_value_is_valid(value)) then raise(INVALID_CONTROL_VALUE);
  stage_write(Write_control_register(selector, value))
}

// A register that accepts a complete stack top aligned to 64 bytes.
val write_stack_top_control_register : (bits(16), bits(64)) -> unit
function write_stack_top_control_register(selector, value) = {
  if value[5 .. 0] != 0b000000 then raise(INVALID_CONTROL_VALUE);
  stage_write(Write_control_register(selector, value))
}
