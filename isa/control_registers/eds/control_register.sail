val validate_EDS : bits(64) -> unit
function validate_EDS(value) =
  if not(valid_segment(Mk_SEGMENT_value(value))) then raise_event(INVALID_CONTROL_VALUE)
