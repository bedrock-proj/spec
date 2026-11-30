val ERET : unit -> unit
function ERET() = {
  let saved = event_return();
  write_flags_ERET(saved[Z], saved[N], saved[C], saved[V])
}
