// The TLB change of the write, as the TLBs section of the Memory Address Translation chapter gives: a change of AE to 0
// invalidates the untagged context. Another change of ASID or AE selects the entries of the current ASID.
val commit_ASCR : bits(64) -> unit
function commit_ASCR(value) = {
  let candidate = Mk_ASCR_value(value);
  if candidate[AE] == 0b0 & ASCR[AE] == 0b1 then invalidate_untagged();
  ASCR = candidate
}
