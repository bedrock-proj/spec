val INVTLB : unit -> unit
function INVTLB() = {
  invalidate_all()
}
