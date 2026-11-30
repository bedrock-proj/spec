val RESTORE : operand(64) -> unit
function RESTORE(record) = {
  let saved = read_BASE_USER(read(record));
  if not(valid_segment(saved.GS0) & valid_segment(saved.GS1) & valid_segment(saved.GS2)
         & valid_segment(saved.GS3) & valid_segment(saved.GS4))
  then raise_event(INVALID_CONTROL_VALUE);
  restore_BASE_USER(saved);
  write_flags_RESTORE(saved.FLAGS.bits)
}
