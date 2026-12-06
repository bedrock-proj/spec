# 0049. A union with an operand name chooses its branch by the value's shape

Status: Accepted
Date: 2026-12-06
Source: Design "2단계: 같은 파일 안 이름 확인" (working document); conversation of 2026-12-06 (session 10ca558c); commit 571275ecd

## Context

Three places hold an operand name (0042) as one branch of a union: form field `width` (a reference or a name), `repcc_observes` (the word `computed` or a name) and `flags.read` (a list of flag names or a condition naming an operand). The implementation found that a wrong name inside such a union gave one error per branch, with pydantic's long internal branch labels in the location.

## Decision

Each of the three unions has a callable `Discriminator` that chooses one branch by the shape of the value, and a `Tag` on each branch. A wrong name gives one error, at the place followed by a short tag (`('forms', 1, 'fields', 1, 'width', 'name')`), and the name branch stays `InstructionOperandName`.

Decided by the user (C).

## Options considered

| Criterion | A. Keep the plain union | B. One AfterValidator on the whole union | C. A discriminator |
|---|---|---|---|
| Number of errors | One per branch | One | One |
| Error location | The place, followed by long internal branch labels | The place exactly | The place, followed by the tag |
| 0042's "the place is the type" | Kept | Broken: the name branch becomes plain `str` | Kept: the name branch stays `InstructionOperandName` |
| Extra code | None | One validator per union | One function per union and a `Tag` per branch |

## Consequences

- A branch that is not chosen is not tried, so it cannot add a name to the used names (0044).
- Amended by 0053: `width` chooses its branch by the `!ref` tag, and its name branch adds the name grammar before the operand check; "by the shape of the value" no longer holds for `width`.
