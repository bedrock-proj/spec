// The segment register value and segment pre-translation.

bitfield segment_value : bits(64) = {
  BASE_PAGE : 63 .. 14,
  E : 13 .. 8,
  M : 7 .. 1,
  B : 0,
}

enum segment_mode = {Segment_disabled, Segment_downward, Segment_translated, Segment_upward}

struct segment_window = {
  mode : segment_mode,
  base : int,
  span : int,
}

// The mode, base and span of a segment value, or None for a reserved value.
val segment_window : bits(64) -> option(segment_window)
function segment_window(v) = {
  let s = Mk_segment_value(v);
  let e = unsigned(s[E]);
  let m = unsigned(s[M]);
  let base = unsigned(s[BASE_PAGE]) * 16384;
  if e == 0 & m == 0 then Some(struct {mode = Segment_disabled, base, span = 0})
  else if e <= 5 then {
    if s[B] == 0b1 & m != 0 then Some(struct {mode = Segment_downward, base, span = m * pow2(e) * 16384})
    else if s[B] == 0b1 & e == 5 & m == 0 then Some(struct {mode = Segment_downward, base, span = base})
    else None()
  } else Some(struct {
    mode = if s[B] == 0b0 then Segment_translated else Segment_upward,
    base,
    span = (m + 1) * pow2(e - 6),
  })
}

val segment_value_is_valid : bits(64) -> bool
function segment_value_is_valid(v) = is_some(segment_window(v))

val offset_in_window : (segment_window, int) -> bool
function offset_in_window(w, o) = match w.mode {
  Segment_disabled => false,
  Segment_downward => fmod_int(w.base - 1 - o, pow2(64)) < w.span,
  Segment_translated => o < w.span,
  Segment_upward => fmod_int(o - w.base, pow2(64)) < w.span,
}

// The linear address of an access of n bytes at the effective address, or None when an offset that the access
// covers fails the check of the mode.
val segment_linear : (bits(64), bits(64), int) -> option(bits(64))
function segment_linear(value, ea, n) = match segment_window(value) {
  None() => model_error("a segment register holds a reserved segment value"),
  Some(w) => {
    var covered : bool = true;
    foreach (k from 0 to n - 1) {
      if not_bool(offset_in_window(w, fmod_int(unsigned(ea) + k, pow2(64)))) then covered = false
    };
    if not_bool(covered) then None()
    else if w.mode == Segment_translated then Some(wrap64(w.base + unsigned(ea)))
    else Some(ea)
  },
}
