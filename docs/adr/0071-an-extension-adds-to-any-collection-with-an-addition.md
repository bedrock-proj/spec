# 0071. An extension adds to any collection with an addition

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (Rust declaration types, module roots); conversation of 2026-12-08 (session 7d0d527c, step 3 task 9)

## Context

Extensions add to base items in ten places: five register group directories (`HIDDEN` in CFI, FP and VECTOR, `STATE` in FP and VECTOR) add registers, three event class directories (`EXCEPTION` in CFI, FP and VECTOR) add events, CFI `control_registers/UINFO/register.yaml` adds a field to a layout, and CFI `event/record.yaml` adds a field to the layout of the frame slot `FRAME_CONTROL`. Each kind had a fragment type of its own (`group::fragment`, `event::class::fragment`, `register::fragment`, `record::fragment` with its slot type), each extension module named the fragment type at each place that took one, and a register list that mixed new groups and fragments needed an enum of the two. A place that took a fragment had to say so.

What an addition adds is always items of a collection: registers, events, and a layout's fields with their bits. A layout's `pattern` is a collection of bit places, `_` being an empty one; a layout addition writes letters only on empty places and adds fields.

## Decision

- An extension may add to any base item. No place says that it takes an addition.
- Every collection (directory collection, list collection, map collection, ordered list) holds items, each read as its type or as its type's addition. An item that writes every key its type requires is read as the type; any other is read as the addition (0092). An addition is joined to the declaration at its own path (0048, 0092).
- `T`'s addition holds, for each field of `T`, that field's addition, optional. A collection's addition is the collection itself; a bit pattern's addition is a bit pattern whose letters fill empty places; a value's addition is `Nothing`, an enum with no branches, so an addition that writes a value fails. An item's `name` stays in its addition, required: it is the key the item joins by, so a list item addition is keyed by its `name` as an item is. The macro gives every record its addition (0076); no type is written by hand.
- A module child that is only an addition is typed as that addition: CFI's `frame` child is `<Record as Augmentable>::Addition`.
- The kind-specific fragment types are gone: `register::fragment`, `register::group::fragment`, the register group enum, `record::fragment` with `layout_slot_fragment`, and `event::class::fragment`. Each extension module types its children with the base types (`DirectoryCollection<Group>`, `DirectoryCollection<Class>`, `DirectoryCollection<Register>`).

Decided by the user: additions can be put anywhere, and no place has to say that it takes one ("fragment를 받아야 할 곳을 따로 적어줘야 하면 안 된다. 어디서든 꽂을 수 있다"); an addition adds to collections only ("컬렉션에 꽂을 수 있는 걸로 좁힐까"); a layout is collections too ("BitLayout은 이미 그 안에 있는 애들이 컬렉션 아님?"); an item is told to be an addition by what it writes, and its path says what it adds to, with no `augments` (2026-12-08, 0092). The builder's calls: the trait and type names, and `Nothing` for a value's addition.

## Options considered

| Criterion | A. A fragment type for each kind, named at each place | B. A fragment type for each kind; every collection takes it | C. One generic addition; every collection takes it; an addition adds to collections only |
|---|---|---|---|
| A place says it takes an addition | Yes | No | No |
| Written for a new kind that takes additions | A fragment type, the places, a join for that kind | A fragment type, a join for that kind | Nothing |
| What an addition may write | What its type has | What its type has | Collections only; a value fails |
| Fragment types | Four, and an enum for mixed lists | Four | None; the derive gives each type its addition |

## Consequences

- The node tree joins an addition to the declaration at its path, collection by collection (0048).
- A layout's `pattern` is read as a bit pattern whose empty places an addition may fill (0073).
- A place of a referable type has that type's addition whether it holds a reference or not; no data writes one.
