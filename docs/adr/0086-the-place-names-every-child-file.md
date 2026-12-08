# 0086. The place names every child file

Status: Accepted
Date: 2026-12-08
Source: Conversation of 2026-12-08 (step 3 design, the `#[child]` attribute)

## Context

Step 3 builds a node for each child a declaration reads (0049), and needs each child's path part, which 0043 says is a literal and never a file name. The step 2 attribute `#[child(part = "…")]` was used as the file's stem, not as the path part. In one place the two differ: the event frame is read from `isa/event/record.yaml`, and its path is `isa/event/frame` (0056). The list records of 0080 and 0085 (`event/class.yaml`, `EXCEPTION/event.yaml`, `cpuid/class.yaml`, `leaf.yaml`, `index.yaml`, `frame_types/frame_type.yaml`, `control_registers/control_register.yaml`) do not appear in paths, and nothing said so. File names were written in two kinds of place: 22 types carried `#[yaml(file)]`, and the places that read a child file or a list file named it.

The data cannot tell where a file name belongs. A list file cannot take its name from its item type: `Record`'s lists are `stack_record.yaml` and `state_record.yaml`, and `registers/register.yaml` lists items whose files are `group.yaml`. One table type has four file names (`size.yaml`, `condition_code.yaml`, `memory_order.yaml`, `float_condition.yaml`). Every type read in more than one place is read from the same file name everywhere.

## Decision

- Where a child's file is, is a fact of the place that reads it. The place names every file; no declaration type names a file. The 22 `#[yaml(file)]` attributes are removed.
- The attributes:
  - a child in a file of its own: `#[child(directory = "event", file = "record.yaml", part = "frame")]`;
  - a child that does not appear in paths has no `part`: `#[child(directory = "event", file = "class.yaml")]`;
  - a list file and the file of each of its items: `#[child(directory = "registers", list = "register.yaml", item = "group.yaml")]`;
  - names under a key and the file of each item: `#[yaml(key = "classes", item = "class.yaml")]`;
  - a key or else a file: `#[yaml(key = "error_code")]` with `#[child(file = "error_code.yaml", part = "error_code")]`.
- `part` is the path part only, never a file name (0043). `directory` defaults to `.`.

Decided by the user: the place names every file (R1). The builder's calls: the attribute names `file` and `item`; file names written whole with `.yaml`, as `list` already was.

## Options considered

| Criterion | R1. The place names every file | R2. A type names its own file; the place names a list's or a table's |
|---|---|---|
| Rules | One | One |
| What a file name is a fact of | The place, the layout of its parent's directory | The kind of record; a list or a table has no type of its own, so the place |
| Where one directory's files are read | One parent declaration | The parent declaration and each child type |
| The same fact written twice | Never | Never |
| Changes | 22 type attributes removed; `file` on 43 child places, `item` on 27 list places and 7 key places | About 10 type attributes added; `file` on 5 table places |

Turned down earlier in the same conversation: `file` and `part` on the place while types keep their own names (a type's name written at the place too), and `part` as both file and path part with `path` and `transparent` overrides (a path part made from a file name, against 0043).

## Consequences

- 0042's "the file is the child type's own" is replaced by this rule.
- The step 2 trait `Declaration` with its `FILE` goes; `Directory` reads each item from the file its place names.
