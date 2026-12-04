// ICAP is read-only. MAX_ID is the highest interrupt identity that the implementation has.
bitfield ICAP_value : bits(64) = {
  MAX_ID : 23 .. 0,
}

val ICAP : unit -> ICAP_value
function ICAP() = [Mk_ICAP_value(sail_zeros(64)) with MAX_ID = get_slice_int(24, interrupt_max_id, 0)]

function clause control_register_access(0x0300) = CR_read_only
