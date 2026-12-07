# 0075. A set is an item, a range or a list of sets

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (Rust declaration types, shared leaf types)

## Context

Sets are written in several shapes: one item (`indices: 1`, `registers: !ref …/FLAGS`), a list (`allowed: [W, L, Q]`, `depends: [...]`), a range `{start, end}` (`classes: {start: 0, end: 239}`, `allowed: {start: EQ, end: GT}`, in table order, 0025), a list of ranges (VCMPcc's `allowed`), and `{collection: <reference>, range: {start, end}}` or `{collection, list: [...]}`, whose names are looked up in the collection (state records' `registers`; C ABI `preserved`, `volatile` and register classes, which list such sets). The inventory had two types for these, the integer set and the reference set.

## Decision

- `Set<Item>` is one of: `Item(Item)`, `Range(Range<Item>)`, `List(Vec<Set<Item>>)`. A list's elements are sets, so a list holds items, ranges and the collection shape alike. `Range<Item>` is `{start: Item, end: Item?}`; a range without an end runs to the end of its item type (`allowed: {start: 1}`, 0077).
- `collection` is where the names under it are looked up, and only that: once read, `{collection, range}` is a `Range<Item>` and `{collection, list}` a `List`. Any set may use it, whatever its item.
- One set type for every item type: integers, table entries, registers, slots, operands, extensions.

Decided by the user: a set is the item, a list, a range or a set, broadly and not only for the places that use it today ("집합은 Set<T> = T | T[] | Range<T> | Set<T>로 넓게 잡으셈. 당장 쓰는 데가 거기일 뿐임"), and the reading below ("ㅇㅋㅇㅋ"). The builder's calls: `T[]` as a list of sets, since a list of items alone reads the same and lists of ranges exist; `collection` as the lookup base; the branch names.

## Options considered

| Criterion | `collection` is the lookup base | `collection` is a branch of the set |
|---|---|---|
| Types | None new | A branch, and a trait by which an item names its collection's type |
| Reading | The base is passed down as context | No context |
| A range's order | The order of the group of `start` | The collection's order |

## Consequences

- The inventory's integer set and reference set are one type, `Set<T>`.
