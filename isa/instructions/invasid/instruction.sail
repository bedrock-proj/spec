val INVASID : bits(64) -> unit
function INVASID(asid) = {
  invalidate_asid(asid[15 .. 0])
}
