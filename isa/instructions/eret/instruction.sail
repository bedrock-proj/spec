val ERET : unit -> unit
function ERET() = {
  write_flags_ERET(event_return())
}
