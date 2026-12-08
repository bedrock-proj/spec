# 0044. The engine is Rust, with crates beside the data

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (session c7c8f8f5), design approved 2026-12-07

## Context

The Python engine was deleted in commit 858d57ba5. It worked, but the user found its structure bad:

1. Reference kinds were spread through the node code, and a resolved target was kept nowhere; each use searched again.
2. One "no module" value meant both the base module and the ABIs.
3. Four separate pieces of code joined what an extension adds to a base item.
4. One node type for modules did too much.
5. A path part was written twice, as a literal and in the child mark.
6. A mutable field could not be narrowed in a subtype, which forced freeze and covariance workarounds.
7. The ABI entry point changed the tree it was given.
8. Tables found objects by their identity (template registers, reference owners).
9. The extension node had special handling.

The end of the work is the generators of the ten final products. Most extension YAML uses the base's kinds; some kinds exist only in an extension (`float_condition` in FP, `landing` in CFI).

## Decision

- The engine is written in Rust, and its structure is designed again; the deleted engine's structure and tests are not consulted. Each of the problems above must be impossible in the new structure.
- The root `Cargo.toml` is a workspace. Each crate sits beside the data it reads:

| Directory | Crate | Holds | Depends on |
|---|---|---|---|
| `engine/declaration/` | `bedrock_declaration` | Step 1, `FromYaml` with its reading context and failures, and the shared declaration types (text, assembly code, bit patterns, field values, `Reference<Target>`, `Id<Target>`, `Resolve<Target>`, sets, layouts and layout fields, enumerated values, list collections, maps, tables) | `bedrock_derive` |
| `engine/derive/` | `bedrock_derive` | The proc-macro `#[declaration]` (0076); a proc-macro needs a crate of its own | |
| `isa/engine/` | `bedrock_isa` | The base module's declarations | `bedrock_declaration` |
| `isa/extensions/<X>/engine/` | `bedrock_cfi`, `bedrock_fp`, `bedrock_fptransa`, `bedrock_vector`, `bedrock_vectorfp` | That extension's declarations | `bedrock_isa` and the extension crates in its `depends` only |
| `engine/assembly/` | `bedrock_assembly` | The ISA node types, the ISA's `Paths`, building the ISA tree (passes 1 and 2), the loop that joins additions, step 3 failure kinds, the checks across modules, and what the ELF and C ABI trees build with alike: filling references that see every module, and the checks after pass 2 | Every ISA crate |
| `elf/engine/` | `bedrock_elf` | The ELF ABI's declarations and nodes, the `elf` root | `bedrock_isa` for its declarations (0078); `bedrock_assembly` for its nodes |
| `c/abi/engine/` | `bedrock_c_abi` | The C ABI's declarations and nodes, the `c/abi` root | `bedrock_elf` and `bedrock_isa` for its declarations (0078); `bedrock_elf` for its nodes |

- A module crate holds declarations only, no nodes. A kind an extension widens (FP's EA forms take `kind: float_immediate`, which only FP accepts) is one node kind in the assembly crate, whose declaration is a trait object of that kind (0049). The ELF and C ABI nodes are in their own crates; how their references are filled and checked is the assembly crate's, written once for both ("bedrock_assembly로 옮김", 2026-12-08).
- WAIT has no kind of its own and no crate. What it adds (instructions) is read with base types, and the assembly crate attaches it.
- An extension depends on the base and on the extensions in its `depends` only. Cargo's dependencies enforce this; there is no separate check.
- The ABI crates are above the assembly crate: assembly ← elf ← c_abi. An ABI reference to an ISA node points at the assembly crate's node type of that kind, or, where the place takes several kinds, at a trait they implement, seen as `dyn` (0049, 0077). No type lists the kinds or the modules.
- There is no shared node crate. `Resolve<Target>` is in `bedrock_declaration`, since `Reference<Target>::resolve` uses it. The loop that joins additions is in the assembly crate, since it walks with the assembly crate's builder (0048). The step 3 failure kinds are in the assembly crate, since the ABI crates depend on it.
- A generator sits above the crate whose tree it reads; one that needs all three roots sits above `bedrock_c_abi`. The generators are designed separately.
- Tools: `rustfmt`, and `clippy` with `-D warnings` and `clippy::pedantic` on. Edition 2024, a stable toolchain pinned in `rust-toolchain.toml`. Unit tests are in each crate; the test that reads the 891 real files is an integration test of `bedrock_c_abi`; failure cases are inline YAML pieces or a copy of the data changed with `tempfile`; tests use `rstest`, and `insta` where needed.

Decided by the user: Rust and a new structure; the crates beside the data, keeping the base clean and giving each extension only its own knowledge, the base in the same shape as an extension, and ELF and C ABI each under their own directory; a crate named by its directory in lower case (`bedrock_<directory in lower case>`); module crates without nodes; ELF and C ABI nodes in their own crates; the ABI crates above the assembly crate; no closed enum of node kinds or of modules' declarations, a trait object instead ("응, 바꿔", 2026-12-07). The rest of this record is the design the user approved on 2026-12-07.

The builder's calls: the three crates under `engine/` and their names (`bedrock_declaration`, `bedrock_derive`, `bedrock_assembly`); no shared node crate; `clippy::pedantic` on.

## Options considered

Which language: not recorded.

Where the crates sit:

| Criterion | Beside the data | One `crates/` at the root |
|---|---|---|
| One extension's code | In its directory | Split: its data in `isa/extensions/<X>/`, its code in `crates/` |
| Adding or removing an extension | One directory | Its code in `crates/` handled separately |
| Taking a specification directory away | Its code goes with it | Its code stays |

Where the ABI crates sit:

| Criterion | Above the assembly crate | Below the assembly crate |
|---|---|---|
| How an ABI sees ISA nodes | The assembly crate's node types, and traits seen as `dyn` where a place takes several kinds | Traits in the base ("the instruction / register … of some module"), seen as `dyn` |
| Fields only an extension has | Not recorded | Not reached |
| Traits | Not recorded | One more for each kind |

## Consequences

- The base crate never names an extension crate; Cargo rejects the dependency.
- Step 3's ISA tree is built in the assembly crate, and the ABI crates add their roots above it (0049).
