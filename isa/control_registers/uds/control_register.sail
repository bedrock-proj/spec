// While UCTL.V is 1, the candidate bank holds the new value and the other bank registers, which are already valid.
val validate_UDS : bits(64) -> unit
function validate_UDS(value) =
  if UCTL[V] == 0b1 & not(valid_segment(Mk_SEGMENT_value(value))) then raise_event(INVALID_CONTROL_VALUE)
