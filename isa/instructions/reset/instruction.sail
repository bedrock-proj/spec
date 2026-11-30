val RESET : unit -> unit
function RESET() = {
  fence(FENCE_ALL);
  warm_reset();
  write_flags_RESET()
}
