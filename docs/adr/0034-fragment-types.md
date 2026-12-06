# 0034. Fragment files have fragment types

Status: Accepted
Date: 2026-12-06
Source: Engine structure design §7; conversation of 2026-12-06 (session a37913f7, messages 915–1185)

## Context

Some extension files add to a base item instead of declaring one: `isa/extensions/CFI/control_registers/UINFO/control_register.yaml` has only `layout`, and `isa/extensions/CFI/event/frame.yaml` only a slot layout. Read as the base type, they lack required keys. CFI `state_records/SUPERVISOR` and FP and VECTOR `state_records/USER` share a base name but have every key, so they are records of their own.

## Decision

An extension file that adds to a base item is read with a type of its own for fragments, named with `Fragment` and with a matching file name (`ControlRegisterFragmentDeclaration` in `cfi/declaration/control_register_fragment.py`, `ProcessorEventFrameFragmentDeclaration` in `cfi/declaration/event/frame_fragment.py`). CFI's `control_registers` collection and CFI's root node know statically that the child is a fragment. The extensions' event class directories (`isa/extensions/{CFI,FP,VECTOR}/event/EXCEPTION/`), which add events to the base `EXCEPTION` class without a `class.yaml`, are fragment nodes too.

Required keys are the keys that every base file of that kind has; the builder extracts the list from the data and shows it to the user.

Decided by the user, who accepted the builder's recommendation (option A). The rule for required keys is the builder's call.

## Options considered

| Criterion | A. A type for fragments | B. Every field optional | C. Mark fragments in the YAML |
|---|---|---|---|
| Parent node knows statically | Yes: CFI's `control_registers` and root say the child is a fragment | Yes, but the type is loose | Yes |
| Required keys | Kept | Missed in base files too | Kept |
| Cost | Two fragment types | Loses strictness | Reopens the freeze |

## Consequences

- Merging a fragment into its base item reads two files and belongs to a later step (0035).
