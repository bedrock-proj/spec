# 0013. D12: The place that points at a field by its letter keeps the letter

Status: Accepted
Date: 2026-12-06
Source: Inventory D12; conversation of 2026-12-06 (session 828cb3c3, messages 423–429)

## Context

An EA form's `address.*.field` points at a field by its letter (93 places, for example `base: {field: b}`): in all 93 the field with that letter has the `name` of the address key. The other 25 address entries use a fixed `register:` instead.

## Decision

The place keeps the letter. EA `address.*.field` is looked up by letter, the key of the same form's field map (0059).

Decided by the user (option 1).

## Options considered

| Criterion | 1. Keep the letter | 2. Field name | 3. Drop the `field` line |
|---|---|---|---|
| YAML | None | 93 places: `field: b` becomes `field: base` | 93 places: `field: b` removed; `base` uses the field named `base` |
| Schema | "A `letter` of the form's field list" | "A `name` of the form's field list" | "The field named like the address key, else `register:`" |
| Checks | A field has that letter | A field has that name | Exactly one of a field and `register:` |
| Says the same thing twice | Yes (letter and name pair up) | Yes (key and `field` value always equal) | No |
| Freeze | Kept | Reopens EA `address` | Reopens EA `address` |

## Consequences

- This is a same-file check (0041).
