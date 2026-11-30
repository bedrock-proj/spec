val SEGLEA : (address, operand(64)) -> unit
function SEGLEA(src, dst) = {
  match segment_pre_translation(src) {
    Some(linear) => {
      write(dst, linear);
      write_flags_SEGLEA(0b0);
      repeat_observe(0x00)
    },
    None() => {
      write_flags_SEGLEA(0b1);
      repeat_observe(0x01)
    },
  }
}

val SEGLEA_REGISTER : (operand(64), operand(64)) -> unit
function SEGLEA_REGISTER(src, dst) = {
  let location : address = struct {segment = ref DS, offset = read(src)};
  match segment_pre_translation(location) {
    Some(linear) => {
      write(dst, linear);
      write_flags_SEGLEA(0b0);
      repeat_observe(0x00)
    },
    None() => {
      write_flags_SEGLEA(0b1);
      repeat_observe(0x01)
    },
  }
}
