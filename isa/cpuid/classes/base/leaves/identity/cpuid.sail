// A name of this leaf: at most 64 bytes in up to eight results, eight bytes in each from bits 7 through 0. The bytes
// before the first zero byte are UTF-8 with no code point cut at the end, and every byte after it is zero. The UTF-8
// rules are those of RFC 3629: no overlong form, no surrogate and no code point above U+10FFFF.

val cpuid_name_byte : (list(bits(64)), int) -> bits(8)
function cpuid_name_byte(results, n) = match results {
  [||] => 0x00,
  first :: rest => if n < 8 then slice(first, 8 * n, 8) else cpuid_name_byte(rest, n - 8),
}

val byte_in : (bits(8), bits(8), bits(8)) -> bool
function byte_in(byte, low, high) = unsigned(low) <= unsigned(byte) & unsigned(byte) <= unsigned(high)

val valid_cpuid_name : list(bits(64)) -> bool
function valid_cpuid_name(results) = {
  var valid : bool = true;
  var ended : bool = false;
  var pending : int = 0;
  var low : bits(8) = 0x80;
  var high : bits(8) = 0xBF;
  foreach (n from 0 to 63) {
    let byte = cpuid_name_byte(results, n);
    if ended then {
      if byte != 0x00 then valid = false
    } else if pending > 0 then {
      if not(byte_in(byte, low, high)) then valid = false;
      pending = pending - 1;
      low = 0x80;
      high = 0xBF
    } else if byte == 0x00 then ended = true
    else if byte_in(byte, 0x01, 0x7F) then ()
    else if byte_in(byte, 0xC2, 0xDF) then pending = 1
    else if byte == 0xE0 then { pending = 2; low = 0xA0 }
    else if byte == 0xED then { pending = 2; high = 0x9F }
    else if byte_in(byte, 0xE1, 0xEF) then pending = 2
    else if byte == 0xF0 then { pending = 3; low = 0x90 }
    else if byte == 0xF4 then { pending = 3; high = 0x8F }
    else if byte_in(byte, 0xF1, 0xF3) then pending = 3
    else valid = false
  };
  valid & pending == 0
}
