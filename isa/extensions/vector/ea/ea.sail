// The autoupdate amounts of the vector profile: VLEN/8 bytes, and the element count of an element of scale bytes.

val ea_amount_vlen_bytes : int -> int
function ea_amount_vlen_bytes(_) = byte_count(vlen())

val ea_amount_element_count : int -> int
function ea_amount_element_count(scale) = vlen() / (8 * scale)
