val validate_DSS : bits(64) -> unit
function validate_DSS(value) =
  if not(valid_segment(Mk_SEGMENT_value(value))) then raise_event(INVALID_CONTROL_VALUE)
