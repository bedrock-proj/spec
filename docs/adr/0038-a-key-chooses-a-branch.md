# 0038. A key chooses a branch

Status: Accepted
Date: 2026-12-06
Source: Conversation of 2026-12-06 (session b32f3130, messages 453–1199, where this was ADR-2)

## Context

13 files each had their own function doing the same thing: for a YAML mapping, choose the union branch by which key is present.

## Decision

Every union told apart by a key follows one rule. The union has a table from the key that marks a branch to that branch, and an optional default branch. A mapping that writes exactly one marking key takes that branch; one that writes several takes none; one that writes none takes the default.

A union told apart by the word of one key instead has a table from each word of that key to its branch; the key is required and is not a field of the branch. An instruction form field is chosen by its `kind` (0062).

Decided by the user.

## Options considered

Not recorded.

## Consequences

- The later rebuild to the inventory (commit 439120d92) merged many of these unions into single records (0051); the rule remains where the inventory writes `A | B` told apart by a key.
