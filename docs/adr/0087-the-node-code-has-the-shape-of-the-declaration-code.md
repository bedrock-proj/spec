# 0087. The node code has the shape of the declaration code

Status: Accepted
Date: 2026-12-08
Source: Conversation of 2026-12-08 (step 3 design, where the code goes)

## Context

The assembly crate holds a node type for each ISA kind, about 30, and the code of passes 1 and 2, the joins and the checks (0044, 0049). The ELF and C ABI crates hold their own nodes. The declaration crates already have a shape: a module crate has `src/declaration/`, nested by area as the data is (`declaration/event/class/event.rs`), and names each type by its kind (`register::Register`, `event::class::Class`); the shared crate `bedrock_declaration` has its top directories by what is done (`reading/`, `reference/`, `augment/`, `failure/`) and its shared types by area (`table/`, `layout/`, `collection/`, `value/`).

## Decision

- The assembly crate has `src/node/`, nested as the module crates' `src/declaration/` are. A node type is named by its kind, as its declaration is: `bedrock_assembly::node::register::Register` for `bedrock_isa::declaration::register::Register`, `node::event::class::Class`, `node::table::Table<'d, Item>`. A kind only an extension has is under `node/` by its area too (`node/landing.rs`).
- Its other top directories are by what is done: `tree.rs` and `tree/` (the tree, pass 1's result with the walk that joins additions (0048), the `Paths` of 0089, node paths, module order), `module.rs`, `addition.rs` and `extension_module.rs` (an extension's module as given, and what it offers step 3), `reference.rs` and `reference/` (pass 2 and scopes), `name.rs` and `name/` (the names each node resolves, 0090, nested as `node/` is), `check.rs` and `check/` (one file for each rule), `failure.rs` and `failure/`, and `abi.rs` and `abi/` (what the ELF and C ABI trees build with alike, 0044). A kind's join is in its node's file.
- The ELF and C ABI crates have `src/node/` beside `src/declaration/`, and `tree.rs` and `tree/`; the ELF crate also has `name/` for the names its properties node resolves (`bits_of`).
- A file that uses a declaration and its node tells them apart with `as` (`use bedrock_isa::declaration::register::Register as RegisterDeclaration`).

Decided by the user: the code sorted, not flat ("분류해야 되지 않음?"), in the declaration code's shape ("declaration 참조해봐"). The builder's calls: none beyond the layout shown to the user.

## Options considered

| Criterion | A. Top by what is done; `node/` nested as `declaration/` | B. Top by area, each with its node, joins and checks | C. Top by pass, nodes under pass 1 |
|---|---|---|---|
| 0051 "directories say what is done" | Kept | Broken | Kept |
| A node's path beside its declaration's | One to one | One to one, mixed with other work | Under pass 1, though pass 2 and the generators use nodes |
| One kind's code | Node and join in one file; checks in `check/` | One directory | Spread over three passes |
| One stage's code | Together | Spread over the areas | One directory |

## Consequences

- 0051's example names (`instruction::Declaration`, `instruction::Node`) are the kind's name in both crates.
