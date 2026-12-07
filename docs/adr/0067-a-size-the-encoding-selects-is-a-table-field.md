# 0067. A size the encoding selects is a table field

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (Rust declaration types, VECTOR)

## Context

An instruction form encodes its size with a table field (`kind: table`, `table: !ref isa/size#SIZE_BWLQ`, `SIZE_LQ` or `SIZE_BW`, 393 places), or fixes it with a `fixed` item (`size: !ref isa/size#Q`). In 11 groups of forms of 8 instructions, the forms of a group were the same except for one `fixed` size each and the bits that selected it, and those bits were the bits of a size table: VGATHER and VSCATTER `[index]` (L, Q: `SIZE_LQ`); EXTSL, EXTZL, EXTSQ and MOV (B, W: `SIZE_BW`); EXTZQ twice and EXTSQ twice (B, W, L: `SIZE_BWLQ`); REVBYTE's short form (W, L, Q: `SIZE_BWLQ`). One meaning was written in two ways. In two more groups the bits are consecutive opcode values, not a size table's bits: EXTSQ with two EA operands (B `0110`, W `0111`, L `1000`) and REVBYTE's medium form (W `011`, L `100`, Q `101`).

## Decision

- Forms that differ only in a size and in bits that are a size table's encoding of it are one form with a table field: `operand: size`, `kind: table`, the table, and `allowed` when the forms covered only some of its sizes. The field takes the first free letter of `z`, `y`, `x`.
- A size whose bits are not a size table's stays fixed in a form of its own (EXTSQ with two EA operands, REVBYTE's medium form).
- The 11 groups are merged: 27 forms become 11.

Decided by the user: merge all of them ("전부 합치기").

## Options considered

| Criterion | Merge | Keep |
|---|---|---|
| YAML | 11 groups of forms become one form each | None |
| Ways to write one meaning | One, a table field, as in 393 places | Two |
| Forms in the reference and the assembler | Fewer; the size is chosen by the table | One for each size |
| New types or rules | None (`allowed` exists) | None |

## Consequences

- The merged forms encode exactly what the old ones did; each expands back to them (checked for the 8 instructions).
