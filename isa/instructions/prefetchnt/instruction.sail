val PREFETCHNT : address -> unit
function PREFETCHNT(src) = {
  prefetch(PREFETCH_NON_TEMPORAL, src)
}
