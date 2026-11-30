// The protected continuations: the check of the CFI key and the PA, as the LINK_KEY description gives.

enum pa_domain = {PA_NEAR, PA_LONG}

$[sail_helper "Pointer Authentication"]
val require_cfi_key : unit -> unit
function require_cfi_key() = if (LKH @ LKL) == zeros() then raise_event(INVALID_CONTROL_TRANSITION)

// The model stands in for the implementation's construction with a fold of its inputs, so that a scenario sees the
// binding: a change of any input changes the PA.
$[sail_helper "Pointer Authentication"]
val pointer_authentication : (pa_domain, bits(64), bits(64), bits(64)) -> bits(63)
function pointer_authentication(domain, pc, cs, sp) = {
  let domain_bits : bits(64) = if domain == PA_LONG then 0x5555555555555555 else zeros();
  let mixed = xor_vec(xor_vec(xor_vec(LKH, LKL), xor_vec(pc, cs)), xor_vec(xor_vec(SS.bits, sp), domain_bits));
  let pa = mixed[62 .. 0];
  if pa == zeros() then zero_extend(0b1) else pa
}
