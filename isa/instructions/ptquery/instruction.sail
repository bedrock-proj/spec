val PTQUERY : (bits(64), operand(64), operand(64)) -> unit
function PTQUERY(pt_level, src, dst) = {
  let (entry, valid) = query_page_table_entry(linear_address(src), pt_level);
  write(dst, entry);
  write_flags_PTQUERY(valid)
}
