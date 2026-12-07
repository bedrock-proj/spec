# 0062. A form item's kind chooses its record

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (Rust declaration types, instruction and EA form)

## Context

An instruction form field is one record whose keys depend on its `kind` (0060). In the data, `table` fields (609) have `table` and may have `allowed` (50) and `excluded` (1); `ea` fields (385) have `profile` and may have `width` (47) and `excluded` (149); `immediate` fields (41) have `signed` and may have `width`, `value` and `allowed` (3, integer ranges); `displacement` fields (2) have `signed` and `base`; `register` fields (1264) may have `group` and `width`; `register_pair` fields (8) and `control_register` fields (2, 0079) have only `operand`. Every `payload` item has `bytes`; `displacement` items (29) have `signed` and may have `base` (21); `immediate` items (31) have `signed` and may have `width` (12); `cpuid_index` items (1) have `leaf`; FP's `float_constant` item (1) has `values`. An EA form field had `kind` only when it was a size field (`kind: table`, `role`, `table`, maybe `allowed`; 17); the other 93 had only `name` and `group`. A table field's `allowed` and `excluded` and an alias `value` name entries of the field's table (0025), which is a size, condition code or memory order table, or FP's float condition or size table.

## Decision

- An instruction form field is a union chosen by the word of its `kind` (0038): `Field` with the branches `ControlRegisterField`, `DisplacementField`, `EaField`, `ImmediateField`, `RegisterField`, `RegisterPairField` and `TableField`. Each branch has only its own keys, and `kind` is not one of them.
  - `EaField`: `operand`, `profile` (required), `width`, `excluded` (EA forms, relative to `profile`, 0061).
  - `TableField`: `operand`, `payload` (an operand whose payload length the field gives, 0074), `table` (required), `allowed` and `excluded` (entries).
  - `ImmediateField`: `operand`, `signed` (required), `width`, `value`, `allowed` (integers).
  - `DisplacementField`: `operand`, `signed` (required), `base`.
  - `RegisterField`: `operand`, `group`, `width`.
  - `RegisterPairField`: `operand`.
  - `ControlRegisterField`: `operand` (0079).
- A `payload` item is a union chosen by its `kind` in the same way: `Payload` with `CpuidIndexPayload` (`operand`, `bytes`, `leaf` required), `DisplacementPayload` (`operand`, `bytes` unless a table field gives it (0074), `signed` required, `base`) and `ImmediatePayload` (`operand`, `bytes` unless a table field gives it, `signed` required, `width`). The payload item is the place an extension widens (0047): `Form` and `Instruction` take `Payload`, whose default is the base's union, and FP closes it with an enum that wraps it and adds `float_constant`.
- An EA form field is chosen by its `kind` in the same way: `Field` with `RegisterField` (`name`, `group` required) and `TableField` (`name`, `role` required, `table` required, `allowed`). The 93 EA form fields that had no `kind` (EA 32, FEA 32, VEA 29), each with `name` and `group`, are `kind: register`.
- A table field's `table` takes a field of any table, `Reference<dyn AnyField>`. Its `allowed` and `excluded`, and an alias `value`, take an entry of any table, `Reference<dyn Entry>` (0077); the EA table field's `allowed` too (FEA's `allowed: [S, D]`). The names in `allowed` and `excluded` are looked up under `table` (0061). Each table's entry type implements `Entry`, an extension's as well, so no type lists the tables and no type takes a parameter for them.
- The YAML was reopened for the 93 EA form fields; no sentence was added.

Decided by the user: the field's branch chosen by `kind` ("C로"), and the payload's the same way ("payload도 C로"); the EA form field's the same way, with `kind: register` written ("ㅇㅇ 똑같이"). The builder's calls: the keys of each branch from the data.

## Options considered

| Criterion | A. One record | B. Branches chosen by the key `profile` or `table` (0038) | C. Branches chosen by the word of `kind` |
|---|---|---|---|
| Combinations with no meaning (`kind: ea` without `profile`, `allowed: [L]` on a register field) | Taken; a separate check is needed | Only the two keyed branches are kept apart | None taken |
| Repeated facts | None | `kind` and the key say the same | None |
| Unsettled names | None | Three branch names | None; branch names come from the `kind` words |
| Branch rule | The shape of the value (integer or name, tag) | 0038 as it was | A word key chooses: added to 0038 |
| YAML | Unchanged | Unchanged | Unchanged |
| Entry of the field's table | Checked in step 3 | Same | Same |

For the EA form field (the user chose B):

| Criterion | A. One record | B. Chosen by the word of `kind`, `kind: register` written | C. Chosen by the key `table` (0038) |
|---|---|---|---|
| YAML | Unchanged | 93 fields gain `kind: register` | Unchanged |
| Combinations with no meaning | Taken | None taken | Kept apart |
| Repeated facts | None | None | `kind: table` and the key `table` |
| Same as the instruction form field | No | Yes | No |

## Consequences

- 0051's branches include those chosen by the word of `kind`; a record is still not split by key combinations.
- Step 2 rejects a key that the branch of a field or payload item does not have.
- Step 3 checks that the names in a table field's `allowed` and `excluded`, and an alias `value`, are entries of the field's `table` (0058).
