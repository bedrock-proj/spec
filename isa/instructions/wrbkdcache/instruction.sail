val WRBKDCACHE : address -> unit
function WRBKDCACHE(address) = {
  maintain_cache(CACHE_WRITE_BACK_DATA, address)
}
