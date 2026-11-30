val BKPT : unit -> unit
function BKPT() = {
  raise_event(EXPLICIT_BREAKPOINT)
}
