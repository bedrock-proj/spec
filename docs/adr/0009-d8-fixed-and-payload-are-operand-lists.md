# 0009. D8: `fixed` and `payload` are lists of items with `operand`

Status: Accepted
Date: 2026-12-06
Source: Inventory D8 and its application notes; conversation of 2026-12-06 (session 6e17efab, messages 1345–1435)

## Context

`fixed` and `payload` were maps keyed by operand. With D7, their keys would all be operand references.

## Decision

`fixed` and `payload` are lists whose items carry `operand`, as the fields' records do (0059). Step 2 reports an error when one operand occurs twice in a form.

Decided by the user.

## Options considered

| Criterion | 1. Map, keys are operand references | 2. List, `operand:` property |
|---|---|---|
| YAML | Shape unchanged; only `bytes` moves into the payload (D4) | 101 `fixed` and 49 `payload` places become lists |
| Pattern | "A map whose keys are references", like a table entry's `encoding`; differs from `fields` | `fields`, `fixed` and `payload` all have one shape |
| An operand twice in a form | The parser prevents it (map keys) | Step 2 must check; the data had none |

Before `size` became an operand (D7), option 1 also mixed definitions (`size`) and references (`dst`) as keys of one map.

## Consequences

- Applied to the YAML on 2026-12-06.
- The duplicate check belongs to step 2 (0041).
