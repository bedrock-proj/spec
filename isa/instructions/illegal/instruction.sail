val ILLEGAL : unit -> unit
function ILLEGAL() = {
  raise_event(EXPLICIT_ILLEGAL_INSTRUCTION)
}
