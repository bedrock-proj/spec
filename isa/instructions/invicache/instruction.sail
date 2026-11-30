val INVICACHE : address -> unit
function INVICACHE(address) = {
  maintain_cache(CACHE_INVALIDATE_INSTRUCTION, address)
}
