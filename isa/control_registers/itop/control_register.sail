// The identity that ITOP gives: the lowest identity whose pending and enable bits are both 1 and that passes
// ITHRESH.THRESHOLD, or 0 when no identity is eligible.
val interrupt_lowest : (list(bits(24)), bits(24)) -> bits(24)
function interrupt_lowest(pending, top) = match pending {
  [||] => top,
  identity :: rest => {
    let threshold = unsigned(ITHRESH[THRESHOLD]);
    let eligible = identity_in(identity, interrupt_enabled) & identity != sail_zeros(24)
      & unsigned(identity) <= unsigned(ICAP[MAX_ID]) & (threshold == 0 | unsigned(identity) < threshold);
    let lower = top == sail_zeros(24) | unsigned(identity) < unsigned(top);
    interrupt_lowest(rest, if eligible & lower then identity else top)
  },
}

val interrupt_top : unit -> bits(24)
function interrupt_top() = interrupt_lowest(interrupt_pending, sail_zeros(24))

val writable_ITOP : unit -> bool
function writable_ITOP() = false

val read_ITOP : unit -> bits(64)
function read_ITOP() = sail_zero_extend(interrupt_top(), 64)
