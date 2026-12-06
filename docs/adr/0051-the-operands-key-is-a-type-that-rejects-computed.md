# 0051. The `operands` key is a type that rejects `computed`

Status: Accepted
Date: 2026-12-06
Source: Final review of step 2; conversation of 2026-12-06 (session 10ca558c)

## Context

`computed` is a reserved word, never an operand name (D9). The instruction root checked it in an after-validator that was defined below `_every_operand_used`. An `operands` that held `computed`, with `repcc_observes: computed`, therefore failed with "operands that no place names: ['computed']" and not with the reserved-word message, and a test hid this by also writing `{computed}` in `syntax`. A check that works only when another validator is defined later is wrong by construction.

## Decision

The `operands` key is a type of its own, `InstructionOperandKey`, whose validator rejects `computed` with "`computed` is a reserved word, not an operand name", the way 0042 makes every name place a type. The root validator no longer checks the word; what is left of it checks the alias tables.

Decided by the user.

## Options considered

| Criterion | A. The `operands` key is a type that rejects `computed` | B. Move the reserved-word validator above `_every_operand_used` | C. Check `computed` first inside `_every_operand_used` |
|---|---|---|---|
| Code changed | One new type; the root check line removed | One block moved | A few lines |
| Relies on validator definition order | No | Yes | No |
| One concern per function | Yes | Yes | No |

## Consequences

- The error location ends in `('operands', 'computed', '[key]')`.
