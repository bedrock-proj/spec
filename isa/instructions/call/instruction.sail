union clause instruction = CALL : control_target

function clause instruction_privilege(CALL(_)) = Unprivileged

function clause execute(CALL(target)) = {
  if LPA[A] == 0b1 then raise(INVALID_CONTROL_TRANSITION);
  let address = target_address(target);
  write_near_return(following_pc());
  write_pc(address)
}

// CALL <imm16s>
function clause decode_medium(0b111011110000000010) = Some(CALL(Target_relative(take_signed(16))))

// CALL <imm32s>
function clause decode_medium(0b111011110000000011) = Some(CALL(Target_relative(take_signed(32))))

// CALL <ea>
function clause decode_medium(0b11101000010 @ e : bits(7)) = {
  let target = decode_ea(EA, e, [|FORM_IMM|]);
  Some(CALL(Target_operand(Q, Operand_ea(EA, target))))
}

// CALL Rn
function clause decode_medium(0b11101101000010 @ r : bits(4)) = Some(CALL(Target_operand(Q, gpr_operand(r))))
