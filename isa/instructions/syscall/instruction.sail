val SYSCALL : unit -> unit
function SYSCALL() = {
  raise_event(SYSTEM_CALL)
}
