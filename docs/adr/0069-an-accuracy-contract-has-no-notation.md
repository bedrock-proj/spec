# 0069. An accuracy contract has no notation

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (Rust declaration types, FPTRANSA)

## Context

Each of the 19 FPTRANSA accuracy contracts wrote its reference function twice: `reference`, a LaTeX sentence (`'$\cosh(x)$'`), and `notation`, LaTeX math with a `{x}` placeholder (`'\cosh({x})'`; FSINCOSA a list of two). Neither the data nor the prose says what fills `{x}`; `x` is not an operand (the source operand is `src`). In `'10^{{x}}'` the placeholder sits inside a LaTeX group, the ambiguity 0064 kept out of descriptions.

## Decision

- `notation` is removed from the 19 contracts. `reference` names the function.
- The YAML was reopened for these 19 lines; no sentence was added.

Decided by the user ("C: notation 지우기").

## Options considered

| Criterion | A. LaTeX format text | B. `{x}` written as `x` | C. Remove `notation` |
|---|---|---|---|
| YAML | None | 19 lines | 19 lines removed |
| What `{x}` names | To be decided; the data gives nothing | Nothing; `x` is the math variable | Nothing |
| Ambiguity | A rule to tell a placeholder from a LaTeX group | None | None |
| Repeats `reference` | Yes | Yes | No |
| Type | `Format<?>` with LaTeX parts | LaTeX math | None |

## Consequences

- An accuracy contract's results are listed only in `anchors`' `result`.
