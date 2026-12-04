union clause instruction = FMADD : (operation_size, operand, operand, operand)

function clause instruction_privilege(FMADD(_)) = Unprivileged

function clause execute(FMADD(size, lhs, rhs, dst)) = {
  let 'b = size_bytes(size);
  let l = locate(lhs, Read_access, b, 0x00);
  let r = locate(rhs, Read_access, b, 0x01);
  let d = locate(dst, Read_access, b, 0x02);
  let (addend, dst_causes) = read_fp(d, size);
  let (factor1, lhs_causes) = read_fp(l, size);
  let (factor2, rhs_causes) = read_fp(r, size);
  write_fp(d, size, fp_multiply_add(size, factor1, factor2, addend), dst_causes | lhs_causes | rhs_causes)
}

// FMADD.{S|D} Fn, Fn, Fn
function clause decode_long(0b1111100110 @ z : bits(1) @ 0b101 @ l : bits(4) @ r : bits(4) @ d : bits(4)) = {
  require_feature(available_fp);
  Some(FMADD(size_sd(z), float_operand(l), float_operand(r), float_operand(d)))
}

// FMADD.{S|D} <ea>, Fn, Fn
function clause decode_extralong(0b111111001000000 @ z : bits(1) @ 0b000 @ r : bits(4) @ d : bits(4) @ l : bits(7)) = {
  require_feature(available_fp);
  let lhs = decode_ea(FEA, l, [||]);
  Some(FMADD(size_sd(z), Operand_ea(FEA, lhs), float_operand(r), float_operand(d)))
}

// FMADD.{S|D} Fn, <ea>, Fn
function clause decode_extralong(0b111111001000000 @ z : bits(1) @ 0b100 @ l : bits(4) @ d : bits(4) @ r : bits(7)) = {
  require_feature(available_fp);
  let rhs = decode_ea(FEA, r, [||]);
  Some(FMADD(size_sd(z), float_operand(l), Operand_ea(FEA, rhs), float_operand(d)))
}
