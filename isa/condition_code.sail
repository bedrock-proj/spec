enum condition = {T, F, EQ, NE, ULT, UGE, MI, PL, VS, VC, ULE, UGT, LT, GE, LE, GT}

mapping condition_bits : condition <-> bits(4) = {
  T <-> 0b0000,
  F <-> 0b0001,
  EQ <-> 0b0010,
  NE <-> 0b0011,
  ULT <-> 0b0100,
  UGE <-> 0b0101,
  MI <-> 0b0110,
  PL <-> 0b0111,
  VS <-> 0b1000,
  VC <-> 0b1001,
  ULE <-> 0b1010,
  UGT <-> 0b1011,
  LT <-> 0b1100,
  GE <-> 0b1101,
  LE <-> 0b1110,
  GT <-> 0b1111,
}

val condition_holds : (condition, FLAGS_value) -> bool
function condition_holds(cc, f) = {
  let z = f[Z] == 0b1;
  let n = f[N] == 0b1;
  let c = f[C] == 0b1;
  let v = f[V] == 0b1;
  match cc {
    T => true,
    F => false,
    EQ => z,
    NE => not_bool(z),
    ULT => c,
    UGE => not_bool(c),
    MI => n,
    PL => not_bool(n),
    VS => v,
    VC => not_bool(v),
    ULE => c | z,
    UGT => not_bool(c) & not_bool(z),
    LT => n != v,
    GE => n == v,
    LE => z | n != v,
    GT => not_bool(z) & n == v,
  }
}
