// The FP types that clauses of base scattered unions use. They come before the base declares those unions.

newtype float_index = Float_index : bits(4)

val float_number : float_index -> range(0, 15)
function float_number(Float_index(n)) = unsigned(n)


bitfield FFLAGS_value : bits(16) = {
  NV : 4,
  DZ : 3,
  OF : 2,
  UF : 1,
  NX : 0,
}

bitfield FSTATUS_value : bits(16) = {
  DN : 9,
  DAZ : 8,
  FTZ : 7,
  RM : 6 .. 5,
  NV_EN : 4,
  DZ_EN : 3,
  OF_EN : 2,
  UF_EN : 1,
  NX_EN : 0,
}
