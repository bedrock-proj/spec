# 0029. Every root operand is used

Status: Accepted
Date: 2026-12-06
Source: Design "2단계: 같은 파일 안 이름 확인" (working document); conversation of 2026-12-06 (session 10ca558c); commit ac01f7cf8

## Context

The instruction's root `operands` define every operand (D7), and each place that names an operand checks the name against them (0041). The other direction, an operand that no place names, was not a rule anywhere. Of 362 instructions with `operands`, none has an unused operand.

The builder first suggested leaving the rule out for the cost of checking it. The user objected that the cost came from the means of checking, not from the rule.

## Decision

Every operand in the root's `operands` is named by some place. Step 2 rejects the operands that no place names.

Decided by the user.

## Options considered

Leaving the rule out, the builder's first suggestion, was dropped as above.

## Consequences

- A union branch that is not chosen must not record a name as used: each union with an operand name branch chooses one branch before reading it.
