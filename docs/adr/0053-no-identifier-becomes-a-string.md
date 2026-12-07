# 0053. No identifier becomes a string

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (session c7c8f8f5), design approved 2026-12-07

## Context

Designing step 3 earlier, the builder derived file locations from names in the code: a node's field name as the file name, a plural `-s` rule for list files, and the presence of a file for its kind. The user rejected locations judged by names or by a file's presence (0042). To keep such designs from being written at all, code that turns an identifier into a string is rejected.

## Decision

- No file name, path or type name is made from an identifier as a string. The one exception is the derive taking a field's name as its YAML key (0045), in the code it generates.
- `clippy.toml` forbids the means:
  - `disallowed-methods`: `std::any::type_name`, `std::any::type_name_of_val`;
  - `disallowed-macros`: `std::stringify`, `std::module_path`, `std::file`.
- There is no check tool of the engine's own.

Decided by the user: the rule. The rest of this record is the design the user approved on 2026-12-07.

The builder's calls: the contents of the two lists.

## Options considered

Not recorded.

## Consequences

- An enum variant's name is not a YAML word; the word is written on the variant as a literal.
- A field's name is not a path part; the part is written as a literal in the child attribute (0049).
