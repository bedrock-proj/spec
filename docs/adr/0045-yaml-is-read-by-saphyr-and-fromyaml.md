# 0045. YAML is read by saphyr and `FromYaml`

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (session c7c8f8f5), design approved 2026-12-07

## Context

The steps stay as they were: step 1 reads YAML into a tree of YAML nodes with tags and positions, step 2 makes the declaration tree, and step 3 turns the declaration tree into the node tree. A declaration is the AST of one file (0042). Step 2 needs the `!ref` tag (0033), the position of every value for its failures (0041), and context beyond the YAML value: the file's directory for child files, and the names of the same file (0040).

## Decision

Step 1:

- saphyr's `MarkedYamlOwned` is step 1's result as it is. Every node has a span, and a tag stays as `Tagged(Tag, Box<Node>)`.
- Step 1 reads one file and returns this tree. A YAML syntax error is a failure of that file.

Step 2:

- A trait of the engine's own, `FromYaml`, with one method `read_yaml`, takes a YAML node and the reading `Context` and returns the value or its failures. Every declaration type has `#[derive(FromYaml)]`, a proc-macro of the engine's own. The generated code:
  - rejects keys it does not name and takes no coercion (0039);
  - takes a field's name as its YAML key, with an attribute only where they differ (a Rust keyword);
  - reads an optional key as `Option<T>`;
  - reads a branch union as an enum: one marking key takes that branch, several fail, none takes the default (0038). Some places choose by shape (scalar, mapping, list) or by the `!ref` tag (`width`, layouts, 0033).
- Child files (0042):
  - A child is a field; an attribute gives its directory relative to the parent's (`.` for the same one).
  - The child type gives the file name, as an associated constant.
  - A required child whose file is absent fails; an optional child is `Option`.
  - A child field's key written in the YAML fails.
  - A list file reads each name's item from `<name>/` with the item type's file.
  - Locations and kinds come only from the types, never from a name or from whether a file exists.
- Names in the same file (0008–0010, 0013, 0015, 0018, 0029–0032, 0040, 0041):
  - A place's type checks itself against a name table held in `Context`; its failure is at that place's span.
  - A root record puts its name tables into `Context` before reading, and after reading runs the closing checks, such as an operand that is not used (0029).
- References:
  - A `!ref` scalar is read as `Reference<K>` (0046). Only the path grammar is checked, not the target (0033, 0040).
  - An untagged string at a reference place fails. A tag at another place, and a tag on a mapping or a list, fail.
- Reading starts at nine places: `isa/`, the six extension directories `isa/extensions/<X>/` (without `extension.yaml`), `elf/` and `c/abi/`. Together they read each of the 885 files once (0042).
- The two fragment files (0035), CFI `control_registers/UINFO/control_register.yaml` and CFI `event/frame.yaml`, are read with fragment types. The ten `augments` places are as 0034.
- Which keys and words a module's types take is 0037; how an extension widens a base place is 0047. How failures are collected is 0050.

Decided by the user: the three steps; a trait and derive of the engine's own; the names `FromYaml` and `read_yaml`. The rest of this record is the design the user approved on 2026-12-07.

The builder's calls: the first implementation task checks that a `!ref` scalar stays `Tagged` in saphyr and that a span gives line and column; if not, step 1 builds the tree from saphyr-parser's events.

## Options considered

| Criterion | A trait and proc-macro derive of the engine's own | serde | Written by hand for each type |
|---|---|---|---|
| Tags | Kept in the saphyr tree | Not in serde's data model | Kept in the saphyr tree |
| Context (the directory for child files, the same file's names) | Passed in `Context` | Cannot be received; the workarounds grow as large as the derive | Passed in `Context` |
| A missed unknown-key check | Cannot happen; generated | Not recorded | Not stopped by the structure |
| Code written | One derive | The workarounds | One reader for each type |

## Consequences

- Step 1 depends on saphyr keeping tags and spans; if it does not, the builder's call above applies.
