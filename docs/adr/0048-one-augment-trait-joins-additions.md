# 0048. One `Augment` trait joins additions

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (session c7c8f8f5), design approved 2026-12-07

## Context

Ten places in the YAML add to a base item and name it with `augments` (0034). In the deleted engine four separate pieces of code joined them. The rules for joining (0043) are the same for every kind: what an extension owns is found under its node, an addition by the base item's path, added items follow the base item's in module order, a name the base item already has fails, and a layout fragment writes only on the base pattern's `_` bits.

## Decision

- One trait joins an addition to a base node:

  ```rust
  pub trait Augment {
      type Addition;
      fn augmented(self, addition: Self::Addition) -> Self;
  }
  ```

- The node kinds that take additions implement it. A fragment adds to collections only (0071), so `augmented` joins collection by collection: added items follow the base item's, a name the base item already has fails, and a bit pattern's letters fill only its empty places. Four kinds take additions in the data:
  - register group: adds registers (`HIDDEN` and `STATE`, 5 places);
  - event class: adds events (`EXCEPTION`, 3 places);
  - control register: a layout fragment (`UINFO`);
  - event frame slot: a slot layout fragment (`FRAME_CONTROL`).
- The trait, its implementations and the `Addition` types are in the assembly crate with the node types (0044). An `Addition` holds borrows of the added declarations and their module, so it can hold an extension's declaration type (an FP register) while the base knows no extension.
- One loop in the assembly crate, in module order, resolves the `augments` references and puts `augmented` nodes in place of their targets. That loop keeps the rules of 0043 listed above.
- Joining needs the target, so pass 1 resolves the ten `augments` references itself, seen from the base. Pass 2 does not resolve them again (0046).

Decided by the user: one trait, `Augment`, and one loop in the assembly crate. The rest of this record is the design the user approved on 2026-12-07.

The builder's calls: pass 1 resolves the `augments` references.

## Options considered

| Criterion | One `Augment` trait and one loop | A join for each kind |
|---|---|---|
| The shared rules (module order, no repeated name) | Kept in one loop | Kept in four places |
| What differs by kind | `augmented` | The whole join |

## Consequences

- A new kind that takes additions implements `augmented` only; the loop and the rules do not change.
