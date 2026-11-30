val WRSTATUS : operand(16) -> unit
function WRSTATUS(src) = {
  let value = [STATUS with bits = read(src)];
  let updated = [STATUS with IE = value[IE], NI = value[NI], TF = value[TF], RF = value[RF]];
  if value.bits != updated.bits then raise_event(RESERVED_CONTROL_BITS);
  STATUS = updated
}
