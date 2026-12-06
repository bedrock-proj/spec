# 0014. D12: Places that point at a field by its letter keep the letter

Status: Accepted
Date: 2026-12-06
Source: Inventory D12; conversation of 2026-12-06 (session 828cb3c3, messages 423–429)

## Context

Two places point at a field by its letter. An EA form's `address.*.field` (93 places, for example `base: {field: b}`): in all 93 the field with that letter has the `name` of the address key. The other 25 address entries use a fixed `register:` instead. opcode_space's `classed.length.field: L` points into `header: "11LLLL"`, a pattern with no field list, so only a letter can point there.

## Decision

These places keep the letter. EA `address.*.field` is looked up by `letter` in the same form's field list; opcode_space's `classed.length.field` is a letter of the `header` pattern.

Decided by the user (option 1).

## Options considered

| Criterion | 1. Keep the letter | 2. Field name | 3. Drop the `field` line |
|---|---|---|---|
| YAML | None | 93 places: `field: b` becomes `field: base` | 93 places: `field: b` removed; `base` uses the field named `base` |
| Schema | "A `letter` of the form's field list" | "A `name` of the form's field list" | "The field named like the address key, else `register:`" |
| Loader checks | A field has that letter | A field has that name | Exactly one of a field and `register:` |
| opcode_space `L` | Same rule (letter) | Left alone as a letter; aligning it needs a field list on the header | As 2 |
| Says the same thing twice | Yes (letter and name pair up) | Yes (key and `field` value always equal) | No |
| Freeze | Kept | Reopens EA `address` | Reopens EA `address` |

## Consequences

- page_table's `selector.field` is read as a letter too (D14, 0016).
- These are same-file checks (0042).
