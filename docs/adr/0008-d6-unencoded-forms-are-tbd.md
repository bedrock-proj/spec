# 0008. D6: A form whose encoding is not decided is `tbd: true`

Status: Accepted
Date: 2026-12-06
Source: Inventory D6 and its application notes; conversation of 2026-12-06 (session 6e17efab, messages 1186–1192)

## Context

37 instruction forms, all in 13 instructions of the VECTOR and VECTORFP extensions, wrote `encoding: tbd`. `tbd` looks like a bit string of the letters t, b and d, so the schema would have to treat it as a reserved word (the same problem as `computed`, D9). Layout fields already wrote the same meaning as `tbd: true` (three fields in cpuid DESCRIPTORS). The field letters of these forms (z, p, v, w, e) have no pattern to sit in.

## Decision

A form whose encoding is not decided has no `encoding` and has `tbd: true`, the same shape as a layout field's `tbd: true`. `encoding` takes only a bit string. For a `tbd: true` form the loader does not check that the field letters are in the pattern; the letters stay for when the encoding is decided.

Decided by the user.

## Options considered

| Criterion | `tbd: true` on the form, no `encoding` | Keep `encoding: tbd` |
|---|---|---|
| YAML | 37 places change | None |
| Schema | `encoding` is only a bit string; it may be absent only when `tbd: true` | `encoding` is a bit string or the reserved word `tbd`, which must be told apart before the pattern |
| Shape of "TBD" | Same as a layout field's `tbd: true` | Form and field write it differently |

## Consequences

- Applied to the YAML on 2026-12-06.
- The engine checks that a form has `encoding` exactly when it is not `tbd`.
