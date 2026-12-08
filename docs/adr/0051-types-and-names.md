# 0051. Types and names

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (session c7c8f8f5), design approved 2026-12-07

## Context

The schema inventory gives, for every kind of YAML file, every place and its type. The engine's types are written by hand and read by agents and the compiler, so the path of a file and the name of a type should say what they are.

## Decision

Types:

- A record of the inventory is one type and a place is one field. A record the inventory writes as one is not split by key combinations.
- Branches exist only where the inventory writes `A | B`, as an enum: told apart by a key, or by the word of `kind` where the inventory gives each word its keys (form fields and payload items, 0062). A branch that is a record is a type in a file of its own; the enum is in the file of the type that has the place.
- The inventory's shared types are made once, in `bedrock_declaration` (0044).
- No constraint goes into a type that the inventory does not state.
- No shared type is made because fields repeat; a parent needs an is-a relation and code that uses it.
- Only the places extensions widen are opened for each module (0047).

Files and names:

- A file holds one main type and a few small declarations used only in it.
- The directories say what is done, the file name which type, and the nesting the main dependency between types. Path segments do not repeat a meaning; a literal repeat with a different meaning is fine (`ea/EA`). No file is named for a role.
- A type name is short and its path gives the context: `declaration::instruction::Instruction`, `node::instruction::Instruction` (0087). No type name has a module prefix.
- A directory's main type is in the file of the same name beside the directory: `size.rs` and `size/`. clippy's `mod_module_files` enforces it.
- A data name that is a Rust keyword takes a trailing `_` instead of `r#`: `class_`.

Decided by the user: one to one with the inventory as far as possible, split only where it cannot be; one main type per file and directories by what is done; no module prefix; no shared type by shape; short type names with the path as context; `size.rs` beside `size/`. The rest of this record is the design the user approved on 2026-12-07.

The builder's calls: the trailing `_` on a data name that is a Rust keyword.

## Options considered

Types: not recorded.

The design names these alternatives without their costs:

| Criterion | Chosen | Turned down |
|---|---|---|
| Type name | Short name and path (`declaration::instruction::Instruction`) | Full name (`InstructionDeclaration`) |
| A directory's main type | `size.rs` beside `size/` | `size/mod.rs` |

## Consequences

- Two modules' types of one kind have the same short name in different paths (`isa::Role`, `fp::Role`: each module's `registers/role.yaml`, 0011).
- A field whose YAML key is a Rust keyword names its key in an attribute (0045).
