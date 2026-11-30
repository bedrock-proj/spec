// A hint that lets the implementation delay later execution for a finite time, which can be 0.
$[sail_helper "Instructions"]
val relax : unit -> unit
function relax() = ()

val RELAX : unit -> unit
function RELAX() = {
  relax()
}
