val RFENCE : unit -> unit
function RFENCE() = {
  fence(FENCE_READ)
}
