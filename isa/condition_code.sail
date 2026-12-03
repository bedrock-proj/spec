// The test of each condition code on the four integer flags: the flags of FLAGS, the flags that REPcc makes from the
// observed value of an iteration, or the flags that CMPJcc and TESTJcc compute.

$[sail_helper "Conditions"]
val condition_test : (CONDITION_CODE, bits(1), bits(1), bits(1), bits(1)) -> bool
function condition_test(condition, z, n, c, v) = match condition {
  CONDITION_CODE_T => true,
  CONDITION_CODE_F => false,
  CONDITION_CODE_EQ => z == 0b1,
  CONDITION_CODE_NE => z == 0b0,
  CONDITION_CODE_ULT => c == 0b1,
  CONDITION_CODE_UGE => c == 0b0,
  CONDITION_CODE_MI => n == 0b1,
  CONDITION_CODE_PL => n == 0b0,
  CONDITION_CODE_VS => v == 0b1,
  CONDITION_CODE_VC => v == 0b0,
  CONDITION_CODE_ULE => c == 0b1 | z == 0b1,
  CONDITION_CODE_UGT => c == 0b0 & z == 0b0,
  CONDITION_CODE_LT => n != v,
  CONDITION_CODE_GE => n == v,
  CONDITION_CODE_LE => z == 0b1 | n != v,
  CONDITION_CODE_GT => z == 0b0 & n == v,
}

// Conditions section of the Flags and Condition Codes chapter: each condition and its pair are opposite.
$[property ":query (~E assertion & A return & ~E match_failure & ~E overflow) | ~A assumption"]
private val prop_condition_pairs : (bits(1), bits(1), bits(1), bits(1)) -> bool
function prop_condition_pairs(z, n, c, v) =
  condition_test(CONDITION_CODE_T, z, n, c, v) != condition_test(CONDITION_CODE_F, z, n, c, v)
  & condition_test(CONDITION_CODE_EQ, z, n, c, v) != condition_test(CONDITION_CODE_NE, z, n, c, v)
  & condition_test(CONDITION_CODE_ULT, z, n, c, v) != condition_test(CONDITION_CODE_UGE, z, n, c, v)
  & condition_test(CONDITION_CODE_MI, z, n, c, v) != condition_test(CONDITION_CODE_PL, z, n, c, v)
  & condition_test(CONDITION_CODE_VS, z, n, c, v) != condition_test(CONDITION_CODE_VC, z, n, c, v)
  & condition_test(CONDITION_CODE_ULE, z, n, c, v) != condition_test(CONDITION_CODE_UGT, z, n, c, v)
  & condition_test(CONDITION_CODE_LT, z, n, c, v) != condition_test(CONDITION_CODE_GE, z, n, c, v)
  & condition_test(CONDITION_CODE_LE, z, n, c, v) != condition_test(CONDITION_CODE_GT, z, n, c, v)

$[sail_helper "Conditions"]
val condition_holds : CONDITION_CODE -> bool
function condition_holds(condition) = condition_test(condition, FLAGS[Z], FLAGS[N], FLAGS[C], FLAGS[V])
