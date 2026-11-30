val FCLASS : forall 'n, 'n in {32, 64}. (int('n), operand('n), operand(64)) -> unit
function FCLASS(size, src, dst) = {
  write(dst, sail_zero_extend(fp_class_bitmap(read(src)), 64))
}
