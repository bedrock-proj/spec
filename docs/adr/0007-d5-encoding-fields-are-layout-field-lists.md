# 0007. D5: Encoding fields are written as layout field lists

Status: Accepted
Date: 2026-12-06
Source: Inventory D5 and its application notes; conversation of 2026-12-06 (session 6e17efab, messages 782, 987–993)

## Context

A layout is `{pattern, fields}` with `fields` a list of fields that each carry a `letter`, and the user had confirmed that shape. The encoding `fields` of instruction forms and of the 73 EA forms were maps keyed by letter instead.

## Decision

Instruction forms and EA forms write their encoding `fields` as a field list with a `letter` property, like a layout. The map keyed by letter goes. EA forms keep their variants (D1).

Decided by the user.

## Options considered

| Criterion | Instruction forms only | Instruction and EA forms |
|---|---|---|
| YAML | EA forms stay maps | The 73 EA form files are reopened too |
| Shape | The two places differ; the loader turns EA's maps into lists | One shape everywhere |

## Consequences

- Applied to the YAML on 2026-12-06 (72 EA form files changed; the `SP` form, which has no fields, is unchanged).
- In the engine, instruction and EA form fields are records of their own rather than subclasses of the layout field, since their keys and value types differ (0041).
