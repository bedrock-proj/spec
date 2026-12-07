# 0080. A directory collection's names may be under a key

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (encodings as bit strings)

## Context

A directory collection read its names only from a list file named by `#[child(list)]` (0042, 0045). The control registers' list file had to declare the field of their encodings as well (0079), and a list file is only a list.

## Decision

- `Directory<Item, Key>` reads its names from a list file (`#[child(list)]`) or under a key of a record (`#[yaml(key)]`). Under a key, each name's item is read at `<name>/`, with the item type's file, in the directory of the file that holds the key.
- In the node tree, the names under a key are children of that directory, as a list file's are (0043): `isa/control_registers/ASCR`.
- Only the control registers' file uses it. The other list files are unchanged.

Decided by the user: the place of a directory collection's names is widened ("디렉토리 컬렉션의 리스트 오브젝트의 위치 조건을 넓히면 될 일 아님?").

The builder's calls: only the control registers' file moves to it; the path of the items under a key.

## Options considered

Not recorded.

## Consequences

- A test reads names under a key and fails on a name whose file is absent.
