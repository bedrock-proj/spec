val CRC32C : forall 'n, 'n in {8, 16, 32, 64}. (int('n), operand('n), operand(32)) -> unit
function CRC32C(size, src, dst) = {
  let data = read(src);
  var crc = read(dst);
  foreach (i from 0 to size - 1) {
    let feedback = [crc[0]] ^ [data[i]];
    crc = shift_right(crc, 1) ^ (if feedback == 0b1 then 0x82F63B78 else zeros())
  };
  write(dst, crc)
}
