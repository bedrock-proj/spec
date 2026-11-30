val WRFFLAGS : operand(16) -> unit
function WRFFLAGS(src) = {
  let value = [FFLAGS with bits = read(src)];
  FFLAGS = [FFLAGS with NV = value[NV], DZ = value[DZ], OF = value[OF], UF = value[UF], NX = value[NX]];
  FP_STATE_MODIFIED = 0b1
}
