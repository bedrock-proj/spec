// An entry address is 16-byte aligned, canonical while PTCR.PE is 1, and executable under ECS.
val valid_entry_address : bits(64) -> bool
function valid_entry_address(entry) = {
  if entry[3 .. 0] != 0x0 | (PTCR[PE] == 0b1 & not(canonical(entry))) then false
  else {
    let location : address = struct {segment = ref ECS, offset = entry};
    try {
      let _ = translate_access(location, 1, ACCESS_FETCH, false);
      true
    } catch {
      Event(_) => false,
    }
  }
}

val validate_EPC : bits(64) -> unit
function validate_EPC(value) = if not(valid_entry_address(value)) then raise_event(INVALID_CONTROL_VALUE)
