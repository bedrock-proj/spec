val validate_SSP : bits(64) -> unit
function validate_SSP(value) =
  if value[5 .. 0] != 0b000000 then raise_event(INVALID_CONTROL_VALUE)
