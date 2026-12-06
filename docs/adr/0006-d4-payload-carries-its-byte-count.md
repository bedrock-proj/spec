# 0006. D4: A payload item carries its byte count

Status: Accepted
Date: 2026-12-06
Source: Inventory D4 and its application notes; conversation of 2026-12-06 (session 6e17efab, messages 956–962)

## Context

With variants gone from instruction forms (D1), `bytes: {src: 2}` had no place left.

## Decision

The byte count goes inside the payload item: `payload: [{operand: src, kind: immediate, bytes: 2, ...}]`.

Decided by the user.

## Options considered

| Criterion | Inside the payload item | A map on the form (`bytes: {src: 2}`) |
|---|---|---|
| Shape | A property of the item | Keeps today's shape |
| Names | The keys of `bytes` no longer point at payload items by name | The keys point at the form's payload items |

## Consequences

- Applied to the YAML on 2026-12-06 with D1 and D5–D8.
- `bytes` is a required key of a payload item (the engine reads it so).
