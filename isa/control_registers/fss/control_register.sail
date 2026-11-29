val validate_FSS : bits(64) -> unit
function validate_FSS(value) =
  if not(valid_segment(Mk_SEGMENT_value(value))) then raise_event(INVALID_CONTROL_VALUE)
