# 0071. An extension adds to any collection with a fragment

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (Rust declaration types, module roots)

## Context

Ten places in the YAML add to a base item and name it with `augments` (0034): five extension register group directories (`HIDDEN` in CFI, FP and VECTOR, `STATE` in FP and VECTOR) add registers, three extension event class directories (`EXCEPTION` in CFI, FP and VECTOR) add events, CFI `control_registers/UINFO/register.yaml` adds a field to a layout, and CFI `event/record.yaml` adds a field to the layout of the frame slot `FRAME_CONTROL`. Each kind had a fragment type of its own (`group::fragment`, `event::class::fragment`, `register::fragment`, `record::fragment` with its slot type), each extension module named the fragment type at each place that took one, and a register list that mixed new groups and fragments needed an enum of the two. A place that took a fragment had to say so.

What a fragment adds is always items of a collection: registers, events, and a layout's fields with their bits. A layout's `pattern` is a collection of bit places, `_` being an empty one; a layout fragment writes letters only on empty places and adds fields.

## Decision

- An extension may add to any base item. No place says that it takes a fragment.
- Every collection (directory collection, list collection, map collection, ordered list) holds items that are either new items or fragments. The key `augments` chooses which (0038). A list collection keeps its fragments apart from its items, since a fragment has no `name` to key it.
- A fragment of `T` is `Fragment<T>`: `augments: T` (a reference; its type is the target's) and `T`'s addition, flattened.
- `T`'s addition holds, for each field of `T`, that field's addition, optional. A collection's addition is the collection itself; a bit pattern's addition is a bit pattern whose letters fill empty places; a value's addition is `Nothing`, an enum with no branches, so a fragment that writes a value fails. The macro gives every record its addition (0076); no type is written by hand.
- A module child that is itself an addition with no `augments` of its own is typed as that addition: CFI's `frame` child is `<Record as Augmentable>::Addition`, and each slot item in it is a fragment.
- The kind-specific fragment types are gone: `register::fragment`, `register::group::fragment`, the register group enum, `record::fragment` with `layout_slot_fragment`, and `event::class::fragment`. Each extension module types its children with the base types (`DirectoryCollection<Group>`, `DirectoryCollection<Class>`, `DirectoryCollection<Register>`).

Decided by the user: fragments can be put anywhere, and no place has to say that it takes one ("fragment를 받아야 할 곳을 따로 적어줘야 하면 안 된다. 어디서든 꽂을 수 있다"); a fragment adds to collections only ("컬렉션에 꽂을 수 있는 걸로 좁힐까"); a layout is collections too ("BitLayout은 이미 그 안에 있는 애들이 컬렉션 아님?"). The builder's calls: the trait and type names, a list collection's separate fragment list, and `Nothing` for a value's addition.

## Options considered

| Criterion | A. A fragment type for each kind, named at each place | B. A fragment type for each kind; every collection takes it | C. One generic fragment; every collection takes it; a fragment adds to collections only |
|---|---|---|---|
| A place says it takes a fragment | Yes | No | No |
| Written for a new kind that takes additions | A fragment type, the places, an `Augment` implementation | A fragment type, an `Augment` implementation | Nothing |
| What a fragment may write | What its type has | What its type has | Collections only; a value fails |
| Fragment types | Four, and an enum for mixed lists | Four | None; the derive gives each type its addition |

## Consequences

- The node tree joins a fragment to its base item collection by collection (0048).
- A layout's `pattern` is read as a bit pattern whose empty places a fragment may fill (0073).
- A reference place has its target's type, so its addition also reads; no data writes one.
