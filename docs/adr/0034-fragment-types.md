# 0034. Fragment files have fragment types

Status: Accepted
Date: 2026-12-06
Source: Engine structure design §7; conversation of 2026-12-06 (session a37913f7, messages 915–1185)

## Context

Some extension files add to a base item instead of declaring one: `isa/extensions/CFI/control_registers/UINFO/control_register.yaml` has only `layout`, and `isa/extensions/CFI/event/frame.yaml` only a slot layout. Read as the base type, they lack required keys. CFI `state_records/SUPERVISOR` and FP and VECTOR `state_records/USER` share a base name but have every key, so they are records of their own.

## Decision

An extension file that adds to a base item is read with a type of its own for fragments, named with `Fragment` and with a matching file name (`ControlRegisterFragmentDeclaration` in `cfi/declaration/control_register_fragment.py`, `ProcessorEventFrameFragmentDeclaration` in `cfi/declaration/event/frame_fragment.py`). CFI's `control_registers` list and CFI's `event/` declaration know statically that the child is a fragment (0055). These two files are the only fragments. The extensions' event class directories (`isa/extensions/{CFI,FP,VECTOR}/event/EXCEPTION/`) add events to the base `EXCEPTION` class and have no `class.yaml`; each is the base's file-less `ExtensionProcessorEventClassDirectoryDeclaration`, which holds only the list of the events it adds (0055).

Required keys are the keys that every base file of that kind has; the builder extracts the list from the data and shows it to the user.

Decided by the user, who accepted the builder's recommendations: option A, and the rule for required keys.

## Options considered

| Criterion | A. A type for fragments | B. Every field optional | C. Mark fragments in the YAML |
|---|---|---|---|
| Parent declaration knows statically | Yes: CFI's `control_registers` and `event/` say the child is a fragment | Yes, but the type is loose | Yes |
| Required keys | Kept | Missed in base files too | Kept |
| Cost | Two fragment types | Loses strictness | Reopens the freeze |

## Consequences

- Merging a fragment into its base item reads two files and belongs to a later step (0035).
