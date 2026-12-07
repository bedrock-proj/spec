# 0026. D25: A table field takes only values in its table

Status: Accepted
Date: 2026-12-06
Source: Inventory D25 and its application notes; conversation of 2026-12-06 (session 7c7c439f, messages 3162–3365)

## Context

The memory order field of 13 atomic instructions had `allowed: {start: 0, end: 4}`. The memory order table has exactly the five values 0 to 4, so this `allowed` equals the whole table; the field has 3 bits, and 5 to 7 are not in the table.

## Decision

A table field takes only values that are in its `table`. This is a schema rule; `allowed` is written only when a field takes a subset. The 13 memory order `allowed: {start: 0, end: 4}` are removed. The condition code `allowed` still lists its subset.

Decided by the user.

## Options considered

| Criterion | Keep | Remove and make it a rule |
|---|---|---|
| Who forbids values outside the table | This key, in each field | The schema, for every table field |
| YAML | 13 places stay | `allowed` removed from 13 places |

## Consequences

- Applied with D24 (0025); the removed places were checked to equal the whole table.
