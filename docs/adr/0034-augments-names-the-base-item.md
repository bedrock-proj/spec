# 0034. An extension's addition to a base item names it with `augments`

Status: Accepted
Date: 2026-12-06
Source: Design "3단계: 노드 트리" (working document), decision 2c; conversation of 2026-12-06 (session 4919038d)

## Context

The node tree joins what an extension adds to a base item: registers to a base register group, events to a base event class, and the bits CFI names in a base control register and a base frame slot. Ten places in the YAML add to a base item: five extension register group directories (`HIDDEN` in CFI, FP and VECTOR, `STATE` in FP and VECTOR), three extension event class directories (`EXCEPTION` in CFI, FP and VECTOR), CFI `control_registers/UINFO/register.yaml`, and CFI `event/record.yaml`.

Until commit `e4195dce8` ("Settle the declaration schema…", 2026-12-05) these ten places wrote `augments: <base target>`. That commit removed all ten, and no ADR decided it. From then on, the only link between an addition and its base item was the same name on both sides.

## Decision

The user decided:

- An extension's addition to a base item says so in the YAML with `augments: !ref <base target>`, never inferred from equal names.
- The extension register group directories (5) and event class directories (3) write it in a file of the same name as the base record: `group.yaml` and `class.yaml` ("group.yaml·class.yaml (권장)"). A register group's record and its `augments` record share the file name `group.yaml` and are told apart by the key `augments` (0038).
- CFI `event/record.yaml` writes it on the slot item ("슬롯 항목마다 (권장)"): `augments: !ref isa/event/frame#FRAME_CONTROL`. CFI `control_registers/UINFO/register.yaml` writes it once at the top of the file: `augments: !ref isa/control_registers/UINFO`.
- The YAML, frozen, was reopened for exactly these ten edits and is frozen again after them.

## Options considered

| Criterion | 1. As before: an addition is a base item of the same name | 2. Move the extension registers into groups of the extension's own | 3. `augments: !ref` in the ten places |
|---|---|---|---|
| Guessing by name | Yes | Left in 5 places: the 3 event class directories and the 2 fragments | None |
| YAML change | None | 6 registers moved, new group files, 492 YAML and 1,405 TeX references changed | 8 new files, and a key in 2 fragment files |
| New prose | None | A `title` and `description` for each new group | None |

## Consequences

- Reading starts at the same nine places (0042) and reads 885 YAML files, each once. The declarations hold 4,719 references.
- The node tree resolves each `augments` reference, seen from the base module, to find the base item to add to (0043).
