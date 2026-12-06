# 0052. One helper finds repeated items, on `collections.Counter`

Status: Accepted
Date: 2026-12-06
Source: Final review of step 2; conversation of 2026-12-06 (session 10ca558c)

## Context

Four places looked for repeated items, each in its own way: `_distinct` in the list collection (`count`), the instruction form validator (`count`), the EA form validator (index slicing) and the layout validator (`len(set)`).

## Decision

One function, `repeated_items` in `bedrock.declaration.list_collection`, built on `collections.Counter`, returns the repeated items sorted. All four places use it. It is a function, not a base class.

Decided by the user.

## Options considered

| Criterion | A. One helper on `Counter`, used by all four | B. `Counter` written in each of the four | C. Only EA switches to `count` |
|---|---|---|---|
| Files changed | 4 | 4 | 1 |
| Ways of finding repeats left | 1 | 1 (the same line four times) | 3 |
| New imports | 3 places import the helper | 4 places import `Counter` | None |

## Consequences

- The helper takes strings, which is what every caller passes, so that `sorted` accepts them.
- A fifth place, the list file's `_distinct` in `bedrock.declaration.directory_collection` (`count`), was missed at first; it uses the helper too.
