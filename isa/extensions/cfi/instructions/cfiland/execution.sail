// The landing check, as the CFI Landing Checks section of the Instruction Execution chapter gives: while the key is
// nonzero, an indirect control transfer sets LANDING_PENDING, and the next fetched instruction must be one whose
// declaration passes the landing check: CFILAND or BKPT (U-262).

val indirect_transfer_CFILAND : unit -> unit
function indirect_transfer_CFILAND() = if (LKH @ LKL) != sail_zeros(128) then LANDING_PENDING = 0b1

val fetched_CFILAND : instruction -> unit
function fetched_CFILAND(fetched) =
  if LANDING_PENDING == 0b1 then {
    LANDING_PENDING = 0b0;
    if not(landing_allowed(fetched)) then raise_event(INDIRECT_LANDING_VIOLATION)
  }
