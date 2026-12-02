// The monitor of WAIT and WAKE: WAIT arms it with the resolved physical start address of its memory operand, and
// WAKE matches that address.

register wait_monitor : option(bits(64)) = None()

// The physical address of the first byte of an access whose translations list the last byte first.
val start_physical : list(translation) -> bits(64)
function start_physical(translations) = match translations {
  [||] => {
    assert(false, "an access has at least one byte");
    sail_zeros(64)
  },
  [|only|] => only.physical,
  _ :: rest => start_physical(rest),
}

$[sail_helper "Wait"]
val monitored_read : forall 'n, 'n in {8, 16, 32, 64}. (implicit('n), address) -> (bits('n), bits(64))
function monitored_read(width, location) = {
  let bytes = width / 8;
  assert(8 * bytes == width);
  let translations = translate_access(location, bytes, ACCESS_LOAD, user_domain());
  (physical_read(bytes, translations), start_physical(translations))
}

$[sail_helper "Wait"]
val arm_monitor : bits(64) -> unit
function arm_monitor(physical) = wait_monitor = Some(physical)

// WAKE resolves the physical start address of its operand as a load would, without an access to the memory, and wakes
// the waiter whose armed monitor has that address: the monitor of the logical processor is disarmed.
$[sail_helper "Wait"]
val wake_monitor : address -> unit
function wake_monitor(location) = {
  let physical = start_physical(translate_without_access(location, 1, ACCESS_LOAD, user_domain()));
  if wait_monitor == Some(physical) then wait_monitor = None()
}
