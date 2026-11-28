// A committed write of an F register sets FP_STATE_MODIFIED.
val written_FLOAT : unit -> unit
function written_FLOAT() = FP_STATE_MODIFIED = 0b1
