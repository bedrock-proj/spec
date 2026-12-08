# 0061. A reference may be relative to a base its place names

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (Rust declaration types, instruction and EA form)

## Context

Every one of the 4,197 references in the YAML was a full path starting at `isa`, `elf` or `c`. An instruction form field with `kind: ea` names its EA profile in `profile` and the EA forms it does not take in `excluded`. In all 149 such places (129 in the base, 20 in FP) each excluded form was a form directly under the field's own `profile`: `excluded: [!ref isa/ea/EA/IMM]` beside `profile: !ref isa/ea/EA`. Pass 2 resolves every reference in one generated `References` walk of the declarations (0046, 0088).

## Decision

- A reference whose path starts with `./` is relative. It is resolved under a base, a reference that the place names; every other reference is a full path.
- The base of a place is written on the declaration field of that place, as an attribute naming another field of the same record: `#[yaml(key = "excluded", base = profile)]`. A relative reference in a place without a base is an error.
- A place whose names are always looked up in one declaration names that declaration's path as its base: `#[yaml(key = "returns", base = "c/abi/types")]` (0016).
- Pass 2 resolves the base of a place before the relative references in it.
- The `excluded` of an instruction form field takes its base from the field's `profile`. The 149 places are `excluded: [!ref ./IMM]`.
- The YAML was reopened for this change; no sentence was added.

Decided by the user: the full path is not needed where the item under it is certain ("IMM만으로도 isa/ea/EA/IMM인 걸 알 수 있으니까"), with the `!ref` tag kept ("!ref는 유지해야 됨 근데 전체 경로일 필요는 없음"); `./` to mark a relative reference ("./ ㄱㄱ"); the base given by an attribute on the place ("B: 자리에 속성").

## Options considered

How a relative reference is told from a full path:

| Criterion | By its first part: not `isa`, `elf` or `c` | A leading `./` |
|---|---|---|
| New grammar | None | The `./` prefix |
| Told by shape alone | No: the module roots must be known | Yes |
| What it can misread | An item named `isa`, `elf` or `c`; none exists, and a check could forbid it | It reads like a path relative to the file, while the base is what the place names |

Where resolution gets the base:

| Criterion | A. A stack in the pass 2 visitor | B. An attribute on the place | C. A trait on each record | D. Resolved in step 3 |
|---|---|---|---|---|
| Form | Entering `Field` pushes its `profile`; a relative reference takes the top | `#[yaml(key = "excluded", base = profile)]`; the derive gives the place its base | `impl Base for Field` written by hand | Pass 2 skips relative references; the node is built with them |
| Where the base is written | Pass 2 code | On the field of the place | A separate impl in the declaration crate | Node code |
| Two places of one record with different bases | Cannot tell them apart | Each has its own | Cannot tell them apart | Each has its own |
| Existing tool | None: the generated walk (0088) would carry the stack | The `FromYaml` derive and the generated `References` walk (0088) are extended | None | None |
| 0046 | Unchanged | Unchanged, with the base resolved first | Unchanged | Broken: two places resolve, and a tree past pass 2 can hold an empty target |

## Consequences

- Step 2 reads a relative reference as it reads a full one and checks that its place has a base.
- A table field's `allowed`, `excluded` and an alias `value` stay names of the table's entries (0025, 0033), not `./` references; the user kept them ("그대로 ㄱㄱ"). A name under a base is the base node's child or member, like a relative path (0090).
