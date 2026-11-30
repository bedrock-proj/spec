// The autoupdate amounts of the base: the scale, which is the interpretation width in bytes, and 1.

val ea_amount_scale : int -> int
function ea_amount_scale(scale) = scale

val ea_amount_one : int -> int
function ea_amount_one(_) = 1

// The value of an immediate form: its payload at the width of its use.
val ea_immediate : forall 'n, 'n >= 0. (implicit('n), effective_address) -> operand('n)
function ea_immediate(width, ea) = Immediate(sail_mask(width, ea.payload))
