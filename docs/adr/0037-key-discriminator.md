# 0037. One `KeyDiscriminator` chooses a branch by its key

Status: Accepted
Date: 2026-12-06
Source: Conversation of 2026-12-06 (session b32f3130, messages 453–1199, where this was ADR-2)

## Context

13 files each had their own function doing the same thing: for a YAML mapping, choose the union branch by which key is present; for a value already read, choose by its class. pydantic 2.12 has no discriminator that chooses by the presence of a key. What it offers: a callable `Discriminator(fn)` (as these functions were used), `union_mode="smart"`, and `union_mode="left_to_right"` (already used for `repcc_observes`, D9).

## Decision

A common callable class `KeyDiscriminator` in `bedrock.declaration` takes, for each union, a table from the key that marks a branch to that branch's class, and an optional default branch, and is passed to pydantic's `Discriminator`. A mapping that writes exactly one marking key takes that branch; one that writes several takes none; one that writes none takes the default.

Decided by the user (B).

## Options considered

| Criterion | A. As now | B. A common `KeyDiscriminator` type | C. Smart union |
|---|---|---|---|
| Complexity | One function per file (10–15 lines) | One callable class in `bedrock.declaration`; one key-to-branch table per union | `A \| B` only, without the functions and `Tag` |
| Cost | 0 | 1 added, 13 changed | 13 changed |
| A new branch | Change the function | One line in the table | Add the branch |
| Reading | Each file differs a little and must be read | One place | An error lists every branch's error, so the wrong key is hard to find |

C's premise, that `extra="forbid"` and each branch's required keys let only one branch accept a value, was checked by comparing the branches' keys in all 13 unions, not by running real data.

## Consequences

- Error messages keep naming the chosen branch, as before.
- The later rebuild to the inventory (commit 439120d92) merged many of these unions into single records (0032); `KeyDiscriminator` remains where the inventory writes `A | B` told apart by a key.
