union clause instruction = Jcc : (condition, control_target)

function clause instruction_privilege(Jcc(_)) = Unprivileged

function clause execute(Jcc(cc, target)) =
  if condition_holds(cc, read_flags()) then write_pc(target_address(target))

// The condition field of Jcc. It takes the conditions other than T and F.
val jcc_condition : bits(4) -> condition
function jcc_condition(c) = {
  let cc = condition_bits(c);
  require_field(cc != T & cc != F);
  cc
}

// Jcc imm8s
function clause decode_short(0b11 @ c : bits(4) @ i : bits(8)) =
  Some(Jcc(jcc_condition(c), Target_relative(sail_sign_extend(i, 64))))

// Jcc <imm16s>
function clause decode_medium(0b11101110000010 @ c : bits(4)) =
  Some(Jcc(jcc_condition(c), Target_relative(take_signed(16))))

// Jcc <imm32s>
function clause decode_medium(0b11101110000011 @ c : bits(4)) =
  Some(Jcc(jcc_condition(c), Target_relative(take_signed(32))))

// Jcc.{L|Q} <ea>
function clause decode_long(0b11110110001001 @ z : bits(1) @ c : bits(4) @ e : bits(7)) = {
  let cc = jcc_condition(c);
  let target = decode_ea(EA, e, [|FORM_IMM|]);
  Some(Jcc(cc, Target_operand(size_lq(z), Operand_ea(EA, target))))
}

// Jcc.{L|Q} Rn
function clause decode_long(0b11110110011000001 @ z : bits(1) @ c : bits(4) @ r : bits(4)) =
  Some(Jcc(jcc_condition(c), Target_operand(size_lq(z), gpr_operand(r))))
