val validate_ECS : bits(64) -> unit
function validate_ECS(value) =
  if not(valid_segment(Mk_SEGMENT_value(value))) then raise_event(INVALID_CONTROL_VALUE)
