val USYNCCACHE : address -> unit
function USYNCCACHE(address) = {
  user_maintain_cache(CACHE_SYNCHRONIZE, address)
}
