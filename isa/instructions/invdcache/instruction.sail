val INVDCACHE : address -> unit
function INVDCACHE(address) = {
  maintain_cache(CACHE_INVALIDATE_DATA, address)
}
