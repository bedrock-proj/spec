val SAVE : operand(64) -> unit
function SAVE(record) = {
  save_BASE_USER(read(record))
}
