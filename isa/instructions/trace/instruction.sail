// The trace marker: while the implementation trace stream is enabled, the implementation appends the marker and the
// address of the instruction to the stream. The stream is not architectural state.
$[sail_helper "Instructions"]
val trace_marker : (bits(16), bits(64)) -> unit
function trace_marker(_, _) = ()

val TRACE : bits(64) -> unit
function TRACE(marker) = {
  trace_marker(marker[15 .. 0], PC)
}
