// The size of an operation. The FP extension adds H, S and D.
scattered enum operation_size
enum clause operation_size = B
enum clause operation_size = W
enum clause operation_size = L
enum clause operation_size = Q

val size_bits : operation_size -> {8, 16, 32, 64}
scattered function size_bits
function clause size_bits(B) = 8
function clause size_bits(W) = 16
function clause size_bits(L) = 32
function clause size_bits(Q) = 64

val size_bytes : operation_size -> {1, 2, 4, 8}
function size_bytes(size) = match size_bits(size) {
  8 => 1,
  16 => 2,
  32 => 4,
  _ => 8,
}

// The size sets of the base ISA, by the value of a size field.
val size_bwlq : bits(2) -> operation_size
function size_bwlq(z) = match z {
  0b00 => B,
  0b01 => W,
  0b10 => L,
  0b11 => Q,
}

val size_lq : bits(1) -> operation_size
function size_lq(z) = if z == 0b0 then L else Q

val size_bw : bits(1) -> operation_size
function size_bw(z) = if z == 0b0 then B else W
