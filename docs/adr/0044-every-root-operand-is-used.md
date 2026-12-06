# 0044. Every root operand is used, recorded in the validation context

Status: Accepted
Date: 2026-12-06
Source: Design "2단계: 같은 파일 안 이름 확인" (working document); conversation of 2026-12-06 (session 10ca558c); commits ac01f7cf8, 83817f627

## Context

The instruction's root `operands` define every operand (D7), and each place that names an operand checks the name against them (0042). The other direction, an operand that no place names, was not a rule anywhere. Of 362 instructions with `operands`, none has an unused operand.

The builder first suggested leaving the rule out, because under 0042 checking it seemed to need either more changes to the context or a second list of the name places. The user objected that the cost came from 0042's approach, not from the rule. The builder agreed and costed it again: recording use in the same context is the means 0042 already accepts.

## Decision

Every operand in the root's `operands` is named by some place. The scope the root's before-validator puts into the validation context holds the operand names and the names used so far; each name place adds its name to the used names, and the root's after-validator rejects the operands that no place names. Without a context the check is skipped, as in 0042.

Decided by the user (가).

## Options considered

| Criterion | 가. Each name place records its name in the context; the root's after-validator compares | 나. The root's after-validator walks the places again |
|---|---|---|
| Lists of the name places | One (the type) | Two (the type and the root's walk) |
| Context change | The same means whose risk 0042 already takes, with one more writer | None |

Leaving the rule out, the builder's first suggestion, was dropped as above.

## Consequences

- A union branch that is tried and not chosen must not record a name as used; 0049 makes each union with a name branch choose one branch.
- Builder's call: an alias `operand` (D11) must be a `kind: table` field in every form, since the alias fixes that operand and cannot apply to a form without it. REPcc's is the only alias today, with one form.
