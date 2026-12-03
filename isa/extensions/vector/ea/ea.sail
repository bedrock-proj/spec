// The autoupdate amounts of the vector profile: VLEN/8 bytes, and the element count of an element of scale bytes.

val ea_amount_vlen_bytes : int -> int
function ea_amount_vlen_bytes(_) = byte_count(vlen())

val ea_amount_element_count : int -> int
function ea_amount_element_count(scale) = vlen() / (8 * scale)

// VEA Profile section of the Effective Addresses chapter: VEA uses the forms of EA, so a compact value that VEA takes
// has the layout that it has in EA.
$[property ":query (~E assertion & A return & ~E match_failure & ~E overflow) | ~A assumption"]
private val prop_vea_uses_ea_forms : bits(7) -> bool
function prop_vea_uses_ea_forms(compact) =
  try {
    let (descriptor, size) = VEA_layout(compact);
    try {
      let (ea_descriptor, ea_size) = EA_layout(compact);
      descriptor == ea_descriptor & size == ea_size
    } catch {
      _ => false
    }
  } catch {
    _ => true
  }
