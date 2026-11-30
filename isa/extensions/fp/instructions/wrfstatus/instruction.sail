val WRFSTATUS : operand(16) -> unit
function WRFSTATUS(src) = {
  let value = [FSTATUS with bits = read(src)];
  FSTATUS = [FSTATUS with DN = value[DN], DAZ = value[DAZ], FTZ = value[FTZ], RM = value[RM],
    NV_EN = value[NV_EN], DZ_EN = value[DZ_EN], OF_EN = value[OF_EN], UF_EN = value[UF_EN],
    NX_EN = value[NX_EN]];
  FP_STATE_MODIFIED = 0b1
}
