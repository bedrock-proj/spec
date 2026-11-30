val PREFETCH : address -> unit
function PREFETCH(src) = {
  prefetch(PREFETCH_TEMPORAL, src)
}
