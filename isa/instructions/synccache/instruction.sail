val SYNCCACHE : address -> unit
function SYNCCACHE(address) = {
  maintain_cache(CACHE_SYNCHRONIZE, address)
}
