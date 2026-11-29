val validate_ECR : bits(64) -> unit
function validate_ECR(value) =
  if ECR[V] == 0b0 & Mk_ECR_value(value)[V] == 0b1
     & not(valid_entry_address(EPC) & valid_segment(ECS) & valid_segment(EDS) & valid_segment(EXS)
           & valid_segment(SSS) & valid_segment(ISS) & valid_segment(FSS) & valid_segment(DSS))
  then raise_event(INVALID_CONTROL_VALUE)
