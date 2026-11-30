// With PE one, TT selects a format that TRANSLATION_FORMATS reports and the root table fits PABITS.
val validate_PTCR : bits(64) -> unit
function validate_PTCR(value) = {
  let candidate = Mk_PTCR_value(value);
  if candidate[PE] == 0b1
     & not(translation_format_reported(candidate[TT]) & representable(unsigned(candidate[ROOT_PAGE]) * pow2(14)))
  then raise_event(INVALID_CONTROL_VALUE)
}

// The TLB change of the write, as the TLBs section of the Memory Address Translation chapter gives: a changed TT
// invalidates the entries of the old TT; a changed ROOT_PAGE while AE is 0 invalidates the untagged context.
val commit_PTCR : bits(64) -> unit
function commit_PTCR(value) = {
  let candidate = Mk_PTCR_value(value);
  if candidate[TT] != PTCR[TT] then invalidate_format(PTCR[TT])
  else if candidate[ROOT_PAGE] != PTCR[ROOT_PAGE] & ASCR[AE] == 0b0 then invalidate_untagged();
  PTCR = candidate
}
