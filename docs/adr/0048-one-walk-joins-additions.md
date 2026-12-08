# 0048. One walk joins additions

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (session c7c8f8f5), design approved 2026-12-07; conversation of 2026-12-08 (session 7d0d527c, step 3 task 8)

## Context

Declarations of several modules may stand at one path (0092): the base's `isa/registers/HIDDEN` and the additions of CFI, FP and VECTOR, which add registers; the base's `isa/event/EXCEPTION` and three additions, which add events; CFI's addition to the layout of `isa/control_registers/UINFO` and to the frame slot `FRAME_CONTROL`; FP's table at `isa/size` and role record at `isa/registers/role`, beside the base's. The rules for joining are the same for every kind: collections join item by item by name, a layout's letters fill only `_` bits, and any other key is written by one module only.

An addition may stand in any collection (0071), so pass 1 meets additions of every collection item type, 47 of them, through one generic build. A join written for each kind would need that generic code to choose by type, which stable Rust cannot do without listing every type.

## Decision

The user decided:

- An addition is joined by walking it at its own path with its module, by the same generated walk pass 1 uses. The kind of the item does not matter ("종류 없이 걸어서 합치기").
- Modules are joined in module order.
- A member is put in the tree by the item that is the member, at the path the walk reaches it at (`<holder>#<name>`), not by the node that holds it. So an addition's members (a group's added `fields`, a table's added entries, an instruction's added operands) join as its new nodes do, by the same walk (2026-12-08, "member를 항목이 스스로 넣음").

The builder's calls:

- A new item in an addition (an added register or event) is built as any item is, as a node at its path (`isa/registers/HIDDEN/FP_STATE_MODIFIED`) with its module. A name already taken fails when its node or member is put in its `Paths`, with `Kind::Repeated` at the place of the name written last (0091).
- A declaration read as its type at a path that an earlier module's declaration already holds is the same declaration (0092): the node keeps each module's declaration in module order, a value key that both write fails `Kind::Repeated` at the later one's place, and its collections join by the walk.
- A layout is kept at the path of what holds it (`<holder>` for a register's layout, `<holder>#<name>` for a slot's), in a `Paths` of its own that is not among every path, since a layout is neither a node nor a member. A layout addition met in the walk is joined to the layout at its walked path: the joined layout is the base pattern and fields, then the additions in module order. A generic build cannot ask the holder's node for it, since one layout kind is held by several node kinds. A layout addition's letters fill only `_` bits of the base pattern: a `0` or `1` fails with `Kind::PatternConstant` at that bit, and a letter on a bit that is not `_` fails with `Kind::Repeated` at that bit. Its fields become members by the walk, as the base layout's are.
- After every module is joined, a path at which there are only additions fails `Kind::NoTarget` at the first addition's place (0092).

## Options considered

How an addition is joined (the user chose A on 2026-12-08):

| Criterion | A. Walk the addition at its path | B. Each type says which additions it takes | C. A join for each collection item type |
|---|---|---|---|
| Code by kind | None; the layout join is in the layouts' builds | Four `Build` implementations and an attribute on four types | 47 implementations, about 43 of them only failing |
| "An addition may stand anywhere" (0071) | Kept | Narrowed: a type must say it takes additions | Kept |
| A list of types | None | None | One implementation for each type |

The 2026-12-07 design had one `Augment` trait with `augmented(self, addition) -> Self` on the four kinds that take additions in the data. Pass 1's generic queue cannot reach a kind's `augmented` (see Context), so the trait is gone.

## Consequences

- A new kind that takes additions needs no code; a new kind of layout needs a line in the layouts' `Paths`.

Who puts a member in the tree (the user chose A on 2026-12-08):

| Criterion | A. The member's own item, by the walk | B. The holding node, and a hand-off for each kind's addition | C. The holding node; additions add no members |
|---|---|---|---|
| An addition's members | Joined by the walk, as its nodes are | Joined by a build for each kind's addition | Dropped; a reference to one fails `NoTarget` later |
| Code for a new kind | None | A mark and a build | None |
| "An addition may stand anywhere" (0071) | Kept | Kept | Narrowed |
| Change | Pass 1's member insertion is rewritten; the walk tells a member's part (`#`) from a node's | About eight marks and builds | ADR text only |
