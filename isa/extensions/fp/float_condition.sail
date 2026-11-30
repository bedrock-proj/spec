// The flags of a floating-point relation, as the Floating-Point Comparisons section of the Flags and Condition Codes
// chapter gives.

struct relation_flags = {
  Z : bits(1),
  N : bits(1),
  C : bits(1),
  V : bits(1),
}

$[sail_helper "Floating-Point Comparison"]
val flags_of_relation : fp_relation -> relation_flags
function flags_of_relation(relation) = match relation {
  FP_GREATER => struct {Z = 0b0, N = 0b0, C = 0b0, V = 0b0},
  FP_EQUAL => struct {Z = 0b1, N = 0b0, C = 0b0, V = 0b0},
  FP_LESS => struct {Z = 0b0, N = 0b1, C = 0b1, V = 0b0},
  FP_UNORDERED => struct {Z = 0b0, N = 0b0, C = 0b0, V = 0b1},
}
