// The monitor of WAIT and WAKE: WAIT arms it with the resolved physical start address of its memory operand, and
// WAKE matches that address.

register wait_monitor : option(bits(64)) = None()

$[sail_helper "Wait"]
val monitored_read : forall 'n, 'n in {8, 16, 32, 64}. (implicit('n), address, MEMORY_ORDER) -> (bits('n), bits(64))
function monitored_read(width, location, _) = {
  let bytes = byte_count(width);
  let translations = translate_access(location, bytes, ACCESS_LOAD, user_domain());
  (physical_read(bytes, translations), start_physical(translations))
}

// The monitored read of a supervisor instruction that waits on user memory: the read is in the user domain.
$[sail_helper "Wait"]
val user_monitored_read : forall 'n, 'n in {8, 16, 32, 64}. (implicit('n), address, MEMORY_ORDER) -> (bits('n), bits(64))
function user_monitored_read(width, location, _) = {
  let bytes = byte_count(width);
  let translations = translate_access(location, bytes, ACCESS_LOAD, true);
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

// The wake of a supervisor instruction that wakes a waiter on user memory: the address resolves in the user domain.
$[sail_helper "Wait"]
val user_wake_monitor : address -> unit
function user_wake_monitor(location) = {
  let physical = start_physical(translate_without_access(location, 1, ACCESS_LOAD, true));
  if wait_monitor == Some(physical) then wait_monitor = None()
}
