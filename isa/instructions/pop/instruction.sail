val POP : operand(64) -> unit
function POP(dst) = {
  let record = read_VALUE();
  match dst {
    SEGMENT(_) => require_valid_segment(record.VALUE),
    _ => (),
  };
  release_VALUE();
  write(dst, record.VALUE)
}
