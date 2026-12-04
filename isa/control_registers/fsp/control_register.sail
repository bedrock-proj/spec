register FSP : bits(64)

function clause control_register_access(0x0221) = CR_read_write
function clause control_register_reserved(0x0221) = 0x0000000000000000
function clause control_register_values_valid(0x0221, _) = true
function clause control_register_write(0x0221, value) = write_stack_top_control_register(0x0221, value)
function clause commit_control_register(0x0221, value) = FSP = value
