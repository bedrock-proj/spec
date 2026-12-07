# 0034. Fragment files have fragment types

Status: Accepted
Date: 2026-12-06
Source: Engine structure design §7; conversation of 2026-12-06 (session a37913f7, messages 915–1185); for `augments`, 0057

## Context

Some extension files add to a base item instead of declaring one: `isa/extensions/CFI/control_registers/UINFO/control_register.yaml` has only `augments` and `layout`, and `isa/extensions/CFI/event/frame.yaml` only a slot's `augments` and layout. Read as the base type, they lack required keys. CFI `state_records/SUPERVISOR` and FP and VECTOR `state_records/USER` share a base name but have every key, so they are records of their own.

## Decision

An extension file that adds to a base item is read with a type of its own for fragments, named with `Fragment` and with a matching file name (`ControlRegisterFragmentDeclaration` in `cfi/declaration/control_register_fragment.py`, `ProcessorEventFrameFragmentDeclaration` in `cfi/declaration/event/frame_fragment.py`). CFI's `control_registers` list and CFI's `event/` declaration know statically that the child is a fragment (0055). These two files are the only fragments. Each names the base item it adds to with `augments: !ref <base target>` (0057): `control_register.yaml` once at the top of the file, read as `ControlRegisterFragmentDeclaration.augments`, and `frame.yaml` on each slot item, read as `ProcessorEventFrameFragmentSlotDeclaration.augments`. A slot item writes no `name`: its slot is the one `augments` names (0058).

The extensions' event class directories (`isa/extensions/{CFI,FP,VECTOR}/event/EXCEPTION/`) add events to the base `EXCEPTION` class. Each has its own `class.yaml`, which writes only `augments: !ref isa/event/EXCEPTION` and is read as `ProcessorEventClassAugmentsDeclaration`; the directory is the base's file-less `ProcessorEventExtensionClassDirectoryDeclaration`, whose children are that file, `class_`, and the list of the events it adds (0055). The extension register group directories that add registers to a base group (`HIDDEN` in CFI, FP and VECTOR, `STATE` in FP and VECTOR) have their own `group.yaml`, which writes only `augments: !ref <base group>` and is read as `RegisterGroupAugmentsDeclaration`. An extension's new group has the full `group.yaml` record, read as `RegisterGroupDeclaration`; the group directory's `group` child is one of the two, chosen by the key `augments` (0037).

Required keys are the keys that every base file of that kind has; the builder extracts the list from the data and shows it to the user.

Decided by the user, who accepted the builder's recommendations: option A, and the rule for required keys. Where `augments` is written was decided by the user (0057).

## Options considered

| Criterion | A. A type for fragments | B. Every field optional | C. Mark fragments in the YAML |
|---|---|---|---|
| Parent declaration knows statically | Yes: CFI's `control_registers` and `event/` say the child is a fragment | Yes, but the type is loose | Yes |
| Required keys | Kept | Missed in base files too | Kept |
| Cost | Two fragment types | Loses strictness | Reopens the freeze |

## Consequences

- The node tree joins a fragment to its base item, which reads two files (0058).
