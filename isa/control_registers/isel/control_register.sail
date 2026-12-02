// WORD selects the identities 64 x WORD through 64 x WORD + 63. A valid word holds an implemented nonzero identity: one
// from 1 through ICAP.MAX_ID.
val validate_ISEL : bits(64) -> unit
function validate_ISEL(value) = {
  let first = 64 * unsigned(Mk_ISEL_value(value)[WORD]);
  if max_int(first, 1) > unsigned(ICAP[MAX_ID]) then raise_event(INVALID_CONTROL_VALUE)
}
