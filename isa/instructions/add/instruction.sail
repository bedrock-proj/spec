union clause instruction = ADD : (operation_size, operand, operand)

function clause instruction_privilege(ADD(_)) = Unprivileged

function clause execute(ADD(size, src, dst)) = {
  let 'b = size_bytes(size);
  let s = locate(src, Read_access, b, 0x00);
  let d = locate(dst, Update_access, b, 0x01);
  write(d, b, read_for_update(d, b) + read(s, b))
}

let sp_operand : operand = Operand_register(Location_sp())

val gpr_operand : bits(4) -> operand
function gpr_operand(r) = Operand_register(Location_gpr(Gpr_index(r)))

// ADD.Q 8, SP
function clause decode_extrashort(0b0001110) = Some(ADD(Q, Operand_value(0x0000000000000008), sp_operand))

// ADD.{L|Q} Rn, Rn
function clause decode_short(0b00001 @ z : bits(1) @ s : bits(4) @ d : bits(4)) =
  Some(ADD(size_lq(z), gpr_operand(s), gpr_operand(d)))

// ADD.Q imm8, SP
function clause decode_short(0b100011 @ i : bits(8)) =
  Some(ADD(Q, Operand_value(sail_zero_extend(i, 64)), sp_operand))

// ADD.Q <imm16s>, SP
function clause decode_medium(0b111011110000000000) = Some(ADD(Q, Operand_value(take_signed(16)), sp_operand))

// ADD.Q <imm32s>, SP
function clause decode_medium(0b111011110000000001) = Some(ADD(Q, Operand_value(take_signed(32)), sp_operand))

// ADD.{B|W|L|Q} Rn, <ea>
function clause decode_medium(0b00001 @ z : bits(2) @ s : bits(4) @ e : bits(7)) = {
  let dst = decode_ea(EA, e, [|FORM_IMM|]);
  Some(ADD(size_bwlq(z), gpr_operand(s), Operand_ea(EA, dst)))
}

// ADD.{B|W|L|Q} <ea>, Rn
function clause decode_medium(0b01001 @ z : bits(2) @ d : bits(4) @ e : bits(7)) = {
  let src = decode_ea(EA, e, [||]);
  Some(ADD(size_bwlq(z), Operand_ea(EA, src), gpr_operand(d)))
}

// ADD.{B|W|L|Q} <imm8s>, <ea>
function clause decode_medium(0b11100 @ z : bits(2) @ 0b0001 @ e : bits(7)) = {
  let dst = decode_ea(EA, e, [|FORM_IMM|]);
  Some(ADD(size_bwlq(z), Operand_value(take_signed(8)), Operand_ea(EA, dst)))
}

// ADD.{W|L|Q} <imm16s>, <ea>
function clause decode_medium(0b11100 @ z : bits(2) @ 0b0010 @ e : bits(7)) = {
  let size = size_bwlq(z);
  require_field(size != B);
  let dst = decode_ea(EA, e, [|FORM_IMM|]);
  Some(ADD(size, Operand_value(take_signed(16)), Operand_ea(EA, dst)))
}

// ADD.{L|Q} <imm32s>, <ea>
function clause decode_medium(0b111001 @ z : bits(1) @ 0b0011 @ e : bits(7)) = {
  let dst = decode_ea(EA, e, [|FORM_IMM|]);
  Some(ADD(size_lq(z), Operand_value(take_signed(32)), Operand_ea(EA, dst)))
}

// ADD.Q <imm64>, <ea>
function clause decode_medium(0b11101000000 @ e : bits(7)) = {
  let dst = decode_ea(EA, e, [|FORM_IMM|]);
  Some(ADD(Q, Operand_value(take_unsigned(64)), Operand_ea(EA, dst)))
}
