# 0031. Names in a list collection do not repeat

Status: Accepted
Date: 2026-12-06
Source: Design "2단계: 같은 파일 안 이름 확인" (working document); conversation of 2026-12-06 (session 10ca558c); commit 20d9d198c

## Context

The inventory writes many places as a list collection: a list whose items each have a `name`. No step 2 rule said that the names in one list differ; two items of one name would leave a reference unable to tell which it means. A map collection needs no rule, since the YAML reader already rejects a repeated key. Of 171 lists whose items all have `name` (counting the list collection places and layout and EA form `fields` and record `slots`), none repeats a name.

## Decision

The items of one list collection have different names; step 2 rejects a repeated name at the list. Every place the inventory writes as a list collection has this rule.

Decided by the user, on the builder's recommendation ("ㄱㄱ").

## Options considered

Only adding the rule or leaving it out was considered.

| Criterion | Add | Leave out |
|---|---|---|
| Two items of one name | Rejected at the list | Pass; a reference cannot tell which |
| Cost | One shared check on every list collection place, the same check a list file's names get | None |

## Consequences

- The current YAML passes.
