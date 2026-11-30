val TCANCEL : unit -> unit
function TCANCEL() = {
  DEADLINE_CONTROL[ARMED] = 0b0
}
