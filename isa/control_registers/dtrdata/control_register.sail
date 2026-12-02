// The word that DTRSEL selects: the word of bank DTRSEL.BANK of slot DTRSEL.SLOT. A write to DTRSEL accepts only a bank
// of a word.
val selected_trigger_word : unit -> TRIGGER_SLOT_WORD
function selected_trigger_word() = match TRIGGER_SLOT_word_of_bank(unsigned(DTRSEL[BANK])) {
  Some(word) => word,
  None() => {
    assert(false, "DTRSEL selects a word of a trigger slot");
    TRIGGER_SLOT_WORD_CONFIG
  },
}

val read_DTRDATA : unit -> bits(64)
function read_DTRDATA() = TRIGGER_SLOT_word_value(trigger_slot(unsigned(DTRSEL[SLOT])), selected_trigger_word())

// A write to a staged slot replaces the word; a write of CONFIG with VALID 1 activates the slot and requires the
// activation conditions. A write to an active slot may only change CONFIG.VALID.
val validate_DTRDATA : bits(64) -> unit
function validate_DTRDATA(value) = {
  let slot = trigger_slot(unsigned(DTRSEL[SLOT]));
  let word = selected_trigger_word();
  let written = TRIGGER_SLOT_with_word(slot, word, value);
  let accepted : bool =
    if trigger_slot_active(slot) then
      word == TRIGGER_SLOT_WORD_CONFIG & [written.CONFIG with VALID = 0b0].bits == [slot.CONFIG with VALID = 0b0].bits
    else not(trigger_slot_active(written)) | trigger_slot_valid(written);
  if not(accepted) then raise_event(INVALID_CONTROL_VALUE)
}

val commit_DTRDATA : bits(64) -> unit
function commit_DTRDATA(value) = {
  let number = unsigned(DTRSEL[SLOT]);
  set_trigger_slot(number, TRIGGER_SLOT_with_word(trigger_slot(number), selected_trigger_word(), value))
}
