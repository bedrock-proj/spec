bitfield ASCR_value : bits(64) = {
  ASID : 31 .. 16,
  AE : 0,
}

register ASCR : ASCR_value

function clause control_register_access(0x0001) = CR_read_write
function clause control_register_reserved(0x0001) = 0xFFFFFFFF0000FFFE
function clause control_register_values_valid(0x0001, _) = true
function clause control_register_write(0x0001, value) = stage_write(Write_control_register(0x0001, value))
function clause commit_control_register(0x0001, value) = ASCR = Mk_ASCR_value(value)
