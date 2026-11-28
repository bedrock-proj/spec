// The LANDING_PENDING state of the interrupted context: event entry saves it and then clears it, and ERET restores
// it, as the CFI Landing Checks section of the Instruction Execution chapter gives.

val frame_control_CFI : bits(64) -> bits(64)
function frame_control_CFI(value) = [Mk_FRAME_FRAME_CONTROL(value) with SAVED_LANDING_PENDING = LANDING_PENDING].bits

val user_info_CFI : bits(64) -> bits(64)
function user_info_CFI(value) = [Mk_UINFO_value(value) with SAVED_LANDING_PENDING = LANDING_PENDING].bits

val enter_CFI : unit -> unit
function enter_CFI() = LANDING_PENDING = 0b0

val stacked_return_CFI : bits(64) -> unit
function stacked_return_CFI(value) = LANDING_PENDING = Mk_FRAME_FRAME_CONTROL(value)[SAVED_LANDING_PENDING]

val bank_return_CFI : bits(64) -> unit
function bank_return_CFI(value) = LANDING_PENDING = Mk_UINFO_value(value)[SAVED_LANDING_PENDING]
