// The value of a floating-point immediate: its payload converted to the operation format when the two formats differ,
// as the FEA Profile section gives. The causes of the conversion wait in fp_operand_causes for the operation.
val ea_float_immediate : forall 'n, 'n >= 0. (implicit('n), effective_address) -> operand('n)
function ea_float_immediate(width, ea) = {
  assert(width == 32 | width == 64, "a floating-point immediate is a source of an S or D operation");
  let converted : fp_rounded('n) =
    if ea.payload_bits == width then struct {value = ea.payload[width - 1 .. 0], causes = no_causes}
    else if ea.payload_bits == 32 then fp_convert(width, ea.payload[31 .. 0])
    else fp_convert(width, ea.payload[63 .. 0]);
  fp_operand_causes = fp_join(fp_operand_causes, converted.causes);
  Immediate(converted.value)
}

// The causes of a conversion of an instruction that an event stops before its operation do not stay for a later one.
val ea_discard_FEA : unit -> unit
function ea_discard_FEA() = fp_discard_operand_causes()
