val FRESTORE : operand(64) -> unit
function FRESTORE(record) = {
  let saved = read_FP_USER(read(record));
  restore_FP_USER(saved);
  FP_STATE_MODIFIED = if saved.PRESENCE_F == 0x0000 & saved.PRESENCE_FFLAGS == 0b0 & saved.PRESENCE_FSTATUS == 0b0
                      then 0b0 else 0b1
}
