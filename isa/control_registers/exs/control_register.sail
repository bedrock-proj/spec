val validate_EXS : bits(64) -> unit
function validate_EXS(value) =
  if not(valid_segment(Mk_SEGMENT_value(value))) then raise_event(INVALID_CONTROL_VALUE)
