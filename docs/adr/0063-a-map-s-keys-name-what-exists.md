# 0063. A map's keys name what exists

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (Rust declaration types, instruction and EA form)

## Context

The inventory writes two kinds of YAML mapping. A map collection's keys are the keys of its items: the mapping defines them. In `flags.write` and `fflags.write` (D10, 0011) the keys are fields of the layout of the register the module's `flags` or FP's `fflags` names (`Z: computed`), and in a table entry's `encoding` (0058) the keys are fields in the table's `fields` (`SIZE_BWLQ: 2`): these keys name things defined elsewhere. Both were read as a map collection, whose keys are strings. `flags.write` is in 34 instructions and `fflags.write` in 88.

## Decision

- A map whose keys name things that exist is `Map<Key, Value>` (`bedrock_declaration::map`), apart from the map collection (`bedrock_declaration::collection::Map`). Its key is the declaration type of what the key names, as for any reference (a reference is a value).
- `flags.write` and `fflags.write` are `Map<LayoutField, Write>`.
- A table entry's `encoding` is `Map<table::field::Field, Integer>`.
- The YAML is unchanged.

Decided by the user: a map keyed by the field ("A ㄱㄱ"). The builder's calls: the table entry `encoding` as the same type, being the same kind of key; the name `Map`, from the inventory's "맵" beside "맵 컬렉션".

## Options considered

| Criterion | A. A map whose key is the field | B. A set of fields for each word (`write: {computed: [Z, N], zero: [C, V]}`) |
|---|---|---|
| YAML | Unchanged | 34 `flags.write` and 88 `fflags.write` |
| New type | A map with value keys | None; `Set<LayoutField>` as in `read` |
| A flag given two words | Kept out by the map's keys | Possible; a separate check is needed |
| Reading | One line for each flag | One group for each word |
| FP | `fp`'s word enum widens `Write` with `accrued` | FP's `Write` gains an `accrued` set |

## Consequences

- Step 2 reads a map's keys as names; step 3 finds them where the place says (the layout of the register the module names, the table's `fields`).
