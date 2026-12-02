// The trigger slots of the logical processor, as the Trigger Slots section of the Debug Events and Triggers chapter
// gives.

// The number of trigger slots of the implementation, as the PARAMETERS index of the DEBUG_TRIGGERS leaf of CPUID
// reports it.
register trigger_slot_count : range(4, 65535)

// The words of the slots that software has written, by slot number. A slot that the list does not hold has every word
// 0. The slots belong to the logical processor: event entry and ERET do not change them.
register trigger_slots : list((int, TRIGGER_SLOT)) = [||]

val trigger_slot_in : (int, list((int, TRIGGER_SLOT))) -> TRIGGER_SLOT
function trigger_slot_in(number, slots) = match slots {
  [||] => TRIGGER_SLOT_zero,
  (held, slot) :: rest => if held == number then slot else trigger_slot_in(number, rest),
}

val trigger_slot : int -> TRIGGER_SLOT
function trigger_slot(number) = trigger_slot_in(number, trigger_slots)

val trigger_slots_without : (int, list((int, TRIGGER_SLOT))) -> list((int, TRIGGER_SLOT))
function trigger_slots_without(number, slots) = match slots {
  [||] => [||],
  (held, slot) :: rest =>
    if held == number then trigger_slots_without(number, rest) else (held, slot) :: trigger_slots_without(number, rest),
}

val set_trigger_slot : (int, TRIGGER_SLOT) -> unit
function set_trigger_slot(number, slot) = trigger_slots = (number, slot) :: trigger_slots_without(number, trigger_slots)

val trigger_slot_active : TRIGGER_SLOT -> bool
function trigger_slot_active(slot) = slot.CONFIG[VALID] == 0b1

val trigger_slots_disabled : list((int, TRIGGER_SLOT)) -> list((int, TRIGGER_SLOT))
function trigger_slots_disabled(slots) = match slots {
  [||] => [||],
  (held, slot) :: rest => (held, {slot with CONFIG = [slot.CONFIG with VALID = 0b0]}) :: trigger_slots_disabled(rest),
}

// Warm and cold reset disable every trigger slot.
val disable_trigger_slots : unit -> unit
function disable_trigger_slots() = trigger_slots = trigger_slots_disabled(trigger_slots)

val any_slot_active : list((int, TRIGGER_SLOT)) -> bool
function any_slot_active(slots) = match slots {
  [||] => false,
  (_, slot) :: rest => trigger_slot_active(slot) | any_slot_active(rest),
}

// The activation of a slot, as the description of DTRDATA gives: LOW is less than HIGH, the slot matches at least one
// access kind and at least one domain, and every reserved bit of CONFIG is 0.
val trigger_slot_valid : TRIGGER_SLOT -> bool
function trigger_slot_valid(slot) = {
  let controls = slot.CONFIG;
  unsigned(slot.LOW) < unsigned(slot.HIGH)
  & (controls[MATCH_EXECUTE] == 0b1 | controls[MATCH_READ] == 0b1 | controls[MATCH_WRITE] == 0b1)
  & (controls[MATCH_USER] == 0b1 | controls[MATCH_SUPERVISOR] == 0b1)
  & (controls.bits & TRIGGER_SLOT_CONFIG_reserved) == sail_zeros(64)
}
