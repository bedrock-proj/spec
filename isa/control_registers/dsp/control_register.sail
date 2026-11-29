val validate_DSP : bits(64) -> unit
function validate_DSP(value) =
  if value[5 .. 0] != 0b000000 then raise_event(INVALID_CONTROL_VALUE)
