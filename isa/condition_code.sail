// The test of each condition code on FLAGS.

$[sail_helper "Conditions"]
val condition_holds : CONDITION_CODE -> bool
function condition_holds(condition) = match condition {
  CONDITION_CODE_T => true,
  CONDITION_CODE_F => false,
  CONDITION_CODE_EQ => FLAGS[Z] == 0b1,
  CONDITION_CODE_NE => FLAGS[Z] == 0b0,
  CONDITION_CODE_ULT => FLAGS[C] == 0b1,
  CONDITION_CODE_UGE => FLAGS[C] == 0b0,
  CONDITION_CODE_MI => FLAGS[N] == 0b1,
  CONDITION_CODE_PL => FLAGS[N] == 0b0,
  CONDITION_CODE_VS => FLAGS[V] == 0b1,
  CONDITION_CODE_VC => FLAGS[V] == 0b0,
  CONDITION_CODE_ULE => FLAGS[C] == 0b1 | FLAGS[Z] == 0b1,
  CONDITION_CODE_UGT => FLAGS[C] == 0b0 & FLAGS[Z] == 0b0,
  CONDITION_CODE_LT => FLAGS[N] != FLAGS[V],
  CONDITION_CODE_GE => FLAGS[N] == FLAGS[V],
  CONDITION_CODE_LE => FLAGS[Z] == 0b1 | FLAGS[N] != FLAGS[V],
  CONDITION_CODE_GT => FLAGS[Z] == 0b0 & FLAGS[N] == FLAGS[V],
}
