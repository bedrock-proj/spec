// A saved user STATUS value has PM, EA, EDEPTH and UO clear.
val valid_user_status : STATUS_value -> bool
function valid_user_status(saved) =
  saved[PM] == 0b0 & saved[EA] == 0b0 & saved[EDEPTH] == 0x0 & saved[UO] == 0b0

val validate_UCTL : bits(64) -> unit
function validate_UCTL(value) = {
  let candidate = Mk_UCTL_value(value);
  if candidate[V] == 0b1
     & not(valid_segment(UCS) & valid_segment(UDS) & valid_segment(USS) & valid_segment(UXS)
           & valid_user_status(Mk_STATUS_value(candidate[STATUS])))
  then raise_event(INVALID_CONTROL_VALUE)
}
