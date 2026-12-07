# 0070. An anchor's results are keyed by operand

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (Rust declaration types, FPTRANSA)

## Context

An FPTRANSA accuracy contract's `anchors` give, for a source value, the result of each result operand. 18 instructions have one result operand, `dst`, and wrote `result: '+1'` (57 places); FSINCOSA has two, `sin` and `cos`, and wrote a list in their order, `result: ['+0', '+1']` (2 places). Which value belonged to which operand was told only by the order.

## Decision

- An anchor's `result` is a map from a result operand to its value: `result: {dst: '+1'}`, `result: {sin: '+0', cos: '+1'}`. Its type is `Map<Operand, LatexMath>` (0063); a key is looked up in the instruction's root `operands`.
- The YAML was reopened for these 59 values; no sentence was added.

Decided by the user ("C: 결과 operand 맵").

## Options considered

| Criterion | A. A shared type taking one value or a list | B. Always a list | C. A map keyed by result operand |
|---|---|---|---|
| YAML | None | 57 places | 59 places |
| Which result a value is | By order, with a rule tying it to the operands | By order | Said by the key |
| Type | A new shared type, unnamed | `Vec<LatexMath>` | `Map<Operand, LatexMath>` |
| Precedent | `Set<T>` takes one or a list, without order | None | `flags.write`, `Map<LayoutField, Write>` |
