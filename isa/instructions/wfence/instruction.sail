val WFENCE : unit -> unit
function WFENCE() = {
  fence(FENCE_WRITE)
}
