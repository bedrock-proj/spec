val FLSHDCACHE : address -> unit
function FLSHDCACHE(address) = {
  maintain_cache(CACHE_FLUSH_DATA, address)
}
