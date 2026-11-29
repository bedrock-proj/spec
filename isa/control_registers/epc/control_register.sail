val validate_EPC : bits(64) -> unit
function validate_EPC(value) = if not(valid_entry_address(value)) then raise_event(INVALID_CONTROL_VALUE)
