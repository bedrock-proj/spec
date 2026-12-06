# 0020. D18: One sentence describes every `size` operand

Status: Accepted
Date: 2026-12-06
Source: Inventory D18 and its application notes; conversation of 2026-12-06 (session 828cb3c3, messages 852–942)

## Context

D7 (0009) adds a `size` operand to the `operands` of 282 instructions, and each needs a description. The text calls the value "operation size" (`isa/chapters/instruction_reference.tex`), FP instructions included. The modifier operand `order` uses one sentence in all 13 places ('The memory order of the operation.'). Operand descriptions are noun phrases beginning with "The" and ending with a period.

## Decision

Every added `size` operand has the same sentence, `'The operation size.'`, in the way `order` shares one. It is the one new sentence the decisions make.

Decided by the user. The user first picked a sentence per instruction; that was withdrawn because it would generate 282 new sentences, and the principle of not generating natural-language sentences was recorded. The user then chose one shared sentence.

## Options considered

First question:

| Criterion | 1. One sentence everywhere | 2. A sentence per instruction |
|---|---|---|
| Text | `size: 'The operation size.'` | For example 'The size of the addends and the sum.' (ADD) |
| Amount to write | One sentence in 282 places | 282 sentences |
| Precedent | Like `order` | Like other operand descriptions, fitted to the instruction |
| Agrees with the text's term | "operation size" as is | Paraphrased per instruction |
| Changing it later | Replace 282 places at once | One by one |

Second question, after option 2 was withdrawn:

| Criterion | 1. `size:` with no description | 2. One sentence for every instruction | 3. Not in `operands` |
|---|---|---|---|
| New sentences | 0 | 1 | 0 |
| YAML | A bare `size:` line in 282 instructions | `size: 'The operation size.'` in 282 places | None |
| Schema | A description may be absent | Always a description | The loader makes a `size` operand when a `kind: size` item exists |
| Relation to D7 | Kept | Kept | Broken: `size` alone comes from outside `operands` |
| Loaded `size` operand | No description | A description | No description |

## Consequences

- Applied to the YAML on 2026-12-06 (282 instructions).
