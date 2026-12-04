// The end of each scattered definition, and the execution of one instruction.

function clause decode_extrashort(_) = None()
function clause decode_short(_) = None()
function clause decode_medium(_) = None()
function clause decode_long(_) = None()
function clause decode_extralong(_) = None()
function clause decode_xxlong(_) = None()

function clause control_register_access(_) = CR_absent
function clause control_register_reserved(_) = sail_zeros(64)
function clause control_register_values_valid(_, _) = true
function clause control_register_write(_, _) = model_error("a write to a selector that has no writable register")
function clause commit_control_register(_, _) = model_error("a commit to a selector that has no writable register")
function clause read_fp(_, _) = model_error("a floating-point read of an operand that has no floating-point value")

end exception_kind
end exception_attributes
end operation_size
end size_bits
end pending_write
end apply_write
end control_register_access
end control_register_reserved
end control_register_values_valid
end control_register_write
end commit_control_register
end ea_profile
end ea_form
end ea_operand
end ea_payload
end take_ea_payload
end profile_compact
end profile_has_form
end profile_update_amounts
end register_location
end read_register_location
end write_register_location
end located
end locate_ea
end instruction
end instruction_privilege
end execute
end decode_extrashort
end decode_short
end decode_medium
end decode_long
end decode_extralong
end decode_xxlong
end read_fp

union step_result = {
  Step_committed : unit,
  Step_event : raised_event,
}

// Executes the instruction at PC. The commit writes the stores in order and then the register writes in order.
// An event discards the temporary state, and the step gives the event to event entry.
val step : unit -> step_result
function step() = {
  pending_writes = [||];
  pending_stores = [||];
  try {
    let instruction = decode();
    if instruction_privilege(instruction) == Supervisor & in_user_mode() then raise(PRIVILEGE_VIOLATION);
    execute(instruction);
    let next : bits(64) = match pending_pc(pending_writes) {
      Some(target) => target,
      None() => wrap64(unsigned(PC) + record_length),
    };
    write_stores(pending_stores);
    apply_writes(pending_writes);
    PC = next;
    pending_writes = [||];
    pending_stores = [||];
    Step_committed()
  } catch {
    Event(e) => {
      pending_writes = [||];
      pending_stores = [||];
      Step_event(e)
    },
  }
}
