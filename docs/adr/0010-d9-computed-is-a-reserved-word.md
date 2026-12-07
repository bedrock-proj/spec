# 0010. D9: `computed` in `repcc_observes` is a reserved word

Status: Accepted
Date: 2026-12-06
Source: Inventory D9; conversation of 2026-12-06 (session 6e17efab, messages 1466–1472)

## Context

`repcc_observes` held `dst` 65 times, `src` twice, `quotient` twice and `computed` 15 times (CMP, TEST, BTEST, BCLR, BCHG, the BND instructions and others). `computed` is not an operand: it means the computed value the description defines (`isa/chapters/repeated_scalar_execution.tex`). It has the shape of an operand name, so only the schema can tell it apart. `repcc_observes` is on the instruction's root, outside the forms reopened for D1–D8.

## Decision

`computed` is a reserved word of the schema. The YAML stays as it is; the schema reads `computed` in this place before trying an operand name. An operand named `computed` is an error: the `operands` key rejects the word with "`computed` is a reserved word, not an operand name", at the key's own place, and no other check has to run first to report it.

Decided by the user (option 1).

## Options considered

| Criterion | 1. `computed` is a reserved word | 2. Shape tells them apart in the YAML |
|---|---|---|
| YAML | None | 84 places: operands as `repcc_observes: {operand: dst}` (69), computed as `repcc_observes: computed` (15) |
| Schema | "An operand name or the word `computed`", trying `computed` first | A map is an operand reference, a word is `computed` |
| Consistency with D7 | This place alone points at an operand by a bare name | Points with `operand:`, like form items |
| Remaining restriction | No operand may be named `computed` (none is) | None |
| Freeze | Kept | Reopens the root `repcc_observes` |

## Consequences

- Rejecting an operand named `computed` is a same-file check (0041). The failure is at the `operands` key that holds the word.
