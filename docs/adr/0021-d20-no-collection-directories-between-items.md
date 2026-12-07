# 0021. D20: No collection directories between items

Status: Accepted
Date: 2026-12-06
Source: Inventory D20 and its application notes; conversation of 2026-12-06 (session a37913f7, messages 753–1185)

## Context

Both directory shapes were in the data. An item sat directly under an item in `event/classes/<Class>/<Event>/` and `registers/<Group>/<Register>/`; a collection directory sat between items in `cpuid/classes/<C>/leaves/<L>/indices/<I>/` and `ea/<Profile>/forms/<Form>/`. `registers/` held group items and the `formats/` collection side by side. The user asked whether to put `events/` between class and event, or to take `classes/`, `leaves/` and `indices/` out everywhere. References to these paths are in the YAML and in TeX prose.

## Decision

The collection directories between items are removed: `event/classes/`, `cpuid/classes/`, a cpuid class's `leaves/`, a leaf's `indices/`, an extension's `cpuid/indices/`, and an EA profile's `forms/`. Item directories and list files move up one level. References lose those segments (`…/event/classes/…`, `…/cpuid/classes/…`, `isa/extensions/<extension>/cpuid/indices/…`) in the YAML and in TeX. After this every reference path is a path in the file tree.

Decided by the user, who accepted the builder's recommendation (option 2).

## Options considered

| Criterion | 1. Always a collection directory | 2. No collection directory between items |
|---|---|---|
| event | `classes/<C>/events/<E>`; 531 references (YAML 8, TeX 523) | `event/<C>/<E>`; 565 references (YAML 8, TeX 557) |
| cpuid | Unchanged | `cpuid/<C>/<L>/<I>`; about 127 references (YAML 35, TeX 92) |
| ea forms | Unchanged | `ea/<P>/<F>`; 0 references |
| registers | `registers/<G>/registers/<R>`, and groups split from `formats/` (`registers/groups/`); 3020 register references (YAML 651, TeX 2369) | Already this shape |
| Total | More than about 3500 | About 690 |
| Items and collections in one directory | None left | `registers/` (groups and `formats/`) and now `event/` (class items and `error_codes/`, `frame_types/`); upper case for items and lower case for collections carries the meaning |
| Code tree | Collection directories only in the data | Data and code have the same shape (`cpuid/class/leaf/index`) |

Either way the YAML freeze is reopened and TeX prose changes.

## Consequences

- Applied on 2026-12-06: 22 collection directories removed, 206 files moved with `git mv`, 682 reference lines changed in 343 YAML and TeX files. No `classes/`, `leaves/`, `indices/` or `forms/` path is left. All 11637 references in YAML and TeX point at a directory or a `<path>.yaml` in the file tree (an extension's addition to a base node at the same path on the extension's side; template directories such as `R{n}` included); the exceptions are the two `c/abi/examples/*` references to `.s` files. Before the move, 307 references that skipped `leaves/`, `indices/` or `forms/` differed from the file paths. Both parsers read the same values from all 874 YAML files. 70 of the 73 list files match their subdirectories; the other 3 (an extension's `event/class.yaml` listing `EXCEPTION`, which has no `class.yaml`) are as before.
- The TeX build was not checked.
