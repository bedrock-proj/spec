union clause instruction = FADD : (operation_size, operand, operand)

function clause instruction_privilege(FADD(_)) = Unprivileged

function clause execute(FADD(size, src, dst)) = {
  let 'b = size_bytes(size);
  let s = locate(src, Read_access, b, 0x00);
  let d = locate(dst, Read_access, b, 0x01);
  let (augend, dst_causes) = read_fp(d, size);
  let (addend, src_causes) = read_fp(s, size);
  write_fp(d, size, fp_add(size, augend, addend), dst_causes | src_causes)
}

// FADD.{S|D} Fn, Fn
function clause decode_medium(0b101000 @ z : bits(1) @ 0b010 @ s : bits(4) @ d : bits(4)) = {
  require_feature(available_fp);
  Some(FADD(size_sd(z), float_operand(s), float_operand(d)))
}

// FADD.{S|D} <ea>, Fn
function clause decode_long(0b1111100100 @ z : bits(1) @ 0b0010 @ d : bits(4) @ e : bits(7)) = {
  require_feature(available_fp);
  let src = decode_ea(FEA, e, [||]);
  Some(FADD(size_sd(z), Operand_ea(FEA, src), float_operand(d)))
}
