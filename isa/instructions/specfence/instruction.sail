val SPECFENCE : unit -> unit
function SPECFENCE() = {
  fence(FENCE_SPECULATION)
}
