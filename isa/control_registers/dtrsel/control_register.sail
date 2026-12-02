// BANK selects a word of TRIGGER_SLOT, and SLOT is less than the number of trigger slots.
val validate_DTRSEL : bits(64) -> unit
function validate_DTRSEL(value) = {
  let candidate = Mk_DTRSEL_value(value);
  if is_none(TRIGGER_SLOT_word_of_bank(unsigned(candidate[BANK]))) | unsigned(candidate[SLOT]) >= trigger_slot_count
  then raise_event(INVALID_CONTROL_VALUE)
}
