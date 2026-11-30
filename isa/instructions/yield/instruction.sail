// A hint that the implementation can deprioritize or deschedule the executing logical processor.
$[sail_helper "Instructions"]
val deprioritize : unit -> unit
function deprioritize() = ()

val YIELD : unit -> unit
function YIELD() = {
  deprioritize()
}
