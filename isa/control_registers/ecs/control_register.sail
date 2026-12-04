register ECS : bits(64)

function clause control_register_access(0x0111) = CR_read_write
function clause control_register_reserved(0x0111) = 0x0000000000000000
function clause control_register_values_valid(0x0111, _) = true
function clause control_register_write(0x0111, value) = write_segment_control_register(0x0111, value)
function clause commit_control_register(0x0111, value) = ECS = value
